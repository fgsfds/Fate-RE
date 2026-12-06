# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,000 | 64.393% |
| Inline assembly in C objects | 22,665 | 5.466% |
| Standalone assembly | 122,885 | 29.637% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Measured assembly including inline: **145,550 bytes (35.103%)**. Another
2,089 bytes (0.504%) remain unattributed and receive no native-C credit; this
includes 1,688 instruction bytes in 61 spans and 401 table bytes. Mixed C-object
coverage includes inline assembly and is not assembly-free C.

- `stricmp_` (57 bytes) and `strnicmp_` (87 bytes): C zero values, exact bytes,
  8-byte shift to native C.
- `shutdown_video_engine_` (236 bytes, 14 LE targets): backend-byte and
  framebuffer-zero helpers are C register bindings; exact bytes, 9-byte shift.
- `strstr_` (194 bytes): no-match path now returns C `0`; exact bytes, no LE
  targets. Marker attribution still classifies the full leaf as unknown due an
  unresolved local branch, so this is not counted in the percentages above.
- `__open_flags_` (180 bytes, 2 LE targets): `set_eax(0)` replaces zero helper;
  exact bytes, 2-byte shift. `spawnve_` (766 bytes, 11 LE targets) shifts 8
  bytes via C `x ^ x` expressions.
- The 13-byte `cosine_extended` and `tangent_extended` wrappers and the 9-byte
  `extend_single` and `round_single_significand` store blocks compile as C and
  match exactly.

Current full validation passed 437 fixtures; gameplay smoke was skipped. The
pinned executable SHA-256 is `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.
Regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Existing source and verifiers hold the detailed restoration evidence.