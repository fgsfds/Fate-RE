# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 266,981 | 64.389% |
| Inline assembly in C objects | 22,684 | 5.471% |
| Standalone assembly | 122,885 | 29.637% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **145,569 bytes (35.107%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (70.36%) includes
inline assembly and must not be reported as assembly-free C.

The 13-byte `cosine_extended` and `tangent_extended` wrappers and the 9-byte `extend_single` and `round_single_significand` store blocks now compile as C and match exactly.

Within `spawnve_`, four `xor eax,eax` helpers are now defined C `x ^ x` expressions. The full 766-byte body and all 11 LE pointer targets still match; the marker audit measures an 8-byte shift from inline assembly to native C. Full validation passed 437 fixtures; game smoke was skipped.

Evidence: `work/round-single-store-probe/RNDSST.LOG` and `work/ghidra-round-single-store/disasm.log`;
the byte hash and placement are recorded in the C and assembly inventories.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
