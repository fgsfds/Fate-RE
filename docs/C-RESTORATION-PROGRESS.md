# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,967 | 65.109% |
| Inline assembly in C objects | 24,155 | 5.826% |
| Standalone assembly | 118,274 | 28.525% |
| Unattributed instructions and tables | 2,243 | 0.541% |

C-object coverage is 296,365 bytes (71.47%), including mixed C/inline-assembly
objects. Known remaining assembly, including inline assembly, is 142,429 bytes
(34.350%); counting the unattributed 2,243 bytes as assembly gives 144,672
bytes (34.892%). The unknown portion is 1,842 bytes in 63 routines and 401
table bytes. `__InitRtns` (75 bytes, two DATA targets) and `__FiniRtns` (79
bytes, two DATA targets) build from C with exact spans and fixups; their short
local branches remain unattributed.

`skip_memory_operation` now matches all five bytes as compiler-generated C.
The full byte-identical build, C/assembly inventories, unit tests, and 437
behavioral fixtures pass; gameplay smoke was skipped.

At the previously measured 137.3 restored native bytes/hour, about 1,037 hours
(29.6 35-hour work weeks) remain for known assembly, or 1,054 hours
(30.1 weeks) including unattributed bytes. This extrapolation is rough; the
remaining routines vary substantially in difficulty.
