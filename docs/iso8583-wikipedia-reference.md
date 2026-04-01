# ISO 8583 Data Elements Reference (Wikipedia, ISO 8583:1987)

Source: https://en.wikipedia.org/wiki/ISO_8583

## MTI Structure

Position 1 (Version): 0=1987, 1=1993, 2=2003
Position 2 (Message Class): 1=Authorization, 2=Financial, 3=File, 4=Reversal, 5=Reconciliation, 6=Administrative, 7=Fee, 8=Network
Position 3 (Function): 0=Request, 1=Response, 2=Advice, 3=Advice Response, 4=Notification
Position 4 (Origin): 0=Acquirer, 1=Acquirer Repeat, 2=Issuer, 3=Issuer Repeat

## Data Elements (1-128, ISO 8583:1987)

| Bit | Name | Type | Length |
|-----|------|------|--------|
| 1 | Bitmap | b | 16 |
| 2 | Primary account number (PAN) | n | ..19 |
| 3 | Processing Code | n | 6 |
| 4 | Amount Transaction | n | 12 |
| 5 | Amount, settlement | n | 12 |
| 6 | Amount, cardholder billing | n | 12 |
| 7 | Transmission date & time | n | 10 |
| 8 | Amount, cardholder billing fee | n | 8 |
| 9 | Conversion rate, settlement | n | 8 |
| 10 | Conversion rate, cardholder billing | n | 8 |
| 11 | System trace audit number (STAN) | n | 6 |
| 12 | Local transaction time | n | 6 |
| 13 | Local transaction date | n | 4 |
| 14 | Expiration date | n | 4 |
| 15 | Settlement date | n | 4 |
| 16 | Currency conversion date | n | 4 |
| 17 | Capture date | n | 4 |
| 18 | Merchant type (MCC) | n | 4 |
| 19 | Acquiring institution country code | n | 3 |
| 20 | PAN extended country code | n | 3 |
| 21 | Forwarding institution country code | n | 3 |
| 22 | Point of service entry mode | n | 3 |
| 23 | Application PAN sequence number | n | 3 |
| 24 | Function code / NII | n | 3 |
| 25 | Point of service condition code | n | 2 |
| 26 | Point of service capture code | n | 2 |
| 27 | Authorizing identification response length | n | 1 |
| 28 | Amount, transaction fee | x+n | 8 |
| 29 | Amount, settlement fee | x+n | 8 |
| 30 | Amount, transaction processing fee | x+n | 8 |
| 31 | Amount, settlement processing fee | x+n | 8 |
| 32 | Acquiring institution identification code | n | ..11 |
| 33 | Forwarding institution identification code | n | ..11 |
| 34 | Primary account number, extended | ns | ..28 |
| 35 | Track 2 data | z | ..37 |
| 36 | Track 3 data | n | ...104 |
| 37 | Retrieval reference number | an | 12 |
| 38 | Authorization identification response | an | 6 |
| 39 | Response code | an | 2 |
| 40 | Service restriction code | an | 3 |
| 41 | Card acceptor terminal identification | ans | 8 |
| 42 | Card acceptor identification code | ans | 15 |
| 43 | Card acceptor name/location | ans | 40 |
| 44 | Additional response data | an | ..25 |
| 45 | Track 1 data | an | ..76 |
| 46 | Additional data (ISO) | an | ...999 |
| 47 | Additional data (national) | an | ...999 |
| 48 | Additional data (private) | an | ...999 |
| 49 | Currency code, transaction | a or n | 3 |
| 50 | Currency code, settlement | a or n | 3 |
| 51 | Currency code, cardholder billing | a or n | 3 |
| 52 | Personal identification number data | b | 64 (8 bytes) |
| 53 | Security related control information | n | 16 |
| 54 | Additional amounts | an | ...120 |
| 55 | ICC data - EMV | ans | ...999 |
| 56-60 | Reserved (ISO/national) | ans | ...999 |
| 61-63 | Reserved (private) | ans | ...999 |
| 64 | Message authentication code (MAC) | b | 64 (8 bytes) |
| 65 | Extended bitmap indicator | b | 1 |
| 66 | Settlement code | n | 1 |
| 67 | Extended payment code | n | 2 |
| 68 | Receiving institution country code | n | 3 |
| 69 | Settlement institution country code | n | 3 |
| 70 | Network management information code | n | 3 |
| 71 | Message number | n | 4 |
| 72 | Last message's number | n | 4 |
| 73 | Action date | n | 6 |
| 74 | Number of credits | n | 10 |
| 75 | Credits, reversal number | n | 10 |
| 76 | Number of debits | n | 10 |
| 77 | Debits, reversal number | n | 10 |
| 78 | Transfer number | n | 10 |
| 79 | Transfer, reversal number | n | 10 |
| 80 | Number of inquiries | n | 10 |
| 81 | Number of authorizations | n | 10 |
| 82 | Credits, processing fee amount | n | 12 |
| 83 | Credits, transaction fee amount | n | 12 |
| 84 | Debits, processing fee amount | n | 12 |
| 85 | Debits, transaction fee amount | n | 12 |
| 86 | Total amount of credits | n | 16 |
| 87 | Credits, reversal amount | n | 16 |
| 88 | Total amount of debits | n | 16 |
| 89 | Debits, reversal amount | n | 16 |
| 90 | Original data elements | n | 42 |
| 91 | File update code | an | 1 |
| 92 | File security code | an | 2 |
| 93 | Response indicator | an | 5 |
| 94 | Service indicator | an | 7 |
| 95 | Replacement amounts | an | 42 |
| 96 | Message security code | b | 64 |
| 97 | Net settlement amount | x+n | 16 |
| 98 | Payee | ans | 25 |
| 99 | Settlement institution identification code | n | ..11 |
| 100 | Receiving institution identification code | n | ..11 |
| 101 | File name | ans | ..17 |
| 102 | Account identification 1 | ans | ..28 |
| 103 | Account identification 2 | ans | ..28 |
| 104 | Transaction description | ans | ...100 |
| 105-111 | Reserved for ISO use | ans | ...999 |
| 112-120 | Reserved for national use | ans | ...999 |
| 121-127 | Reserved for private use | ans | ...999 |
| 128 | Message authentication code | b | 64 (8 bytes) |
