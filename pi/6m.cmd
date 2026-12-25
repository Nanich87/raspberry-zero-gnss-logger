!HEX b5 62 09 01 10 00 c8 16 00 00 00 00 00 00 97 69 21 00 00 00 02 10 2b 22

!HEX b5 62 09 01 10 00 0c 19 00 00 00 00 00 00 83 69 21 00 00 00 02 11 5f f0

!HEX b5 62 06 01 08 00 02 10 00 01 00 00 00 00 22 28

!HEX b5 62 06 01 08 00 02 11 00 01 00 00 00 00 23 2f

# NMEA off, to keep the serial link and the raw recordings for UBX: GGA, GLL,
# GSA, GSV, RMC, VTG, GRS, GST, ZDA, GBS, DTM and PUBX 00, 03, 04.
# CFG-MSG with a single rate changes only the port it arrives on, so USB keeps
# its settings. Lasts until the next power cycle.
!HEX b5 62 06 01 03 00 f0 00 00 fa 0f
!HEX b5 62 06 01 03 00 f0 01 00 fb 11
!HEX b5 62 06 01 03 00 f0 02 00 fc 13
!HEX b5 62 06 01 03 00 f0 03 00 fd 15
!HEX b5 62 06 01 03 00 f0 04 00 fe 17
!HEX b5 62 06 01 03 00 f0 05 00 ff 19
!HEX b5 62 06 01 03 00 f0 06 00 00 1b
!HEX b5 62 06 01 03 00 f0 07 00 01 1d
!HEX b5 62 06 01 03 00 f0 08 00 02 1f
!HEX b5 62 06 01 03 00 f0 09 00 03 21
!HEX b5 62 06 01 03 00 f0 0a 00 04 23
!HEX b5 62 06 01 03 00 f1 00 00 fb 12
!HEX b5 62 06 01 03 00 f1 03 00 fe 18
!HEX b5 62 06 01 03 00 f1 04 00 ff 1a
