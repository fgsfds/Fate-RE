# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,704 | 70.110% |
| Inline assembly in C objects | 22,814 | 5.502% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 1,652 | 0.398% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,140 placements. The 60 unresolved placements cover 1,251 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,283 bytes (29.491%). Including unattributed ranges gives 123,935 bytes (29.890%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,464 fewer measured inline bytes and 16,970 fewer standalone bytes remain. These net changes include attribution updates. A verified alternate entry into the TEST immediate resolves all 194 previously unclassified strstr bytes. Rechecking the prior and new sources gives 149 and 115 inline bytes respectively, with 34 restored to C and no reverse transitions.

Full validation passed all 456 fixtures and 23,359 LE fixups. The near-string fixture exercises 19 cases on code verified identical to the production object. Gameplay smoke was skipped.
