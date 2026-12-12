# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 325,705 | 78.551% |
| Inline assembly in C objects | 20,425 | 4.926% |
| Standalone assembly | 66,987 | 16.155% |
| Unattributed instructions and tables | 1,522 | 0.367% |

The C inventory covers 13,603 placements and 347,652 bytes (83.84%). The marker audit measured 13,545 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 425 bytes.

Remaining assembly including inline assembly totals 87,412 bytes (21.081%). Including unattributed ranges gives 88,934 bytes (21.449%). After excluding 5,382 bytes of tables and alignment, 82,030 bytes (19.783%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 82,030 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 14,703 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,853 fewer measured inline bytes and 49,452 fewer standalone bytes remain. These net changes include attribution updates.

The 1,817-byte actor sprite routine now comes from one C source. Four complete Watcom objects supply 52 exact instruction runs. Watcom also generates the 24-byte switch table and all six entries. The marker audit transferred 1,571 bytes to compiler instructions and six bytes to inline assembly for three Build copy operations. A single conventional object with the original layout remains a separate goal.

All 28 cases run against the original, the placed image and each complete compiler object. They cover every instruction, including the close-contact and sprite creation paths. The checks cover 55 data references, seven local code references and 20 calls per object. Engine calls are modeled. Gameplay smoke was skipped.
