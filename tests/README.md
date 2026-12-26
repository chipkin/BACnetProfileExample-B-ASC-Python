# B-ASC Wire Tests

Python scripts that start the example on `127.0.0.1` and talk to it as a BACnet client. They use the series' shared harness in
[`../wiretest/`](../wiretest/README.md). They are the tests of `BACnetProfileExample-B-ASC-CPP`, started in another way.

```bash
python tests/run_wire_tests.py [--port 47827] [--exe main.py]
```

They need the example to run, so they need the licensed package. The run takes about four minutes, because one test waits for a time limit of a minute to run out.

| Script | What it proves |
|---|---|
| `discovery_test.py` | Who-Is, `Object_List`, then every property that every object lists reads as a value. |
| `configuration_test.py` | `--deviceID` and `--deviceName` change the identity; a bad name keeps the default; `--help` lists every option. |
| `commanding_test.py` | **What a B-ASC is for.** Priorities, relinquishing and the feedback of all three outputs. |
| `failure_modes_test.py` | **When it fails.** The disconnected valve, and every request that must be refused. |
| `dcc_test.py` | DeviceCommunicationControl: the password; the heartbeat stops and resumes, also after a time limit. |

One script alone: `python tests/discovery_test.py`. Each check prints `[PASS]` or `[FAIL]` with what it saw; the exit code is 0
when all passed.
