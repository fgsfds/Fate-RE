# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 289,857 | 69.906% |
| Inline assembly in C objects | 23,070 | 5.564% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,137 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,539 bytes (29.553%). Including unattributed ranges gives 124,782 bytes (30.094%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,208 inline bytes and 16,970 standalone bytes moved to compiler-generated C. The two text renderers moved 169 inline bytes to compiler-generated C, including 34 bytes in screen text and 135 in split EGA glyphs.

The whole-image build and both inventory checks passed, including all 23,359 LE fixups. The affected screen text fixture checked 12 original and 12 reconstructed cases with 13 LE bindings. The preceding EGA checkpoint passed all 454 fixtures. Gameplay smoke was skipped.
