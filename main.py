#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see LICENSE. The CAS BACnet Stack itself is
# a separate, commercially licensed product and is not covered by CC0.
# =============================================================================
# BACnet Profile Example - B-ASC (Application Specific Controller) - Python
#
# This example shows the *minimum* needed to implement the BACnet "B-ASC" device
# profile with the CAS BACnet Stack for Python, the package `cas-bacnet-stack`.
#
# A B-ASC is a small controller built for one job (ANSI/ASHRAE 135-2024, Annex
# L.4.3): a client reads what it measures and commands what it drives. Its
# mandatory services:
#
#     DS-RP-B  - respond to ReadProperty requests
#     DS-WP-B  - respond to WriteProperty requests
#     DM-DCC-B - respond to DeviceCommunicationControl requests
#
# plus the ability to be discovered (Who-Is / I-Am), which the package does by itself.
#
# The device: three outputs, and three inputs that show what the outputs do.
#
#     Device 389003          "Chipkin Example B-ASC"
#     Analog Output 1        "Chartreuse" (setpoint, 10..30 degrees Celsius, default 20)
#     Binary Output 1        "Fuchsia"    (a relay, default inactive)
#     Multi-State Output 1   "Indigo"     (a speed: On / Off / Auto, default On)
#     Analog Input  1        "Bronze"     (the temperature: follows Chartreuse)
#     Binary Input  1        "Emerald"    (the relay's feedback: follows Fuchsia)
#     Multi-State Input 1    "Hot Pink"   (the drive's speed: follows Indigo)
#     Network Port 1         "Vermilion"  (the BACnet/IP port - every device has one)
#
# Each object has a colour name, a convention shared across this example series.
#
# COMMANDS HAVE PRIORITIES. A client writes an output at a priority from 1 (life
# safety) to 16. The highest-priority command wins; writing NULL takes a command back,
# and with none left the output has its Relinquish_Default. `point.value` is always the
# winning value: the package keeps the Priority_Array, this file never sees it.
#
# Keys: h = help, q = quit, up/down = change the Analog Input by +/-1.1.
# Options: python main.py --help
# =============================================================================

import os
import sys
import time

from common import cas_example_helper as helper

# The CAS BACnet Stack is a licensed product that this repository does not contain.
# --help and --version work without it; main() says what is missing.
try:
    from cas_bacnet_stack import (Device, ErrorCode, ObjectType, Property, Reliability, StackError, TransportError, Units,
                                  WriteRefused, raw)
    STACK_INSTALLED = True
except ModuleNotFoundError:
    STACK_INSTALLED = False

# Show print() output immediately, also when it goes to a file or a pipe.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

# -----------------------------------------------------------------------------
# 1. Configuration: CHANGE ALL OF THIS BEFORE YOU SHIP
#
# Clients read everything in this block, and every discovery tool shows it to the
# operator. Left as it is, your product announces itself as a Chipkin demo.
# The full checklist for a new device:
#   https://bacnetstack.com/documentation/getting-started/new-device-checklist/
# -----------------------------------------------------------------------------
APP_NAME = "BACnet B-ASC (Application Specific Controller) Example - Python"
APP_VERSION = "1.0.0"

# The device instance and name must both be unique on the whole BACnet internetwork,
# so they must be configurable per unit: here with --deviceID and --deviceName.
DEVICE_INSTANCE = 389003
DEVICE_NAME = "Chipkin Example B-ASC"

# Your BACnet Vendor Identifier. 389 is Chipkin's: request your own (free) at
# https://bacnet.org/assigned-vendor-ids/ and change VENDOR_NAME to match it.
VENDOR_IDENTIFIER = 389
VENDOR_NAME = "Chipkin Automation Systems"
MODEL_NAME = "CAS BACnet Stack Example - B-ASC"
DEVICE_DESCRIPTION = ("Chipkin CAS BACnet Stack example - B-ASC (Application Specific Controller) profile. Demonstrates DS-RP-B + "
                      "DS-WP-B + DM-DCC-B: ReadProperty, WriteProperty and DeviceCommunicationControl with read-only sensor inputs "
                      "and commandable outputs.")

