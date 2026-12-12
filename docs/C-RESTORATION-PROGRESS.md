# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,587 | 70.082% |
| Inline assembly in C objects | 22,737 | 5.484% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 1,846 | 0.445% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,139 placements. The 61 unresolved placements cover 1,445 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,206 bytes (29.473%). Including unattributed ranges gives 124,052 bytes (29.918%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,541 fewer measured inline bytes and 16,970 fewer standalone bytes remain. These net changes include attribution updates. The board-entry visibility update moved 39 bytes from inline assembly to C. The audit found no reverse transitions.

All 455 fixtures and 23,359 fixups passed. The board-entry fixture runs 25 cases on both implementations, covering all eight mask positions and adjacent bytes. Gameplay smoke was skipped.
