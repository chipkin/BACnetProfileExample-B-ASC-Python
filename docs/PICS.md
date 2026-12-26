# BACnet Protocol Implementation Conformance Statement (PICS)

For the **BACnet B-ASC (Application Specific Controller) Python example** - see [README.md](../README.md).

> This describes the example as shipped: a tutorial device that announces itself as a Chipkin demo, not a product. Rewrite it
> when you make your own device. The vendor, model and version rows come from the `CHANGE ALL OF THIS BEFORE YOU SHIP`
> block at the top of `main.py`. The example has **not** been submitted for BTL certification.

## 1. Product description

| | |
|---|---|
| **Vendor Name** | Chipkin Automation Systems |
| **Vendor Identifier** | 389 |
| **Product Name** | CAS BACnet Stack Example - B-ASC (Python) |
| **Product Model Number** | CAS BACnet Stack Example - B-ASC |
| **Application Software Version** | 1.0.0 |
| **Firmware Revision** | 6.4.0 (the CAS BACnet Stack version) |
| **BACnet Protocol Version** | 1 |
| **BACnet Protocol Revision** | 30 |

**Product Description:** a BACnet/IP controller with three commandable outputs and three inputs that report what the outputs do (through a simulated valve, relay and drive). It refuses a setpoint out of range, reports a disconnected valve through Reliability and the FAULT flag, and sends an I-Am heartbeat that DeviceCommunicationControl silences.

## 2. BACnet standardized device profile

**B-ASC**, clause L.4.3 of ANSI/ASHRAE 135-2024. The device claims this one profile.

## 3. BIBBs supported

| BIBB | Description |
|---|---|
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Answers ReadProperty |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Takes WriteProperty |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | DeviceCommunicationControl |
| [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Answers Who-Is with I-Am |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Answers Who-Has with I-Have |

## 4. Application services supported

| Service | Notes |
|---|---|
| ReadProperty | |
| WriteProperty | To the `Present_Value` of the three outputs, at a priority. |
| DeviceCommunicationControl | `enable` and `disable-initiation`, with the password, also for a limited time. |
| Who-Is / I-Am | Also broadcasts an I-Am at start-up and every 5 s. |
| Who-Has / I-Have | |

Every other confirmed service is rejected as unrecognized.

Services the device initiates: I-Am, I-Have.

The deprecated value `disable` of DeviceCommunicationControl is refused with `service-request-denied`.

## 5. Segmentation capability

Segmented requests and segmented responses are both supported (`Segmentation_Supported` = `segmented-both`), up to 44 segments.
`Max_APDU_Length_Accepted` is 1476.

## 6. Data link layer options

**BACnet/IP**, UDP port 47808 by default, `--port` to change it. The example is no BBMD and does not register as a foreign device.

## 7. Device address binding

None needed: the device initiates no request to another device.

## 8. Networking options

None: the device is not a router.

## 9. Character sets supported

UTF-8.

## 10. Objects and properties

No object can be created or deleted over the network. The instance and the `Object_Name` of the Device object are set at start-up
with `--deviceID` and `--deviceName`.

The lists below were read from the running example with a BACnet client. The writable properties are those whose write the example accepted.

### Analog Input 1 "Bronze"

Object_Identifier, Object_Name, Object_Type, COV_Increment, Event_State, Out_Of_Service, Present_Value, Reliability, Status_Flags, Units, Property_List.

Writable: none.

### Analog Output 1 "Chartreuse"

Object_Identifier, Object_Name, Object_Type, COV_Increment, Event_State, Max_Pres_Value, Min_Pres_Value, Out_Of_Service, Present_Value, Priority_Array, Reliability, Relinquish_Default, Status_Flags, Units, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Binary Input 1 "Emerald"

Object_Identifier, Object_Name, Object_Type, Event_State, Out_Of_Service, Polarity, Present_Value, Reliability, Status_Flags, Property_List.

Writable: none.

### Binary Output 1 "Fuchsia"

Object_Identifier, Object_Name, Object_Type, Event_State, Out_Of_Service, Polarity, Present_Value, Priority_Array, Reliability, Relinquish_Default, Status_Flags, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Device 389003 "Chipkin Example B-ASC"

Object_Identifier, Object_Name, Object_Type, APDU_Segment_Timeout, APDU_Timeout, Application_Software_Version, Description, Device_Address_Binding, Firmware_Revision, Max_APDU_Length_Accepted, Model_Name, Number_Of_APDU_Retries, Object_List, Protocol_Object_Types_Supported, Protocol_Services_Supported, Protocol_Version, Segmentation_Supported, System_Status, Vendor_Identifier, Vendor_Name, Protocol_Revision, Database_Revision, Max_Segments_Accepted, Property_List.

Writable: none.

### Multi State Input 1 "Hot Pink"

Object_Identifier, Object_Name, Object_Type, Event_State, Number_Of_States, Out_Of_Service, Present_Value, Reliability, State_Text, Status_Flags, Property_List.

Writable: none.

### Multi State Output 1 "Indigo"

Object_Identifier, Object_Name, Object_Type, Event_State, Number_Of_States, Out_Of_Service, Present_Value, Priority_Array, Reliability, Relinquish_Default, State_Text, Status_Flags, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Network Port 1 "Vermilion"

Object_Identifier, Object_Name, Object_Type, Out_Of_Service, Reliability, Status_Flags, APDU_Length, IP_Address, IP_Default_Gateway, IP_DNS_Server, BACnet_IP_Mode, IP_Subnet_Mask, BACnet_IP_UDP_Port, BBMD_Accept_FD_Registrations, BBMD_Broadcast_Distribution_Table, BBMD_Foreign_Device_Table, Changes_Pending, Command, FD_BBMD_Address, FD_Subscription_Lifetime, Link_Speed, MAC_Address, Network_Number, Network_Number_Quality, Network_Type, Protocol_Level, Command_Validation_Result, Property_List.

Writable: **FD_Subscription_Lifetime**.
