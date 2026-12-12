# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,625 | 70.091% |
| Inline assembly in C objects | 22,699 | 5.474% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 1,846 | 0.445% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,139 placements. The 61 unresolved placements cover 1,445 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,168 bytes (29.464%). Including unattributed ranges gives 124,014 bytes (29.909%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,579 fewer measured inline bytes and 16,970 fewer standalone bytes remain. These net changes include attribution updates. The square tile transpose moved 38 inline bytes to C without reverse transitions. The pair loop retains two short branches across C statements and a shared stack counter.

All 456 fixtures and 23,359 fixups passed. Eleven transpose cases check the original and restored routines against a pixel model, including both shared cleanup paths. Gameplay smoke was skipped.