# What a management station must send with DeviceCommunicationControl. Everyone can read
# this default here, so give every unit its own with --dcc-password.
DEFAULT_DCC_PASSWORD = "example"

STATES = ["On", "Off", "Auto"]
SETPOINT_DEFAULT, SETPOINT_MINIMUM, SETPOINT_MAXIMUM = 20.0, 10.0, 30.0
HEARTBEAT_SECONDS = 5


# -----------------------------------------------------------------------------
# 2. The actuator simulation (not BACnet code)
#
# This example drives no real valve, relay or fan. ON REAL HARDWARE, replace this
# class: send each output's value to your hardware, and set the inputs to what you
# measure. (To act at the moment of a command, give the output an on_change= function.)
#
# The simulated valve can also come loose. While the file named by the environment
# variable CAS_EXAMPLE_TEST_ACTUATOR_FAULT_FILE exists it counts as disconnected;
# tests/failure_modes_test.py uses it. Nothing on the network can do it.
# -----------------------------------------------------------------------------
class ActuatorSimulation:
    def __init__(self, points):
        self.points = points
        self.fault_file = os.environ.get("CAS_EXAMPLE_TEST_ACTUATOR_FAULT_FILE", "")

    def step(self):
        """Called once a second."""
        points = self.points
        disconnected = bool(self.fault_file) and os.path.exists(self.fault_file)
        reliability = Reliability.NO_OUTPUT if disconnected else Reliability.NO_FAULT_DETECTED
        if points.setpoint.reliability != reliability:
            print(f"Simulation: Analog Output 1 (Chartreuse) valve {'disconnected' if disconnected else 'connected'}")
            # Status_Flags then shows FAULT by itself. The output still takes commands.
            points.setpoint.reliability = reliability
        if not disconnected:
            # The valve moves the temperature at most 1.0 degree a second.
            distance = points.setpoint.value - points.temperature.value
            points.temperature.value += max(-1.0, min(1.0, distance))
        points.relay_feedback.value = points.relay.value
        points.drive_speed.value = points.speed.value


# -----------------------------------------------------------------------------
# 3. The device and its objects
# -----------------------------------------------------------------------------
def check_setpoint(point, value, priority):
    """Called before a client's command is stored. Refuse what the valve cannot do."""
    if value is not None and not SETPOINT_MINIMUM <= value <= SETPOINT_MAXIMUM:  # None takes a command back
        raise WriteRefused(ErrorCode.VALUE_OUT_OF_RANGE)


def show_change(point, value):
    """Called when an output has a new winning value. This is where a product drives its hardware."""
    print(f"{point.name} is now {value}")


class Points:
    """The six objects of this controller. The Network Port object is there already."""

    def __init__(self, device):
        self.setpoint = device.add_analog_output(1, "Chartreuse", units=Units.DEGREES_CELSIUS, relinquish_default=SETPOINT_DEFAULT,
                                                 on_write=check_setpoint, on_change=show_change)
        self.relay = device.add_binary_output(1, "Fuchsia", on_change=show_change)
        self.speed = device.add_multi_state_output(1, "Indigo", states=STATES, on_change=show_change)
        self.temperature = device.add_analog_input(1, "Bronze", units=Units.DEGREES_CELSIUS, value=21.5)
        self.relay_feedback = device.add_binary_input(1, "Emerald")
        self.drive_speed = device.add_multi_state_input(1, "Hot Pink", states=STATES)
        device.serve((ObjectType.NETWORK_PORT, 1), Property.OBJECT_NAME, "Vermilion")

        # The setpoint's range, so that a client can read it. Both properties are optional: enable, then serve.
        for property_id, limit in ((Property.MIN_PRES_VALUE, SETPOINT_MINIMUM), (Property.MAX_PRES_VALUE, SETPOINT_MAXIMUM)):
            device.on_stack_thread(raw.BACnetStack_SetPropertyEnabled, device.instance, ObjectType.ANALOG_OUTPUT, 1, property_id, True)
            device.serve((ObjectType.ANALOG_OUTPUT, 1), property_id, limit)


