# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 266,991 | 64.391% |
| Inline assembly in C objects | 22,674 | 5.468% |
| Standalone assembly | 122,885 | 29.637% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **145,559 bytes (35.105%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage includes inline
assembly and is not assembly-free C.

`stricmp_` (57 bytes) and `strnicmp_` (87 bytes) now use C zero values.
Swapping the EAX/EDX register-binding order preserves Watcom evaluation order; both leaves match exactly with no LE fixups.
The four XORs moved 8 bytes to native C.
Full validation passed 437 fixtures; gameplay smoke was skipped.

The `__open_flags_` zeroing operation now uses the C register binding
`set_eax(0)`; Watcom emits the original `xor eax,eax`. All 180 bytes and both
LE pointer targets match. Full validation passed 437 fixtures; gameplay smoke
was skipped. The marker audit measures a 2-byte shift from inline ASM to native C.

Within `spawnve_`, four `xor eax,eax` helpers are C `x ^ x` expressions. Its
766-byte body and all 11 LE pointer targets match; the marker audit measures an
8-byte shift from inline assembly to native C.

The 13-byte `cosine_extended` and `tangent_extended` wrappers and the 9-byte
`extend_single` and `round_single_significand` store blocks compile as C and
match exactly. Source, binders, inventories and fixtures hold the evidence.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Existing source and verifiers are the detailed record of completed restorations.
  Do not append per-batch histories here.
