# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""What B-ASC's Wire Tests share: this application specific controller's numbers, and starting it.

The setup, all on one host:

    test client (127.0.0.1, ephemeral UDP port) - the Peer: a Python BACnet client
        |  BACnet/IP, unicast
    BACnetExampleBASC   UDP --port   Analog / Binary / Multi-State Output 1 (commanded),
                                    Analog / Binary / Multi-State Input 1 (their feedback)

The Peer plays the part of whatever commands and manages a controller on a real site - a
controller, an operator workstation, a commissioning tool. It writes and reads the
actuator over the wire exactly as those would; nothing reaches into the example any
other way, except the Simulation's one test-only hook: the file named by
CAS_EXAMPLE_TEST_ACTUATOR_FAULT_FILE, whose existence disconnects the simulated valve.
"""
import argparse
import os
import shlex
import shutil
import sys
import sysconfig
import tempfile
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY))

import wiretest  # noqa: E402  (the vendored harness at the repository root)

# Match main.py.
DEVICE_INSTANCE = 389003
DEFAULT_PASSWORD = "example"   # main.py
OBJECT_TYPE_ANALOG_OUTPUT, OBJECT_TYPE_BINARY_OUTPUT, OBJECT_TYPE_MULTI_STATE_OUTPUT = 1, 4, 14
ANALOG_INPUT = (wiretest.OBJECT_TYPE_ANALOG_INPUT, 1)             # "Bronze"     - the temperature
BINARY_INPUT = (wiretest.OBJECT_TYPE_BINARY_INPUT, 1)             # "Emerald"    - the relay's feedback
MULTI_STATE_INPUT = (wiretest.OBJECT_TYPE_MULTI_STATE_INPUT, 1)   # "Hot Pink"   - the drive's speed
ANALOG_OUTPUT = (OBJECT_TYPE_ANALOG_OUTPUT, 1)                    # "Chartreuse" - the setpoint
BINARY_OUTPUT = (OBJECT_TYPE_BINARY_OUTPUT, 1)                    # "Fuchsia"    - the relay
MULTI_STATE_OUTPUT = (OBJECT_TYPE_MULTI_STATE_OUTPUT, 1)          # "Indigo"     - the speed

# The outputs' Relinquish_Default and the setpoint range (main.py); the Simulation
# (main.py section 2) moves the temperature up to 1.0 C a second toward the setpoint.
ANALOG_OUTPUT_DEFAULT, BINARY_OUTPUT_DEFAULT, MULTI_STATE_OUTPUT_DEFAULT = 20.0, 0, 1
MIN_PRES_VALUE, MAX_PRES_VALUE = 10.0, 30.0
VALVE_RATE = 1.0
ACTUATOR_FAULT_FILE_VARIABLE = "CAS_EXAMPLE_TEST_ACTUATOR_FAULT_FILE"

# Every request: 0.6 s for an answer, then up to 3 resends (Actuator below).
REQUEST_TIMEOUT = 0.6
RETRIES = 3

# Properties (cl. 12; numbers from cl. 21 BACnetPropertyIdentifier).
PROPERTY_MAX_PRES_VALUE = 65
PROPERTY_MIN_PRES_VALUE = 69
PROPERTY_RELIABILITY = 103
PROPERTY_RELINQUISH_DEFAULT = 104
PROPERTY_STATUS_FLAGS = 111

# BACnetReliability (cl. 21), BACnetStatusFlags bit order {IN_ALARM, FAULT, OVERRIDDEN,
# OUT_OF_SERVICE} (cl. 12.3.7), Error classes / codes (cl. 18).
NO_FAULT_DETECTED, NO_OUTPUT = 0, 6
STATUS_FLAGS_NORMAL = [False, False, False, False]
STATUS_FLAGS_FAULT = [False, True, False, False]
ERROR_CLASS_OBJECT, ERROR_CLASS_PROPERTY = 1, 2
ERROR_CODE_UNKNOWN_OBJECT = 31
ERROR_CODE_VALUE_OUT_OF_RANGE, ERROR_CODE_WRITE_ACCESS_DENIED = 37, 40


def default_command():
    """This port's program: main.py at the repository root."""
    return str(REPOSITORY / "main.py")


