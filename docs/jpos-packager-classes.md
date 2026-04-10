# jPOS Packager Classes Reference

## What are jPOS Packager Classes?

jPOS packager classes define how ISO 8583 fields are encoded and decoded at the byte level. Each field in a GenericPackager XML uses a class attribute like `class='org.jpos.iso.IFA_LLVAR'`. Choosing the wrong class causes cryptic byte-level parsing errors.

## ASCII Packager Classes (IFA_ prefix)

### Fixed-length ASCII
- **IFA_NUMERIC** — Fixed-length numeric field, ASCII encoding. Used for: amount fields (DE4, DE5, DE6), STAN (DE11), dates (DE12-17), country codes (DE19-21). Example: `<isofield id='4' length='12' name='Amount' class='org.jpos.iso.IFA_NUMERIC'/>`
- **IFA_ALPHA** — Fixed-length alphabetic field, ASCII. Rarely used alone.
- **IF_CHAR** — Fixed-length character field (alphanumeric + special). Used for: terminal ID (DE41, 8 chars), merchant ID (DE42, 15 chars), card acceptor name (DE43, 40 chars), response code (DE39, 2 chars), retrieval reference (DE37, 12 chars), auth code (DE38, 6 chars). This is the correct class for fixed-length alphanumeric fields in jPOS.

### Variable-length ASCII
- **IFA_LLVAR** — 2-digit ASCII length prefix + variable data. Used for: PAN (DE2, up to 19), Track 2 in ASCII mode (DE35, up to 37), acquiring institution ID (DE32, up to 11). The "LL" means the length prefix is 2 digits.
- **IFA_LLLVAR** — 3-digit ASCII length prefix + variable data. Used for: additional data fields (DE46-48, up to 999), additional amounts (DE54, up to 120). The "LLL" means 3-digit length prefix.
- **IFA_LLCHAR** — Same as IFA_LLVAR but explicitly character data.
- **IFA_LLLCHAR** — Same as IFA_LLLVAR but explicitly character data.

## BCD Packager Classes (IFB_ prefix)

### Fixed-length BCD
- **IFB_NUMERIC** — Fixed-length numeric, BCD (Binary Coded Decimal) encoding. Each digit takes 4 bits instead of 8. Used for: amount (DE4), STAN (DE11), processing code (DE3). Half the bytes of IFA_NUMERIC.
- **IFB_ALPHA** — Fixed-length alphabetic, BCD encoding. Rarely used.
- **IFB_BINARY** — Fixed-length raw binary data. Used for: PIN data (DE52, 8 bytes), MAC (DE64/DE128, 8 bytes).

### Variable-length BCD
- **IFB_LLNUM** — 2-byte BCD length prefix + BCD numeric data. Used for: PAN in BCD mode (DE2). More compact than IFA_LLVAR.
- **IFB_LLHEX** — 2-byte BCD length prefix + hex data. Used for: Track 2 data in BCD mode (DE35). This is the correct BCD class for Track 2, NOT IFB_LLVAR.
- **IFB_LLLNUM** — 3-byte BCD length prefix + BCD numeric data.
- **IFB_LLLHEX** — 3-byte BCD length prefix + hex data. Used for: EMV/ICC data (DE55) in BCD mode.
- **IFB_LLLVAR** — 3-byte BCD length prefix + variable data.
- **IFB_LLLBINARY** — 3-byte BCD length prefix + raw binary data.

### Bitmap
- **IFA_BITMAP** — ASCII hex-encoded bitmap (32 hex chars = 16 bytes = 128 bits). Used in ASCII packagers.
- **IFB_BITMAP** — Binary bitmap (16 raw bytes = 128 bits). Used in BCD/binary packagers.

## Common Mistakes

1. **Using IFA_ALPHA instead of IF_CHAR for DE41/DE42** — Terminal ID and Merchant ID contain alphanumeric + special characters. IFA_ALPHA only handles letters. IF_CHAR handles everything.
2. **Using IFB_LLVAR instead of IFB_LLHEX for Track 2 (DE35)** — Track 2 has special separator characters (= or D). IFB_LLHEX correctly handles the hex encoding. IFB_LLVAR would corrupt the separators.
3. **Using IFA_LLLVAR instead of IFB_LLLHEX for EMV data (DE55)** — EMV TLV data is binary. In BCD mode, IFB_LLLHEX preserves the binary tags and values. IFA_LLLVAR would try to interpret them as ASCII.
4. **Wrong length for amount fields** — DE4 (Amount Transaction) is always 12 digits in the 1987 spec. Setting length='16' breaks parsing with counterparties using the 1987 standard.
5. **Confusing IFB_BINARY with IFB_LLHEX** — IFB_BINARY is fixed-length (no length prefix). IFB_LLHEX has a 2-byte BCD length prefix. PIN data (DE52) uses IFB_BINARY because it's always exactly 8 bytes.

## Quick Reference Table

| Field | Name | ASCII Class | BCD Class | Notes |
|-------|------|------------|-----------|-------|
| 0 | MTI | IFA_NUMERIC | IFB_NUMERIC | Always 4 digits |
| 1 | Bitmap | IFA_BITMAP | IFB_BITMAP | 16 bytes |
| 2 | PAN | IFA_LLVAR | IFB_LLNUM | Up to 19 digits |
| 3 | Processing Code | IFA_NUMERIC | IFB_NUMERIC | 6 digits |
| 4 | Amount | IFA_NUMERIC | IFB_NUMERIC | 12 digits |
| 7 | Date/Time | IFA_NUMERIC | IFB_NUMERIC | 10 digits |
| 11 | STAN | IFA_NUMERIC | IFB_NUMERIC | 6 digits |
| 35 | Track 2 | IFA_LLVAR | IFB_LLHEX | Up to 37 chars |
| 37 | Retrieval Ref | IF_CHAR | IF_CHAR | 12 chars |
| 38 | Auth Code | IF_CHAR | IF_CHAR | 6 chars |
| 39 | Response Code | IF_CHAR | IF_CHAR | 2 chars |
| 41 | Terminal ID | IF_CHAR | IF_CHAR | 8 chars |
| 42 | Merchant ID | IF_CHAR | IF_CHAR | 15 chars |
| 43 | Name/Location | IF_CHAR | IF_CHAR | 40 chars |
| 48 | Additional Data | IFA_LLLVAR | IFB_LLLVAR | Up to 999 |
| 52 | PIN Data | IFB_BINARY | IFB_BINARY | 8 bytes |
| 55 | EMV/ICC | IFA_LLLVAR | IFB_LLLHEX | Up to 999 |
| 64 | MAC | IFB_BINARY | IFB_BINARY | 8 bytes |
| 128 | MAC | IFB_BINARY | IFB_BINARY | 8 bytes |
