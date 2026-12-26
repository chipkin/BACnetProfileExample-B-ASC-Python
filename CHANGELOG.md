# Changelog

## [Unreleased]

### Added

- `tests/veribacnet/`: the VeriBACnet project, with the last result.

## [1.0.0] - 2026-12-25

First version: the B-ASC profile in Python on the package `cas-bacnet-stack` 6.4.0. The same objects, names and behaviour
as `BACnetProfileExample-B-ASC-CPP`, over BACnet/IP.

A client sees these differences from the C++ example, all from the package:

- Device: `APDU_Timeout` 4000 (was 10000), `Number_Of_APDU_Retries` 2 (was 3), `Max_Segments_Accepted` 44 (was 16), `Firmware_Revision` 6.4.0 (was 6.4.0.0).
- `COV_Increment` on the analog objects and `Reliability` on AI 1, BI 1, BO 1, MSI 1 and MSO 1 are served.
- `State_Text` on MSO 1 is served.