def keep_to_the_profile(device):
    """Switch off what a B-ASC does not need.

    `Device` also executes ReadPropertyMultiple, WritePropertyMultiple and SubscribeCOV. A
    product may well keep them: a profile is a minimum. This example is about the profile.
    `raw` is the whole CAS BACnet Stack, function by function; on_stack_thread() calls it.
    """
    confirmed_cov, subscribe_cov, read_multiple, write_multiple, unconfirmed_cov, subscribe_property = 1, 5, 14, 16, 28, 38
    for service in (confirmed_cov, subscribe_cov, read_multiple, write_multiple, unconfirmed_cov, subscribe_property):
        device.on_stack_thread(raw.BACnetStack_SetServiceEnabled, device.instance, service, False)


def heartbeat(device):
    """Broadcast an I-Am, so that a management station sees DeviceCommunicationControl work: a station
    that sends DISABLE_INITIATION silences this, and ENABLE brings it back. A product does not need it."""
    try:
        device.announce()
        print(f"Heartbeat: broadcast I-Am of device {device.instance}")
    except StackError:
        pass  # silenced by a management station: the stack refuses to send


# -----------------------------------------------------------------------------
# 4. main(): read the options, create the device, then keep the simulation going
# -----------------------------------------------------------------------------
def main(argv):
    if helper.handle_help_and_version_args(argv, APP_NAME, APP_VERSION, show_device_name_cli_option=True):
        return 0
    if not STACK_INSTALLED:
        helper.print_missing_stack_library()
        return 1
    helper.print_version(APP_NAME, APP_VERSION)

    instance = helper.parse_device_id_arg(argv, DEVICE_INSTANCE)
    name = helper.parse_device_name_arg(argv, DEVICE_NAME)
    port = helper.parse_port_arg(argv, 47808)
    address = helper.parse_text_arg(argv, "--address", None)
    password = helper.parse_text_arg(argv, "--dcc-password", DEFAULT_DCC_PASSWORD)
    if password == DEFAULT_DCC_PASSWORD:
        print("Warning: the password is the example's default, which everyone can read. Set your own with --dcc-password.")
    print("FYI: DeviceCommunicationControl requires a password (--dcc-password).")

    try:
        device = Device(instance, name, vendor_id=VENDOR_IDENTIFIER, vendor_name=VENDOR_NAME, model_name=MODEL_NAME,
                        description=DEVICE_DESCRIPTION, software_version=APP_VERSION, address=address, port=port,
                        password=password)
    except (TransportError, ValueError) as error:  # the port is in use, or an option is wrong; the text says which
        print(f"Error: {error}", file=sys.stderr)
        return 1

    with device:  # leaves the network at the end, whatever happens
        keep_to_the_profile(device)
        points = Points(device)
        simulation = ActuatorSimulation(points)
        print(f'Device {instance} ("{name}") ready on {device.address}. Press h for help, q to quit.')

        # The device answers clients on its own thread. This loop is the application.
        next_step = time.monotonic() + 1
        next_heartbeat = time.monotonic() + HEARTBEAT_SECONDS
        while device.wait(0.2):  # False: Ctrl+C
            if time.monotonic() >= next_step:
                next_step += 1
                simulation.step()
            if time.monotonic() >= next_heartbeat:
                next_heartbeat += HEARTBEAT_SECONDS
                heartbeat(device)
            key = helper.poll_key()
            if key == helper.KeyCommand.QUIT:
                break
            if key == helper.KeyCommand.HELP:
                helper.print_help(APP_NAME, APP_VERSION)
            elif key in (helper.KeyCommand.ARROW_UP, helper.KeyCommand.ARROW_DOWN):
                points.temperature.value += 1.1 if key == helper.KeyCommand.ARROW_UP else -1.1
                print(f"Analog Input 1 (Bronze) = {points.temperature.value:.1f}")
    print("Goodbye.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    finally:
        helper.restore_input()
