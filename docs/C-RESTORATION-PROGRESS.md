# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,899 | 65.093% |
| Inline assembly in C objects | 24,125 | 5.818% |
| Standalone assembly | 118,526 | 28.585% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 296,113 bytes (71.41%), including mixed C/inline-assembly
objects. Known remaining assembly is 142,651 bytes (34.404%); counting the
unattributed 2,089 bytes as assembly gives 144,740 bytes (34.907%). The unknown
portion is 1,688 instructions in 61 routines and 401 table bytes.

`address_eax` is restored in C with 6/6 exact bytes and no relocations; four bytes
are compiler-generated and two use inline assembly for the target XOR encoding. Its
Watcom probe, inventory checks, full byte-identical build, and 950 Python tests pass;
gameplay smoke was skipped.

At the measured rate of 137.3 restored native bytes/hour, about 1,039 hours
(29.7 35-hour work weeks) remain for known assembly, or 1,054 hours
(30.1 weeks) including unattributed bytes. The estimate varies by routine.