def launch_command(exe):
    """`--exe` as a command line. A path to a .py file is run with this Python (sys.executable);
    any other existing path is used as it is; anything else is a command line whose first word
    is the program and the rest come before the example's own options (e.g.
    --exe "python3.10 main.py"). wiretest.start() takes one executable and its arguments, so
    this is the only place a launch command is split."""
    if Path(exe).exists():
        return [sys.executable, str(Path(exe).resolve())] if exe.endswith(".py") else [exe]
    words = shlex.split(exe, posix=os.name != "nt")
    words = [word[1:-1] if len(word) > 1 and word[0] == word[-1] == '"' else word for word in words]
    # A bare program name ("python3") is looked up on PATH: wiretest makes the first word an
    # absolute path, which would otherwise point into the current folder.
    return [shutil.which(words[0]) or words[0]] + words[1:]


def start(exe, arguments, label, environment=None):
    """wiretest.start() for a `--exe` that may be a command line (launch_command)."""
    command = launch_command(exe)
    if command[0] == sys.executable:
        # wiretest follows links, and on Linux a virtual environment's Python is a link to the system's, which does not have
        # the stack: tell it where this Python keeps its packages.
        environment = {"PYTHONPATH": sysconfig.get_path("purelib"), **(environment or {})}
    # --address 127.0.0.1: the start-up I-Am is a broadcast, and a test has no business on your network.
    return wiretest.start(command[0], command[1:] + ["--address", "127.0.0.1"] + list(arguments), label, environment)


def parser(description):
    arguments = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("--exe", default=default_command(),
                           help="the example, or a command line that starts it (default: main.py)")
    arguments.add_argument("--port", type=int, default=47827,
                           help="the controller's UDP port (default 47827)")
    return arguments


def fault_file_path(port):
    """Where this run's disconnected-valve file lives (one per port, so parallel runs do not share it)."""
    return Path(tempfile.gettempdir()) / f"basc-actuator-fault-{port}"


def start_actuator(args, fault_file=None):
    """Start the example; with `fault_file`, its disconnected-valve hook watches that path."""
    environment = {ACTUATOR_FAULT_FILE_VARIABLE: str(fault_file)} if fault_file else None
    return start(args.exe, ["--port", args.port], "controller", environment)


class Actuator:
    """The smart actuator as the Peer sees it: a wiretest.Client aimed at its port, with a short
    timeout and visible retries (wiretest 0.7.0 Client(retries=, timeout=)): a request
    unanswered after REQUEST_TIMEOUT is sent again, up to RETRIES times, as a BACnet client
    does (Number_Of_APDU_Retries), each resend printing [RETRY]. A busy Windows host loses the
    odd UDP datagram even on loopback, where an answer takes milliseconds - so the timeout is
    short and a loss costs well under a second."""

    def __init__(self, args):
        self.client = wiretest.Client(retries=RETRIES, timeout=REQUEST_TIMEOUT)
        self.port = args.port

    def read(self, object_identifier, property_identifier, array_index=None):
        return self.client.read_property(self.port, *object_identifier, property_identifier, array_index)

    def value(self, object_identifier, property_identifier=wiretest.PROPERTY_PRESENT_VALUE, array_index=None):
        """The decoded value (NULL -> None), or 'no answer' / 'error' so a comparison fails readably."""
        answer = self.read(object_identifier, property_identifier, array_index)
        if not answer.answered:
            return "no answer"
        return answer.value if answer.ok else "error"

    def command(self, object_identifier, value_octets, priority):
        """WriteProperty(Present_Value, value, priority)."""
        return self.client.write_property(self.port, *object_identifier, wiretest.PROPERTY_PRESENT_VALUE,
                                          value_octets, priority)

    def relinquish(self, object_identifier, priority):
        """WriteProperty(Present_Value, NULL, priority) - cl. 19.2.1."""
        return self.command(object_identifier, wiretest.application_null(), priority)

    def write(self, object_identifier, property_identifier, value_octets):
        return self.client.write_property(self.port, *object_identifier, property_identifier, value_octets)

    def close(self):
        self.client.close()


def acked(answer):
    return answer.acked


def remove(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
