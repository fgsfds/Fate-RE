# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 297,217 | 71.681% |
| Inline assembly in C objects | 22,632 | 5.458% |
| Standalone assembly | 93,292 | 22.500% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,272 placements and 321,347 bytes (77.50%). The marker audit measured 13,214 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 115,924 bytes (27.958%). Including unattributed ranges gives 117,422 bytes (28.319%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,646 fewer measured inline bytes and 23,147 fewer standalone bytes remain. These net changes include attribution updates. The latest PCM change transfers 249 inline bytes to C at 83 verified sign extensions across 55 mixer routines. Nine scaled stereo readers retain the combined operation to preserve register allocation.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. The PCM code segment and its relocations match the previous object across all 6,976 bytes. Gameplay smoke was skipped.
