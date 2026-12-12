# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 278,296 | 67.118% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 110,861 | 26.737% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,697 placements and 303,778 bytes (73.26%). The marker audit measured 10,634 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 134,100 bytes (32.341%). Including unattributed ranges gives 136,343 bytes (32.882%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 5,578 standalone bytes moved to compiler-generated C. The actor initializer now uses 101 compiled literal stores and 469 additional register-sourced assignments. Four duplicate NASM sections totaling 102 bytes already had compiled providers and contribute no new credit.

Full validation passed for 1,046 Watcom units, 451 fixtures and 23,359 LE fixups. Three initializer replays verified all 3,079 ordered writes, the live input registers and the return state. Gameplay smoke was skipped.
