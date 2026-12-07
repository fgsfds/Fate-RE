# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,083 | 64.896% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 119,373 | 28.790% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 295,266 bytes (71.21%) and includes inline assembly.
Measured assembly including inline assembly is 143,467 bytes (34.60%); counting
unattributed bytes as assembly gives a 35.10% upper bound. Unknown bytes are
1,688 instructions in 61 routines and 401 table bytes.

`vlineasm4_` now places six setup pairs as 132 compiler-generated C bytes with
no inline assembly; all 24 DATA/CODE fixups are typed and verified. Its
remaining assembly is 199 bytes. `activate_sprite_at_position` retains six
sprite-store C slices (240 bytes) and 56 assembly fixups. `setupslopevlin_` is
69 bytes of C including 10 inline-assembly bytes. `dispatch_device_line` has a
matching 52-byte C prefix and 129-byte assembly tail. See [unresolved
attempts](C-RESTORATION-ATTEMPTS.md) and the [restoration
workflow](RESTORATION-WORKFLOW.md).
