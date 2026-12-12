# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 326,836 | 78.824% |
| Inline assembly in C objects | 20,431 | 4.927% |
| Standalone assembly | 65,850 | 15.881% |
| Unattributed instructions and tables | 1,522 | 0.367% |

The C inventory covers 13,656 placements and 348,789 bytes (84.12%). The marker audit measured 13,598 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 425 bytes.

Remaining assembly including inline assembly totals 86,281 bytes (20.809%). Including unattributed ranges gives 87,803 bytes (21.176%). After excluding 5,382 bytes of tables and alignment, 80,899 bytes (19.511%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 80,899 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 13,572 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,847 fewer measured inline bytes and 50,589 fewer standalone bytes remain. These net changes include attribution updates.

The 1,347-byte player sprite routine now comes from one C source. Six complete Watcom objects supply 56 exact instruction runs. The switch, trace, step back on contact and list insertion use 40 data fixups and 14 calls from the compiler. The audit moved 1,131 standalone bytes to compiler instructions and six to inline assembly for three Build copies. A single conventional object with the original layout remains a separate goal.

The original, the placed image and all six complete objects pass 27 cases and two additional dispatch checks each. The tests visit every instruction, verify the trace output pointers and 36-byte callee cleanup, and check preserved registers, memory effects and callback order. The two unsupported selectors are traced only to the switch join because the original has no initialized sprite index there. Engine calls are modeled. Gameplay smoke was skipped.
