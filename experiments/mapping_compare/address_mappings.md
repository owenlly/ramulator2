# Address Mappings

Current experiments use the following DDR5 aggressive organization:

- `channel: 2` -> 1 bit
- `rank: 1` -> 0 bits
- `bankgroup: 2` -> 1 bit
- `bank: 8` -> 3 bits
- `row: 262144` -> 18 bits
- effective `column: 7` bits
- `PA[5:0]` is the `64B` burst offset

## Linear

Config name:

- `linear`
- mapper impl: `ChRaBgCoBaRo`

Bit mapping:

```text
channel = PA[6]
bg      = PA[7]
col     = PA[14:8]
bank    = PA[17:15]
row     = PA[35:18]
```

Compact view:

```text
PA[35:18]  PA[17:15]  PA[14:8]  PA[7]  PA[6]  PA[5:0]
   row        bank      column    bg     ch    offset
```

## Interleave

Config name:

- `interleave`
- mapper impl: `MOP4CLXORRowBits`

Bit mapping:

```text
channel = PA[8] ^ PA[6] ^ PA[21]
bg      = PA[9] ^ PA[7] ^ PA[22]
bank    = PA[12:10] ^ PA[20:18]
col     = {PA[17:13], PA[7:6]}
row     = PA[35:18]
```

Equivalent decomposed view:

```text
col[1:0]   = PA[7:6]
ch_raw     = PA[8]
bg_raw     = PA[9]
bank_raw   = PA[12:10]
col[6:2]   = PA[17:13]
row        = PA[35:18]

channel   = ch_raw   ^ col[0] ^ row[3]
bankgroup = bg_raw   ^ col[1] ^ row[4]
bank      = bank_raw ^ row[2:0]
column    = {col[6:2], col[1:0]}
```
