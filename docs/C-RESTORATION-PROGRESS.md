# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,951 | 64.864% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 119,505 | 28.821% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 295,134 bytes (71.179%) and includes inline assembly.
Assembly including inline assembly is 143,599 bytes (34.632%); counting
unattributed bytes as assembly gives a 35.136% upper bound. Unknown bytes are
1,688 instructions in 61 routines and 401 table bytes.

`activate_sprite_at_position` now places six sprite-store slices as 240 native C
bytes; its 56 LE fixups remain in assembly. `setupslopevlin_` is 69 bytes of C,
including 10 inline-assembly bytes. `dispatch_device_line` has a matching
52-byte C prefix and a 129-byte assembly tail. See [unresolved attempts](C-RESTORATION-ATTEMPTS.md)
and the [restoration workflow](RESTORATION-WORKFLOW.md).
