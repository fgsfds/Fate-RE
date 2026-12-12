# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,548 | 70.073% |
| Inline assembly in C objects | 22,776 | 5.493% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 1,846 | 0.445% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,139 placements. The 61 unresolved placements cover 1,445 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,245 bytes (29.482%). Including unattributed ranges gives 124,091 bytes (29.927%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,502 fewer measured inline bytes and 16,970 fewer standalone bytes remain. These net changes include attribution updates. Retrying the prior and current viewport helpers shows 66 inline bytes replaced by C in setview and 17 in setaspect, with no reverse transitions. Newly classified ranges in setview and truncate_limit cover 397 bytes, including 51 inline bytes in the current image.

Full validation passed all 455 fixtures and 23,359 LE fixups. Ten viewport and six aspect cases exercised both the original and reconstructed routines. All 965 tooling tests passed. Gameplay smoke was skipped.
