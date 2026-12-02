# Fate C restoration attempts

Keep one entry per unresolved issue with the tested flags or variant, the
first meaningful mismatch, and any clue that would change the next probe.
Use pinned Watcom 10.5 in windowless DOSBox. Keep full logs and variant
sources in ignored scratch. Remove resolved entries when the exact fix
lands.

## Measured attempts

| Routine or variant | Watcom output | Result |
| --- | ---: | --- |
| `write_vga_palette`, C loop using Watcom `outp` intrinsic | 47 bytes | The reference is 27 bytes. Watcom emitted `mov`/load/`inc` sequences and a register-counter loop instead of `lodsb` and `loop`; the final `cld` is also assembly-specific behavior. |
| `setuphlineasm4_`, C rotate and patch stores | 71 bytes | The reference is 50 bytes. The shift/OR expression compiled as separate shifts and an OR instead of `rol`; updating the low byte of the second register became several bitwise operations instead of `mov bl,al`. |
| `step_interleaved_up/down`, 16-bit C arithmetic | 28 / 30 bytes versus 17-byte bodies | Watcom 10.5 ignored the `[di]` register parameter on these function definitions: it loaded the argument from the stack, emitted a separate `test` for the sign branch, and returned with `ret 4`. |
| `report_stack_overflow`, direct C wrapper | 18 bytes versus 15 | Watcom saved EDX around the call (`push edx` / `pop edx`) and emitted a trailing `ret`. Adding `__declspec(noreturn)` to suppress the return failed at compile time with Watcom error E1169 (`Invalid __declspec declaration`). |
| `strcpy_`, unrolled two-byte C loop | 33 bytes versus 31 | Watcom preserved the destination in EBX and used BL for the byte temporary; the original saves EAX/ECX and uses CL. The C object also reordered the second-byte store and used `test` instead of `cmp`. Two alternate register-clobber pragmas changed or retained the save sequence, but both kept the same 33-byte body shape. |
| `fill_byte_pattern`, pointer-loop translation with pattern rotation | 88 bytes; one 4-byte external fixup to `fill_dword_pattern_` | The reference body is 49 bytes. Watcom added EBX/ESI/EDI saves and a return-pointer epilogue, emitted shift/OR rotation instead of `ror edx,8`, and inserted extra count tests. The candidate call fixup is at object offset 50; the assembly uses an in-segment relative call at body offset 24, so the relocation form/site also differs. |
| `strcat_`, scalar C append loop | 31 bytes; no fixups | The reference is 55 bytes. Watcom saved EBX/ECX/EDX instead of ECX/ESI/EDI and emitted scalar scan/copy loops; the assembly saves/restores ES, uses `repne scasb`, then copies byte pairs. Only 1 byte matches at the same offset. |
| `copy_driver_record`, far-pointer C loop | 70 bytes; 4 data fixups | The reference is 74 bytes with 3 LE sites. Watcom accessed the far table through GS and emitted a byte-at-a-time loop; the target loads DS:ESI with `LDS`, preserves DS/ES/FS/GS, and copies 80 bytes with `REP MOVSB`. A far-memory intrinsic variant grew to 93 bytes and emitted an external helper call. The `/os` variant was 77 bytes with the same four fixups; it added an EBP frame but retained GS access and the scalar loop. |
| DOS DTA transfers, replacing the remaining byte copy with Watcom intrinsic `memcpy` | 49 bytes per direction with `/or`, 37 with `/os`, versus 35 | The speed form emits a dword copy and a byte remainder. The size form emits `push edi; repne movsb; pop edi`. The reference emits only `rep movsb` with a different repeat prefix, so the two-byte copy remains inline. |
| `restore_timer_vector`, DPMI/DOS `if`/`else` with trailing NOP padding | 121 bytes | Reference is 124. The three NOPs after the unconditional `jmp` are 16-byte alignment padding before the DOS path (dead code) that Watcom removes; `aborts` on the DPMI aux does not suppress the compiler's own `jmp` past the `else` block. The padding cannot be expressed as reachable C. |
| `allocate_dos_paragraphs`, DPMI carry branch | n/a | Reference is 65. The `int 31h` sets carry and `jae`/`jnc` branches directly on it; Watcom C cannot branch on the raw carry flag without materializing it via `sbb`, which adds bytes. It also has the same dead three-NOP padding after `jmp .return` as `restore_timer_vector`. `start/stop_real_mode_audio_service` share the dead NOP padding pattern. |

### Plane span panning counts

With `/4r /s /or /bt=dos`, splitting the remaining panning shift chains
in `ceilscan_begin_spans_` and `florscan_begin_spans_` preserved length but
hoisted `xor eax,eax` ahead of the ceiling X-panning shift, and `mov cl,bl`
ahead of the floor Y-axis shifts. The exact partial rewrite keeps those
chains intact. For a further split, make the current and next CL values
explicit dependencies of each shift helper; do not add a masked C shift
unless the original encoding still matches. Scratch: `work/dsh-r4-tails/`.

### Crusher distance sign branches

With `/4r /s /or /bt=dos`, the signed test of an unsigned wrapped delta
emits `TEST/JGE/NEG` rather than `TEST/JNS/NEG` and adds register copies.
Unsigned comparisons and masks instead emit immediate CMP or TEST. The
accepted split emits NEG from C but retains TEST/JNS. A further C-only
probe needs to reproduce the original sign-condition opcode before
addressing register lifetimes. Scratch: `work/dsh-r6-crusher/`.

### Heap growth marker range

`expand_separate_heap` is byte-exact as five C continuations, but its short
backward branches (`jb/ja/je` to the early `return_zero`) gain over 20 marker
bytes of displacement, exceeding the signed rel8 range. `marker-rel8 widen`
only handles unconditional `jmp`, not conditional `jcc`, so the whole
`heapgrow.c` fails the diagnostic compile and the 175 bytes stay unattributed.
The branch spans the whole 22-aux function; there is no marker-friendly
reordering without changing bytes. A future probe could split the routine into
smaller marker units, but the production span must remain contiguous.

## Engine source references

Consult the [pinned Build sources](BUILD-SOURCE-REFERENCES.md) first.
[Ken Silverman's Build source page](https://advsys.net/ken/buildsrc/default.htm)
and [icculus's portable raster routines](https://github.com/icculus/buildengine/blob/main/a.c)
help explain the algorithms. Fate's patched immediates, register contracts,
and string instructions still need independent byte and LE verification.

### `drawmasks`: historical source does not yet reproduce the sort

The historical projection context now supplies the entry through the sort
locals. With Watcom 10.5 `/4r /s /or /bt=dos`, the remaining sort first differs
at its entry jump displacement (+0x168), then at +0x177 where the original
keeps its sort index in EBP. Preserve the shared frame and return through
`transmaskvline2`. Next test the older packed 44-byte comparator's index and
pointer lifetimes. Scratch: `work/drawmasks-source/v041.dis`.

## Other unresolved probes

### PCX planar palette flush

Watcom 10.5 `/4r /s /or /bt=dos` moves the buffer offset from EDI into
EAX and computes the next offset in ESI in the full-loop candidate. The
original keeps EDI until the flush decision and loads the descriptor from the
capture frame. Recover that frame and the offset lifetime together before
linking the flush. Scratch: `work/pcx-palette-next/pcxpal2.dis`.

### Gameplay update controller row-offset allocation

`update_gameplay_`, Watcom 10.5 `/4r /s /or /bt=dos`, now keeps only the
18-byte row-address setup at `0x14359` in assembly. The two C sections match
1,227 bytes and 112 LE sites; the retained setup has one LE site. The full C
output still differs in three operand bytes, choosing EBX instead of EBP.
Next investigate coalescing the row-offset temporary with the later EBP
sector/Y scalar; do not relax clobber declarations (see `WATCOM-IDIOMS.md`).
Evidence: `work/gameplay-controller-build/validation.json` and
`work/gameplay-controller-audit.json`.

### Startup option-prefix pointer increment

Ordinary `argument + 1` keeps the parser at 197 bytes but moves INC EAX
before the keyword-table load at `0x375a5`. Keep the original increment
helper. Next test the combined call-argument evaluation tree rather than an
independent addition. Source/object: `work/byte-stage-next/parser-pointer-rejected.*`.

### Audio byte-copy encoding and segment scheduling

Pure byte-register argument stages emit `88 /r` for copies whose target uses
`8A /r`; retain those copy bodies with explicit inputs. Secondary command
literals still move before LFS when generated as C argument setup. Next find
an encoding-compatible copy idiom and preserve the segment-load sequence;
do not invent register clobbers. Sources/objects: `work/byte-stage-next/` and
`work/literal-stage-next/`.

### Numbered-board loader motion and mirror staging

Watcom 10.5 `/4r /s /or /bt=dos`: the 931-byte context and ordinary append helper qualify 620 of 935 original bytes. The first normalized divergence remains ECX zero at 0x27894 before spawn; Watcom merges angle reads and keeps the vertical component in EBX. The player-mirror block still groups loads/stores differently. Next recover motion and mirror lifetimes; keep the actual spawn clobbers and original loop counter. All tag predicates and lotag append now qualify; no further width/count probe is needed there. Evidence: `work/numbered-tags-next/findings.md`, `work/numbered-motion-next/findings.md` and `work/held-append-build/`.

### Encounter spawn-prefix signed product and double-word shift

Watcom 10.5 now supplies 591 of 597 prefix bytes, plus both EBP save/restore
slots. Position indexing, tile staging, signed width promotion, repeat transfer,
byte clearing and word shift counts are solved. Only `IMUL EBX` at `0x1e177`
and `SHRD EAX,EDX,7` at `0x1e179` remain. The operand C product is bounded
signed-short width times unsigned-byte repeat, so its low 32-bit result is safe;
its instruction encoding still differs from the original full EDX:EAX product.
An isolated `/4r /s /os /bt=dos` product probe emits `IMUL EAX,EBX` and leaves
EDX unchanged. An isolated `/4r /s /or /bt=dos` expression `(lo>>7)|(hi<<25)`
emits saved-EDX SHR/SHL/OR rather than SHRD. Neither supplies exact bytes.
Next require a supported multiword compiler idiom; do not repeat those probes,
rejected `__int64`/`long long` types, or the failed 188-byte full RNG frame.
Evidence: `work/encounter-width-nov27/RESULTS.md`, its `prodsize-evidence.json`
and `shrdor-evidence.json`, and `work/encounter-operand-integrate-nov27/audit.json`.

### Weapon animation tick and state allocation

Watcom 10.5 `/4r /s /or /bt=dos` emits three private contexts of 1,175, 1,167
and 1,191 bytes versus 1,307. Together 31 guarded phases supply 528 native
bytes; 779 remain assembly. The third context stages requested-slot reads
before preceding AX stores and now supplies the complete 116-byte offsets
and return operation. Full-EDX row capture, BX frame capture and separate X/Y
whole-DATA word views recover the final 51 tail bytes. All five saves/pops
match, and its fixture requires original raw EAX, arithmetic flags and stack
depth as well as modeled effects. No complete private context is byte-exact.

The base context still first differs at `0x29cee`: it materializes tick 1 in
EBX before the clock store. The state context instead first loads the clock
into EDX at `0x29cd9`. Branch-local `keep_tick(1/0)` calls restore the ordered
clock block but drop ESI from the saved frame, first differing at `0x29cd7`;
that trial is not integrated. Next unify the tick/store lifetime with the
signed state allocation without changing the five saves or volatile order;
do not repeat the two independent probes. The remaining limit-field transfers
still use BX instead of AX, and action checks use direct word comparisons
instead of the original signed promotion. Next constrain those actual value
lifetimes while retaining the now-exact offsets tail. Preserve the actual
DATA extent `0x28a300` and valid definition slots 0..7. Evidence:
`work/weapon-tail-nov27/placement-evidence.json` and the production fixture.

### `initialize_board_actors`: initialization register lifetimes

The full typed translation with truthful signed AX slot captures emits 30,235
bytes versus 32,303 under Watcom 10.5 `/4r /s /or /bt=dos`. It retains all
1,524 runtime-indexed stores instead of folding the slots to constants. In
addition to the earlier compact 85 bytes, 281 complete typed operations supply
4,271 exact bytes and 318 DATA sites in 71 runs. The full private routine still
changes store order and raw EAX; it is not a whole-routine binary replacement.

A second typed context captures the actual zero in EBX and each destination
byte offset in EDX. It restores 18 complete field assignments, including eight
interleaved next-slot loads, for 250 additional bytes and 18 DATA sites in nine
runs. Its 31,119-byte whole translation still differs in store order and is not
a full byte-exact replacement. A third context carries actual ESI/EDI/EAX
values and adds 27 assignments, 368 bytes and 27 DATA sites in 19 runs.
Keep the previous context: the new one reproduces only 175 of its 250 bytes.
The existing value context now supplies complete actor 104/105 X assignments
as two checked fragments each: their MOVSX EDX,AX commutes past one waypoint
store without register/flag dependencies or changed store order. These add
28 bytes without another compile. Conservative ESI/EDI output clobbers in a
31,425-byte context add six other assignments, 87 bytes and six DATA sites.
Keep all earlier contexts: this one loses 210 of the prior 618 destination
bytes. A conservative EDI clobber on the EDX-offset identity now reproduces
the original shift-before-zero lifetime for actor 104 Y at `0x20da9`. Its
31,450-byte context adds 29 complete assignments, 433 bytes and 29 DATA sites
in 25 runs, retaining only 335 of the prior 733 destination bytes. A conservative EAX value-output clobber now preserves actor 104 parameter two
at `0x20dc5` as 14 additional native bytes and one DATA site. Retain the
prior contexts: this 31,450-byte context reproduces 782 of their 1,166
destination bytes. The next uncovered destination mismatch is actor 105 Y:
MOV ECX,EBP appears before the shift at original `0x20ef7`. Next test a
truthful conservative ECX clobber at the actual EDX-offset identity.
Explicit EBP outputs fail with E1122; use natural allocation. Saved XYZ,
destination, waypoint and tile-row strides are 12, 16, 4 and 18 bytes; untouched
words remain unchanged. Evidence: `work/board-slot-lifetime-nov27/REPORT.md`,
`selected-indexed-operations.json`, `work/destination-lifetime-nov27/REPORT.md`,
`work/destination-values-nov27/REPORT.md`, `work/destination-clobbers-nov27/`,
`work/destination-fragments-nov27/REPORT.md`, and
`work/destination-offset-nov27/REPORT.md`, and
`work/actor-eax-nov27/REPORT.md`.

### `collect_input_`: forward-button predicate and register allocation

Watcom 10.5 `/4r /s /or /bt=dos` now supplies 817 native bytes in one
1,300-byte private context: the existing 686 selection/keyboard bytes plus
44 polling/scaling bytes, 39 backward-key/clamp bytes and 48 strafe-decay
bytes. All 86 DATA sites, two relative CODE calls and 42 selected branches
match after the existing seven independent swaps. Original six saves and
toggle-index producer remain assembly; 2,280 assembly bytes remain.

A broad context reused a function-wide temporary across calls and spilled
it even in earlier matched blocks. Distinct operation-scoped locals removed
the spills and preserved all prior C coverage. The initial EBP parameter/result
auxiliary failed with documented E1122 and was not qualified. The earliest
remaining extension mismatch is the active-button predicate: the original
clears AH, masks AL and applies CWDE; C masks AL then EAX with 0xff. Next
isolate a real low-byte-to-signed-AX conversion using the documented word
conversion idiom. The left-strafe limit uses EDX instead of EBP; other
decay/packing blocks also allocate different registers. Keep natural EBP
allocation; do not retry illegal EBP pragma parameters/results.

The older toggle-index mismatch still uses MOV AL then AND EAX,0xff instead
of XOR EAX then MOV AL. Keep its verified producer bridge. Independent
models cover 1,096 selection cases, 3,762 keyboard cases and 5,766 post-poll
cases with complementary register poisons. BIOS polling/scaling are stubbed.
Evidence: `work/input-mouse-nov27/NOTES.md`, its `scoped` artifacts, and
`work/input-mouse-oracle-nov27/original-report.json`.

### `collect_input_`: cursor allocation and private frame

A supplemental Watcom 10.5 `/4r /s /or /bt=dos` context now supplies 445
native bytes and 43 DATA sites across eight cursor/map/blending operations,
with twelve placed branches. The original four contexts supply 1,828 bytes; a fifth compact clamp context
adds 172, leaving 1,097 assembly bytes. Keep the earlier selection, action and FIFO allocations.
The 2,412-byte cursor context still has eight bytes of private locals;
selected production fragments never access ESP. Original DX/AX lifetimes
replace excluded private spills and the history reload.

Signed history indices can reach before the four normal samples. The C view
covers the actual 0x28a300-byte DATA object, with index bias 0x42949; the
reachable store interval is 0x75292..0x85299. Preserve volatile sample read
order 1,0,2,3, including aliases into packed input bytes.

The three remaining X/Y/scale clamps are now supplied by a separate compact
C service. A custom EBX argument/result ABI alone still saved EAX and used it
for the joins (v1). Operation-scoped locals and the exact ternary/store idiom
fixed X/Y (v2, 117 bytes). Making the normalization service void removed the
last returned-local lifetime and fixed scale too (v3, 172 bytes). Preserve the
older 445-byte cursor context and the other three contexts; the five together
supply 2,000 of 3,097 input bytes, leaving 1,097 assembly bytes. The private SI
sign extension and RET are guarded but unlinked; original live EBX supplies
all placed clamp inputs. Do not treat the full service as collect_input.

Remaining questions are the cursor_mode CH-vs-BL and packed-turn DL-vs-AL
lifetimes, bit-12 normalizer, run/2/3 allocation, and mouse-button/word-to-byte
predicates. The earlier full-context EBX store fix remains under
`work/input-clamps-nov27/`. Do not repeat failed constant or return-ABI probes.
Evidence: `work/input-clamp-abi-nov28/first-mismatch.json`,
`work/input-clamp-abi-nov28/v2/first-mismatch.json`,
`work/input-clamp-abi-nov28/v3/placement-evidence.json`, and
`work/input-clamp-abi-nov28/production-evidence.json`.

### Video prompt-mode singleton registers and invalid edge

Watcom 10.5 `/4r /s /or /bt=dos` emits 627 bytes versus 617. Production uses 388 exact bytes and retains 229 assembly bytes. The singleton case computes the correct width/height addresses in EDI/EAX instead of EAX/ESI, with different base spill assignments. The private invalid-mode branch returns early rather than entering the selection clamp. Next recover the original singleton pointer registers and base slots; preserve the original table and invalid edge. Evidence: `work/video-spill-layout-next/HANDOFF.md` and `src/fate/prompt_video_mode.c`.

### Whole palette search frame

Historical plain C with Watcom's `min` intrinsic and `/4r /s /or /bt=dos`
emits 463 bytes versus 478. Its first mismatch at `+0x6` changes the frame
allocation, and it retains query components in different registers.
Making red addressable preserves a PUSH EAX but changes the later bounds
and register lifetimes. Next recover the original five-slot frame and
query-value lifetimes together. Scratch: `work/palette-whole-c/`.

### Counted player effect: ordinary motion-call argument staging

With pinned Watcom 10.5 `/3r /s /or /oa /bt=dos`, replacing the staged motion
helpers with two C vector temporaries and a seven-argument register/stack ABI
produces 360 bytes versus the exact 374. The first body divergence is at `+0x68`:
the first sine load targets EDI instead of EAX. Watcom keeps the first component
in EDI, pushes the constants later, and emits CWDE instead of the original
SI-to-ESI extension. The 12 inline stack-load/store bytes remain in production.
An isolated C local store after the empty stack-argument helper is not a valid
substitute: the compiler no longer tracks the outstanding pushed argument and
addresses `[ESP]` instead of `[ESP+4]`. Next recover ordinary full-call register
lifetimes and argument scheduling; do not fake stack offsets with another local.
Probe object/log: `work/peffspn-next/`.

### Proximity sprite sight arguments: EBP is not a usable auxiliary parameter

A C height load bound through an empty `[ebp]` parameter auxiliary fails with
Watcom E1122, including when EBP is added to the caller's modify list. The
existing EBP load/push helpers remain; no nonmatching candidate was integrated.
Next investigate an ordinary full `cansee` argument declaration rather than
repeating unsupported EBP parameter constraints. Probe: `work/proxupd-next/`.

### Ripple table indexed stores

Pinned Watcom 10.5 `/4r /s /or /bt=dos` emits 183 bytes versus 181 for C dword
stores through typed arrays. It inserts `MOV EDI,ESI` and uses EDI instead of
the original ESI-scaled index. Empty EDI barriers or preservation constraints
grow the function to 186-188 bytes; explicit address arithmetic still yields
183. Defined four-byte intrinsic `memcpy` stores produce 296 bytes. Both inline
stores remain. Next recover the original index lifetime without changing the
declared backing storage contract. Details: `work/ripple-next/RESULTS.md`.

### Pixel store allocation

Separate EDI-pointer and AL-value constraints produce 100-104 bytes versus the
94-byte `plotpixel`, changing register allocation. The original store and VGA
port output remain inline. Next preserve the original color widening and
pointer lifetime through the shared store. Scratch: `work/pixels-next/`.

A later `/4r /s /or /bt=dos` scratch batch consumed a full-width EAX result
around the C store: the shared form grows to 115 bytes and spills the color
(`SUB ESP,4` at +3); branch-local `nomemory` forms reach 100 bytes but change
the prologue EDI/ESI allocation and add a BL-to-CH copy. A one-byte `memset`
intrinsic request preserves original allocation/widening through +41, then
emits `MOV ECX,1` and a call instead of an intrinsic store (107 bytes).
All variants preserve the 79-byte `getpixel`; none qualifies `plotpixel`.
Next investigate a supported single-operation intrinsic/register ABI rather
than separate consumed getters. Evidence: `work/dsh-r1-pixels/RESULTS.md`.

### Sector panning's partial-register copy

Replacing `MOV SI,DX` with empty unsigned-short DX/SI helpers produces
`MOV ESI,EDX`, shrinking the six-span object from 262 to 261 bytes. The full
register copy is not byte-identical and the original remains. Next require a
compiler idiom that retains the 16-bit operand-size prefix; do not repeat the
same register-only helper pair. Evidence: `work/sectpan-next/NOTES.md`.

### PCM pointer advancement and output bias

The C dword-source and mono/stereo destination increments succeed in PCM input.
The byte-source increment still emits `INC ESI` rather than the original
`ADD ESI,1`, so that helper remains. Candidate/log:
`work/pcminput-next/failed-all-advances.c`, `advance-c.log`.

PCM output C bias expressions choose shorter `XOR AH,80h` / `XOR BH,80h`
encodings and sometimes reorder operations. C pointer increments choose
`INC EDI`, reorder source advancement, or advance the stereo destination between
stores. These output candidates do not match, so none was integrated.
Next constrain the required full-width bias operation and store/advance
lifetimes rather than repeating plain expressions.
Evidence: `work/pcmoutput-next/attempt1-bias.*`, `attempt2-pointers.*`.

### Plane texture shifts: valid C count masking changes the bytes

The ceiling/floor transpose and double-scale cleanups succeeded and are omitted
from the failed list. A separate ceiling shift-helper probe used pinned Watcom
10.5 `/4r /s /or /bt=dos`. Replacing four register shifts with C using a
CL-valued getter adds three `AND ECX,0xff` instructions: the 255-byte
`ceilscan_begin_spans` span grows to 273 bytes.

A full ECX getter emits matching instructions but is rejected as C: the
register's upper bits need not be clear, making counts above 31 undefined.
Explicit `& 31` masking also changes the CODE size. The original eight inline
shift bytes therefore remain. Next require a compiler-supported masked-shift
idiom that preserves defined x86 count behavior without emitting extra masks.
Do not claim the unmasked full-register expression as a valid C replacement.
Scratch: `work/ceiltail-next/`; flags and target remain unchanged.

Replacing `clear_y_panning_byte` with empty-EAX-constrained C zeroing retains
the 255-byte span but moves `XOR EAX,EAX` before the preceding panning store.
First mismatch is `+0x72` in `ceilscan_begin_spans`. That two-byte helper stays
inline until a defined C scheduling constraint preserves the store/XOR order.

### `loadtables`: the final signed hardware divide

The remaining instruction is `IDIV EBX`. The published `PRAGMAS.H:1352-1358` implements the same
historical `divscale30` helper; Fate's numerator is a signed 64-bit value built
from high/low words, not a 32-bit C divide.

Existing compiler probes establish that Watcom 10.5 rejects both `__int64` and
`long long`; those were not repeated here. Next require a supported multiword
divide intrinsic/idiom before attempting to remove the final two bytes.
Do not use a 32-bit shifted numerator, which discards its high word.
Evidence: `work/loadtables-next/NOTES.md`.

### `initksqrt`: remaining upper-error address arithmetic

The 2,048-entry domain bounds the root at 46,330. The four absolute-value
sites still rely on the `TEST/JNS/NEG` form documented under `getangle`.

The remaining four-byte helper computes the upper error with
`LEA EAX,[EBX+ESI+1]`. With pinned Watcom 10.5
`/4r /s /or /bt=dos`, `error + delta + 1` retains the total 144-byte size but
first differs at `+0x5d`: `LEA EAX,[EBX+ESI]; INC EAX` replaces the displacement
form. Grouping `error + (delta + 1)`, including an address-expression spelling,
instead increments ESI before the LEA, first differing at `+0x5c`. That also
changes the register value consumed by the following correction loop.
Next investigate a supported C address-generation idiom that folds the constant
into the LEA without modifying ESI. Do not repeat simple reassociation or
substitute the newer 4,096-entry upstream algorithm.

A whole-function C Newton/correction probe retaining only the absolute-value
primitive and shared return produces 150 bytes versus 144 with the same flags.
Its first meaningful difference is at `+0x0c`: number initialization chooses
ECX instead of ESI and the root lives in EBX instead of ECX. The first differing
byte at `+0x08` is only the changed initial jump displacement.
Scratch source: `work/sqrtinit-next/ordinary.c`. A future whole-body attempt
needs a source-supported register-liveness change, not another direct paste
of this already-tested loop.

### View-angle interpolation: remaining multiply and shared frame

The save-preview renderer retains six instances of the same multiply/shift primitive (36 bytes). A defined 16-bit-limb signed product with the pinned flags below produced 73 bytes and no SHRD. Its first difference after the private saves is MOV ESI,EAX in place of IMUL EBX. Matching the arithmetic in 656 oracle cases did not qualify it for exact placement. Scratch evidence is in `work/preview-mul-research/evidence.json`. A new probe needs a same-version multiword lowering mechanism.

`rebuild_view_angle_table` still uses two `IMUL EBX; SHRD EAX,EDX,16` pairs and `ADD ESP,8` still
account for 15 inline bytes. The source reference is the pinned
`ENGINE.C:6456-6462`; `PRAGMAS.H:115-119` documents the historical signed
multiply/shift primitive.

Under pinned Watcom 10.5 `/4r /s /or /bt=dos`, an ordinary signed 64-bit product
using `__int64` fails with E1011/E1012; `long long` fails with E1060. A 32-bit
product/shift is not semantically equivalent: it discards the high product,
compiles to 120 versus 123 bytes, and first differs at `+0x09` as the constant
multiply becomes shifts/adds. Do not substitute it for the signed high-product
operation. Next require a verified multiword multiplication idiom supported by
10.5, while preserving the branch to the existing shared register restore.
Evidence: `work/viewangle-next/NOTES.md`.

### `setgamemode`: palette-loop allocation

The standalone initializer now links before the original palette jump. The
`/4r /s /or /bt=dos` full-context probe uses EBX where the remaining palette
loop first clears ECX at `0x4b140`. The shared frame and backend dispatch stay
in assembly. Next look for a source change that preserves EAX as the index and
ECX as the stored zero. Scratch: `work/setgamemode-source/init00.txt`.

### `getangle`: keep the historical absolute-value primitive

The source-backed retry used the pinned `ENGINE.C:2757-2766` and
`PRAGMAS.H:1681-1686`, with Watcom 10.5 `/4r /s /or /bt=dos`. Fate's existing
320-entry table and wrapped products were preserved. The routine remains exact
at 236 bytes, including its two six-byte inline `TEST EAX,EAX; JNS; NEG EAX`
primitives; no nonmatching replacement was integrated.

A C conditional absolute value produced 242 bytes and `JGE`/alternate register
paths at `+0x71`, instead of moving through EAX and using `JNS`. The `labs`
intrinsic produced 240 bytes, first differing with an extra ESI save at `+0x02`,
and used `CDQ/XOR/SUB`. Unsigned sign-mask and register-constrained versions
produced 248-251 bytes with extra saves or `TEST immediate/JE`. Isolated probes
confirm plain signed comparisons select JGE, not JNS, under these flags.
Next require a small ordinary-C/intrinsic probe that demonstrably emits the
historical JNS sequence before repeating whole-function allocation experiments.
Reproduction and disassembly: `work/engine-inline-next/notes.md`.

- `report_stack_overflow`. Declaring the callee with `#pragma aux
  ... aborts` generated a 16-byte body with `push edx` and a tail JMP.
  Calling through an aborting intrinsic removed the save and generated the
  required CALL, but Watcom still emitted a trailing RET. The body remains
  16 bytes against 15, so the assembly stays in the build. Any future source
  retry needs to suppress that final RET while retaining the CALL encoding.

### Two-byte string copy retry

A register-constrained C loop for `strcpy_` reproduced the ECX and EAX
saves, CL byte loads, store ordering, and two-byte cursor advances. With
`/3r /s`, `/ox`, and `/os`, Watcom emitted 29 bytes with no fixups.
Both NUL tests used `84 C9` (TEST CL, CL) in place of the three-byte
`80 F9 00` (CMP CL, 0), shortening the body and changing the branch
displacements. Disabling optimization with `/od` produced 61 bytes.
The 31-byte assembly remains active. A further attempt needs a way to
preserve both immediate compares while keeping the pair loop in C.

### Save-slot name editor without two inline updates

An empty Watcom register-binding helper fed from C reproduced the intent
of the length clamp at 16, but the 374-byte object added moves from EAX to
ESI and back. Moving the backspace decrement into C yielded 373 bytes:
Watcom moved the length to ESI before the second NUL store, eliminating
the original indexed minus-one store and adding register moves. The
shipped 370-byte implementation retains both inline updates. Revisit
with the name length live in ESI across the range check and terminator.

### VESA draw-page window number

Replacing the inline EBX clear with a C zero, with or without an empty
EBX binding, gave 162 bytes against the 164-byte reference. Watcom reused
the zero inferred from the protected-mode window test. An empty EBX
clobber made it emit the clear again, but then the earlier pointer test
became a memory compare. A further attempt needs to keep the pointer
load and test in EBX while allowing the compiler to regenerate the clear
on the BIOS path.

### Map loader dword fills without inline instructions

Replacing all three clear sequences with Watcom's memset intrinsic produced
437 bytes against the 401-byte reference. Replacing only the sector clear
produced 412 bytes and kept all 15 relocation targets. Watcom selected a
byte count, an extra EDI save, and a REP STOSW/STOSB sequence. The target
uses a dword count and REP STOSD. An indexed C dword-clear loop reached
404 bytes but still emitted scalar stores and changed the frame layout.
The bitmap addresses and dword counts can now come from C. A further
attempt needs a compiler-recognized dword fill that preserves
the register state across the next read.

### Menu loop entry

The 17-byte entry still comes from assembly. Watcom schedules the argument
copies into EDI and EBP before storing the count. A volatile parameter
variant instead stores the count before loading the ESI row pointer.
Disabling scheduling moves the EDI copy ahead of the ESI load. The
original loads ESI, stores the count, then copies the other arguments.

### Menu entry mask shift

Replacing the inline shift with a C expression using a byte count added
an AND ECX, 255. Reading the full shift register and masking to the x86
five-bit count instead added an AND ECX, 31. The target shifts directly
by CL, so the inline shift remains.

### Save-slot preview rendering

A register-constrained camera and overlay probe generated 577 bytes
against the 579-byte reference. It reproduced the original saved
registers, frame slots, and listener indexing. Watcom still rearranged
the camera coordinate and horizon interpolation, and allocated the
packed weapon arguments differently across the overlay call. A
579-byte variant matched only 138 byte positions and failed relocation
verification. Keep the camera and overlay register lifetimes separate
when probing the scheduling differences.

### Software float-to-integer truncation shifts

With `/4r /s /or`, direct C shifts from the CL byte value introduce a
six-byte `and ecx,0xff` ahead of the shift. The saturation path also
shares the right-shift tail when both paths use the same C expression.
Preserve live CH and verify each fixed entry when testing a replacement.

### Mirror aperture comparisons

A C comparison using direct sector-field addresses and `/4r /s /or`
loaded the ceiling into EBX before comparing it to EDX. The target
compares EDX directly to the indexed field. The extra instruction
added two bytes and consumed a register used by the following scan.
The sector address calculation now matches in C, so a retry can focus
on selecting a memory operand for the two comparisons.

### Recycled stream open flags

With `/4r /s /or`, the register-constrained allocator matched the
instruction sequence and all six relocation operands except at the
recycled stream flag update. Watcom emitted three-byte OR EDI, 3
instead of four-byte OR DI, 3 even with a DI binding and explicit
unsigned-short cast. The allocator now uses C for the other 164
bytes. A retry needs to preserve the operand-size prefix while
keeping the flags in EDI for the later dword store.

### DOS parser next-word cursor

With `/3r /s`, computing the cursor in C and binding it to EBP emitted
the expected LEA but added an EBP save and restore around the 233-byte
parser. Watcom also reported E1122 for the auxiliary's EBP modification.
The parser's retained assembly frame already saves EBP and uses it for
the next-word pointer. A retry needs a compiler-managed frame that
preserves the original stack-slot positions and EBP lifetime.

### Printf decimal character load

With `/3r /s`, widening the C byte load emitted MOVZX EDX,[EAX].
The original clears EDX and loads DL separately. A split C load with
a DL binding instead copied EBX into EDX and zeroed EDX with EBX,
adding two bytes at each digit loop. Both loops retain the original
four-byte zero-and-load sequence. The arithmetic and character
handling around those two sequences now match in C.

### Fixed-point formatter entry

With `/3r /s`, assigning the incoming cursor and spec pointer in C
while storing the original number in the local magnitude added a
two-byte MOV EDI, EDX. Watcom kept a second copy of the input across
the sign check. The entry retains its two register moves. A retry
needs to let the original EDX value serve both the first stack store
and the sign check without extending its live range into EDI.

### Printf callback literal-byte setup

With `/3r /s`, passing the literal directly as an unsigned callback
argument emitted MOVZX EBX, CL and MOV EDX, EBX around the state's
address calculation. The original clears EDX and moves CL into DL
after preparing that address. The callback itself now compiles from
C. A retry needs to preserve the separate zero and byte-load encodings
without allocating EBX as a temporary.

### DOS spawn path split

With `/3r /s`, the C split-path argument setup was two bytes
larger. Watcom loaded the buffered path into EAX and then added it
to EDX. The original adds the stack field directly to EDX. The
surrounding pointer calculations now match in C, so a retry can
focus on selecting the memory operand without changing the push
order of the two stack arguments.

### Printf value converter entry type load

With `/3r /s`, reading the type directly from the C format-state pointer
inserted MOV EAX, ESI before the byte load and grew the routine to
1,099 bytes. The target loads AL directly from the ESI-relative field.
Using a volatile byte load kept the extra move. The rest of the entry
setup now compiles from C, so a retry can focus on keeping the format
state in ESI across the AL load and precision reset.

### Menu glyph stack arguments

With `/4r /s /or`, staging all sprite arguments in C changed the
frame and moved the loop index from ESI to a stack slot. Watcom
also kept the font index on the stack. The candidate emitted 341
bytes against 301. The clip rectangle edges now compile from C.
Keep EBP and ESI live across the remaining argument setup before
trying to move the sprite call out of its auxiliary body.

### Wall projection stack reads

With `/4r /s /or`, using a typed pointer bound to ESP for the
final-column frame grew the 919-byte routine to 925 bytes. At
`0x477c0`, Watcom copied ESP into a general-purpose register
before loading the field. The frame loads still use direct ESP
operands. Projection and endpoint calculations around them now
compile from C.

### Proximity sight-call EBP loads

With Watcom 10.5 and `/4r /s /or /os`, replacing both remaining sight
loads with C produced a 359-byte routine when the compiler omitted the
EBP save and restore. A 361-byte variant kept all 27 LE relocation sites
but differed at two byte positions because Watcom used ECX for sprite X.
ECX already holds the sprite sector at that point. The saved frame and the
two sight coordinate loads into EBP still account for 25 inline bytes.

### Actor movement range and route setup

With Watcom 10.5 and `/4r /s /or`, rewriting both coordinate
differences together grew the 326-byte routine by two bytes. The
horizontal difference loaded sprite X into EBX before subtracting,
whereas the original subtracts directly from memory. Volatile loads
kept the extra register move. A C rewrite of the route call also moved
the attack-target stack read ahead of the actor-kind store. Keeping that
read and store together preserves the original ordering while the route
call now compiles from C. The turning-state assignment emitted a constant
load into DL and a register-to-memory store, adding one byte compared
with the original immediate-to-memory store.

### Display-page destination alignment

With Watcom 10.5 and `/4r /s /or`, eight C variants of the low-bit
destination checks copied EDI to EBX and tested BL instead of testing
EDI directly. The routine shrank from 413 to 411 bytes and changed the
short jump displacement at `0x5d178`. Keep the full-width EDI tests
beside the string stores. The page loop and tail tests compile from C.

### Sprite-sequence coordinate stores

With Watcom 10.5 and `/3r /s /or`, the C frame and initial coordinate
stores produced 481 bytes instead of 477. Watcom copied EAX to EBP and
EDX to ECX before the first two stores. Retaining the two original
stores lets Watcom generate the frame and the remaining stack accesses
except for a sector read beneath pending movement arguments. A later C
variant reduced the difference to one redundant `mov ebp,edx` at entry
(479 bytes).

### Teleport destination sound arguments

Watcom 10.5 kept the 501-byte size when the positional-sound argument
expressions and call were moved into C. One variant moved each ECX
coordinate load after EDX, EBX, and EAX setup, changing 34 byte positions
and shifting sound-name LE operands. Explicit register-bound statements
preserved all 20 LE sites but still reordered setup, with 25 differing
byte positions. Keeping the stack arguments and ECX coordinate reloads
inline lets Watcom emit the rates, gains, names, masks, and calls from C.

### Route destination Y-bound operands

Watcom 10.5 with `/4r /s /or` compiled the 126-byte zone-bounds block
to 128 bytes when both destination Y comparisons were written in C.
It loaded the stack slot into ECX before comparing instead of using
a memory operand. Replacing only the first comparison moved the same
extra load to the second one. Both Y comparisons remain inline while
the X comparisons, zone records, and actor checks compile from C.

### Route crossing indexed loads

A direct C rewrite of the 201-byte zone-crossing block produced Watcom
10.5 internal compiler error E1119 under `/4r /s /or`. In a reduced
variant, rewriting the first 147 bytes emitted 162 bytes. Watcom copied
the live index into another register and expanded the parallel waypoint
and sector loads into separate address arithmetic. The verified version
keeps the indexed byte, X-coordinate, and sector loads inline while
calculating the crossing and updating the sprite in C.

### Palette table stack arithmetic

Watcom 10.5 `/4r /s /or` emitted 657 bytes for a 649-byte table builder
when four stack-slot additions were written in C. It loaded each
operand into a temporary register before adding. The original adds
directly from memory. Keeping those four memory operands inline avoids
eight extra bytes.

### DOS environment selector load

Under Watcom 10.5 `/4r /s /or`, the inline word-operand spelling of the
DOS selector load adds a `66h` prefix to the original six-byte
instruction. The dword-operand form fails with E1156. Hand-encoding the
opcode alongside a separate address directive put the OMF fixup two
bytes too early. The exact build retains the assembly segment setup.

### Slope tile lock immediate store

Watcom 10.5 `/4r /s /or` emitted a 52-byte tile touch when the lock set was
a direct C byte assignment, compared with the original 51 bytes. Direct,
volatile, and signed byte stores used a load into DH followed by a store.
The exact version retains the seven-byte memory-immediate store while C
generates the lock test and usage bitmap update.

### Board entry Y coordinate load

Watcom 10.5 `/4r /s /or` introduced an extra register move when the Y array
load was expressed directly in C. The reference indexes the Y array with
EAX and loads straight into EDI. The exact rewrite retains that load inline.

### DOS descriptor writer stack frame

Watcom 10.5 rejected a register-only auxiliary with an EBP input, and an
entry pragma listing EBP as modified, with E1122. The reference saves
EBP and uses it to hold the byte count across both DOS calls. The exact
version preserves that frame setup and EBP assignment inline.

### CD lead-out frame addition

With `/4r /s /or`, a register-bound C variant built to the original
435 bytes and preserved all 19 LE references. Watcom emitted `add eax, ecx`
before clearing EBX, reversing the order of those two instructions. The
exact rewrite calculates the 150-frame subtraction in C and retains the
preceding frame addition inline.

### Slope wall reciprocal shift

A direct C variable shift produced the original instruction, but the
degenerate-wall fixture reaches exponents outside the valid C shift range.
Masking the count in C added three bytes under Watcom 10.5 `/4r /s /or`.
The exact source keeps the x86 shift and its hardware-masked count inline.

### Slope wall length exponent branch

Watcom 10.5 `/4r /s /or /bt=dos` emits 64 bytes versus 61 for a signed
byte comparison and explicit scaled-path subtraction. At `+0x12` it emits
`CMP BL,44h` and defers `SUB BL,44h` until after the branch, moving the scaled
table LE site by three bytes. The equivalent unsigned range form
(`(unsigned char)(byte - 0x44) < 0x3c`) emits 67 bytes and first clobbers
live AL with `MOV AL,BL` at `+0x12`. Keep the fused `SUB/JGE` inline until
a defined compiler idiom can reuse the subtraction's flags and keep EAX
intact. Scratch: `work/dsh-next-slope-branch-recheck/RESULTS.txt`.

### PCM input sign extension and register-copy encoding

Watcom 10.5 `/4r /s /bt=dos` emits `CWDE` (`98`) for a direct signed
short-to-long conversion into EAX, instead of `MOVSX EAX,AX` (`0f bf c0`).
The first meaningful mismatch is at `mix_mono_to_mono_signed_8_+0xa`;
the group shrinks from 6,976 to 6,848 bytes. The equivalent EBX conversion
does match and is restored to C. Do not repeat the direct EAX cast.

A full-register C replacement of the duplicate-left helper keeps the
6,976-byte group size but emits `89 c3` instead of `8b d8` in 16 spans.
Both encode `MOV EBX,EAX`; exact operand-direction encoding remains the
obstacle. First mismatch: `mix_scaled_mono_to_stereo_signed_8_+0xa`.
Further work needs an evidenced instruction-selection hypothesis rather
than equivalent register-identity spellings.

### PCM output byte packing

Under `/4r /s /or /bt=dos`, unsigned C masks/shifts for `MOV BL,AH` and
`MOV AL,BH` generate shifts, masks, and ORs instead of byte-register moves.
The first affected functions grow from 20 to 34 bytes at `+0x8`.
Left-only, right-only, and combined group sizes are 1,442, 1,440, and
1,498 bytes versus the required 1,384. High-byte register selection needs
a new compiler-supported idiom; repeating equivalent packing expressions
does not address the failure.

An initialized unsigned-long byte-subobject copy does recover byte-register
MOVs, but chooses `88 e3`/`88 f8` instead of required `8a dc`/`8a c7`.
All four unsigned stereo-eight spans differ only in opcode direction (31/89
bytes unchanged); signed forms also change scheduling or allocate EDX with
saves/restores. Full group: 1,392 versus 1,384 bytes, 24/32 spans exact.
No variant is integrated. Next require instruction-selector evidence, not
more equivalent byte-copy expressions. Evidence:
`work/dsh-r1-pcm-output/RESULT.md`.

### PCM whole-caller register allocation

The high-byte loads are now compiler-backed through direct caller edits or guarded C placements. Consolidating them into complete caller source still fails under `/4r /s /bt=dos`: applying initialized-union getters globally emits 7,120 bytes instead of 6,976. The first mismatch is `mix_mono_to_mono_unsigned_8_`, where a saved EDX and `MOV EDX,EAX; MOV DH,[ESI]; MOV EAX,EDX` replace the direct AH load. Full-width EAX/EBX getters qualify two swapped signed caller shapes, but do not remove the broader lifetime pressure. Next explain EAX availability in a remaining caller rather than repeat global or split-clobber matrices. Evidence: `work/pcm-full-width-caller-next/REPORT.md`.

### Actor tile lookup and raw save modes

The loader reads actor modes and active flags without validating their domain.
Although normal initialization/writers keep live actors and modes in range,
actor 500 with mode 9 reaches beyond the 4,509-short tile object. A C pointer
load is therefore not accepted merely because ordinary-save fixtures match.
The original eight-byte indexed machine load remains; row/mode/template
arithmetic is still compiler-generated. Further removal needs a truthful
backing-storage/domain model, not a declared array bound or silent clamping.

### Route dispatcher shared-frame continuation interface

The earlier exact C conditional calls used `void(void)` declarations for
resolver definitions taking a `long frame_slot` anchor. `aborts` generates
tail transfers but does not establish compatible C function types. The two
original combined compare/conditional-transfer helpers are restored, with
matching `void(long)` target declarations used only as assembler symbols.
This returns 21 bytes to inline attribution, not a machine-code regression.

With `/4r /s /or /bt=dos`, void-entry GetSP and pointer-valued GetSP designs
materialize ESP in a general register before frame accesses. Explicit ESP
pointer parameters fail with E1122. Keeping C conditions around inline
unconditional JMP helpers grows the dispatcher from 92 to 94 bytes: at
`+0x19`, six-byte `JE near` becomes `JNE +5; JMP near` (seven bytes);
the second exit expands similarly. An alias name alone does not establish
a valid omitted-argument contract. Do not repeat these variants without a
new documented, type-compatible frame interface.

### Heap rounding byte-mask allocation

Watcom 10.5 `/4r /s /or /os /bt=dos` moves the byte-view rounding mask from
DL to CL and adds ECX save/restore when the unsigned-long representation is
accessed through C byte pointers. The exact heap source is retained. A new
probe must address allocation and byte-operand selection, not merely use
another spelling of the object-representation view.

### Ceiling scan-column near-branch encoding

Extracting ceiling scan-column's
first empty-column test instead generates short `7d 5a` rather than the original
near `0f 8d 5a 00 00 00`, shrinking its span from 142 to 138 bytes and the tail
from 752 to 748. That condition remains inline. Future extraction must preserve
the original near selection rather than repeat the same C conditional.
Evidence: `work/dsh-r2-ceiling/v3-report.json`.

### Mouse-menu deferred argument cleanup

An empty-clobber EBP push helper
hoists `XOR EBX,EBX` before the push; retain the original conservative helper
clobbers to preserve scheduling. A full-expression formatting-result experiment
still performs argument cleanup immediately after CALL, ahead of the original
row-pointer load. Complete size stays 550 bytes, but first mismatch is +75 and
six LE sites move. Keep the two deferred caller cleanups inline; expression
sequencing alone is not evidence of original stack-cleanup scheduling.
Evidence: `work/dsh-r2-mouse/v3.json` and `HANDOFF.md`.

### Software unsigned integer to float rotate

With `/4r /s /or`, the Watcom `_rotl` and `_lrotl` intrinsic probes
emitted 49 bytes against the 43-byte reference. Both inserted
`and ecx, 0xff` to widen the rotate count from CL. The reference uses
the count already in CL. The exact version keeps that rotate inline.

### Software signed integer to float tail transfer

With `/4r /s /or`, the all-C signed wrapper emitted 21 bytes versus 17.
Watcom used `test eax,eax` and a near conditional branch to the unsigned
entry. The original uses `or eax,eax` and a two-byte short branch. The
exact variant keeps the four-byte entry test and branch inline.
With only the wrapper in its analysis span, Ghidra treated the call to the
preceding unsigned entry as a branch and omitted the sign-bit OR. The
reference listing confirms both the short tail transfer and the returning
call. Use both routines when interpreting this control flow.

### Palette bucket final LEA

Watcom 10.5 `/4r /s /or /bt=dos` restores all preceding bucket arithmetic
exactly with register-only ECX/EBX identities. A fully C final sum emits
491-492 bytes versus the initializer's 490: at `+0x126`, Watcom splits
the three-term LEA into ADD plus LEA. Keep the original four-byte LEA;
next require a compiler idiom that combines both registers and the bias.
Evidence: `work/palette-next/pcb4.c`, `pcb5.c`, `pcb6.c`, and `partial.c`.


### Palette channel weight lifetimes

With Watcom 10.5 /4r /s /or /bt=dos, per-iteration ESI weight capture and
an ECX product identity emit 507 bytes versus 490. The first mismatch is
a new SUB ESP,4 before the original PUSH ECX. Earlier getter-only products
used ESI as an indexing temporary. Green/blue products remain inline;
next require a weight-lifetime model without an added compiler stack slot.
Evidence: work/palette-distance-next/iteration.c.

### Clip-edge binding order and CWDE selection

Watcom 10.5 /4r /s /or /os /bt=dos swaps the two pointer moves at +0x6,
even with separate ESI/EDI identity calls. Native signed-short distance
selection emits MOVSX EAX,BX instead of CWDE at +0x0f and grows 104 bytes
to 106. Next resolve the source lifetime/type boundary; do not repeat
equivalent cast expressions. Evidence: work/clip-complete-next/sbind.c,
taxis.c and work/terminal-native-next/ corresponding objects.

### Palette clear alignment test lowering

The remaining alignment primitives are intentional. Under /4r /s /or
/bt=dos, fully C address tests copied EDI into EAX and used TEST AL,
destroying the zero fill value; retaining a C zero local instead added
MOV EDX,EAX and reloads, also disturbing the bucket counter in EDX.
The integrated hybrid restores other count/tail control exactly.
Next require a full-width EDI-test idiom that preserves EAX and EDX.
Evidence: work/palette-clear-control/rawvalue.c and hybrid.c.

### Teleport destination preparation lifetimes

Native destination preparation grows 334 bytes to 338 under /4r /s /bt=dos.
The first meaningful mismatch is earlier at +0x7f: projectile index widens
from DI rather than DX, followed by an added MOV EDX,EDI. The isolated
location calculation is exact and integrated. Next model register lifetimes
across the full routine before replacing preparation and destination copies.
Evidence: work/terminal-native-next/prep.c and whole.c.

### Main-menu shared frame

`dispatch_main_menu`, `/4r /s /or /bt=dos`: 507 C-linked image bytes, 30 C LE sites, and 2 retained ASM body bytes. Four instruction-aligned C phases cover source bytes 0â€“41 exactly once. The original 32-byte jump table and alignment byte remain assembly; the checked compiler table is unlinked. The 1,442 behavior cases and two controls pass. Watcom emits the shared guard once, linked at two disjoint original addresses: 13 additional linked image bytes and zero new unique compiler bytes. The final 2-byte false-path JMP is the only blocker: Watcom merges the source flow. Preserve its original opcode width. Evidence: `work/menu-guard-build/validation.json`, `work/menu-guard-audit.json`, and `work/menu-guard-handoff.json`.

### Sprite path movement: remaining lifetimes

The production build links 873 bytes across 109 spans and retains 284 assembly
bytes. The accepted main context is still 1,139 bytes; its first mismatch at
`0x19801` reloads an input before the original frame stores. The isolated
X context uses EAX for the scale byte at private `0x18` instead of ECX;
its load and final multiply stay excluded. Keep the current qualified contexts
in `work/path-movement-frame-next`. Next test remaining visibility-result
and temporary-register operations in isolated contexts, preserving the accepted
frame and call contracts. Flags: Watcom 10.5 `/4r /s /or /bt=dos`.

### Sprite waypoint target: remaining blocker

The production build links 654 exact bytes across 39 spans from the preserved
`sptarg18` C context. The remaining 180 assembly bytes cover unmatched register
lifetimes and scheduling. The whole `sptarg23` candidate still differs first
at a hoisted `mov edi,ecx` at `0x19c83`, despite its matching 834-byte size.
Keep the normalized search/row source and selected-trace source as merge
references. Further work must preserve the 32-byte frame and all eight slots.
Evidence is in `work/path-target-next/evidence.json`; the older whole-candidate
comparison remains in `work/sprite-path-target-next/evidence.json`.

### IPX initializer: ES boundary and lifetimes

Watcom 10.5 flat model rejects modifying ES with E1122. Keep the original raw
INT 2F boundary; the historical companion preserves ES only while unlinked
and documents binder relocation behavior, not C restoration or IPX coverage.
With `/4r /s /or /bt=dos`,
`work/serial-init-next/historical_lifetimes.c` first diverges at `0x41804` in
peer-ID arithmetic. Using EBX as the identity for joint5 disrupts other
lifetimes. Next retain the interrupt prefix and isolate partial-sum lifetimes. Comparison:
`work/serial-init-next/compiler/joint4.report.json`.

### Wall occluder intersection arithmetic

Watcom 10.5 with `/4r /s /or /bt=dos` rejects `__int64`. An unsigned pair adds the low word, then emits `CMP/SETB` and two high-word adds in place of the original `ADC`. A right-shift/left-shift/OR pair likewise expands instead of emitting `SHRD`. Probe pinned compiler built-ins or a same-version C idiom that exposes the carry and paired shift before changing the production spans.

### Menu entries: original local frame and helper edges

Watcom 10.5 `/4r /s /or /bt=dos` supplies 1,183 exact bytes; 349 remain assembly. The complete LOCAL52 C model emits 1,560 function bytes versus 1,532 and allocates 56 local bytes instead of 24, with a private Y spill at ESP+0x34. Its 38 new selections preserve the original count, selection and row slots. Keep the prologue, unmatched frame accesses and original dispatch table. Evidence: `work/menu-whole-frame-next/proof.json` and `work/menu-frame-video-build/validation.json`.

The plain-row context has a private dword across strlen; the centered context reloads the row before the font push. Unmatched slider and toggle fragments still need the packed x spill, clip-bound registers and caption/EBP lifetimes. Recover these in the original live frame rather than placing private wrappers or cleanup. The height loop now has 74 of 80 bytes restored; retain its entry jump and final compare/branch. The row-origin helper still requires its exact EAX/EDX/EDI input contract. Complete-function behavioral success does not qualify unmatched frame operations.

For the menu loop, index-only and whole-frame volatility both emit a 1,572-byte body with rows in EBX and Y at ESP+0x34. A no-argument EDI getter emits 1,474 bytes but frees EDI for phase loads, losing Y. Neither qualifies new loop selections. Keep an actual Y value live; next test explicit EDX allocation at the loop test. Evidence: `work/menu-live-loop-next/static-findings.json`.

### Pushmove whole-C setup and wide arithmetic

Watcom 10.5 `/4r /s /or /bt=dos` reproduces the original 18-byte entry with a live 16-byte record holding near height, pass status, sector and Z pointers. Six guarded setup selections are integrated. Remaining differences are queue reseeding order and swapped queue-index/wall-stop slots at ESP+0x38/+0x34. Preserve unmatched loads and branches; private Q30 calls and the return still differ from the inline math/shared epilogue. Caller-cleaned field contexts now cover 21 exact accesses; next preserve the original reseeding order in the whole C model. Evidence: `work/pushmove-live-prefix-next/REPORT.md` and `work/watcom-stack-family-next/REPORT.md`.

### Board environment frame and later-stage ordering

Watcom 10.5 `/4r /s /or /bt=dos` emits a 3,493-byte C context versus 3,579 original bytes, with 252 versus 253 DATA fields. The linked trigger sections match, but the private frame is 0x28 versus 0x2c and the player home is ESP+0x20 versus +0x24. A wide player cursor changes link loads to MOVSX without growing the frame; homing the actual pulse shade grows it to 0x30 while leaving the player home unchanged. The next pulse loop also changes the order of its sector-index and clock reads. Next derive the missing original slot lifetime and access ordering from real fields; do not add unused padding or repeat the wide-cursor/shade-home probes. Evidence: `work/board-environment-c-next/REPORT.md` and `work/board-env-frame-next/REPORT.md`.

The separate caller-cleaned pulse contexts now cover 145 of the 158 phase bytes. Only 13 ingress and loop-branch bytes remain assembled; a whole-context replacement still needs exact branch layout and frame allocation. Preserve the full EAX/EDX/EBX carry semantics when consolidating the selected operations. Evidence: `work/board-hinge-build/validation.json` and `work/board-hinge-audit-final.json`.

The separate teleport model emits 201 bytes versus the 193-byte phase under `/4r /s /or /bt=dos`. Its two exact placements cover 146 bytes. The remaining head uses `MOV EBX,EAX; MOV BX,[first_player]` instead of `MOV AX`; the tag test folds to a word comparison and the link/frame path introduces EBX transfers. Next recover the real player-cursor lifetime in the full owner before consolidating these sections. Evidence: `work/board-teleport-context-next/REPORT.md`.

The panning phase retains six assembly bytes: the wall-X ingress/backedge and the floor BL transfer. The `/4r /s /or /bt=dos` wall-X context has a private ECX save and extra carry transfers, changing branch distances; its missing frame/range operations are already supplied by checked pulse contexts. The floor context emits full-width `MOV EBX,EAX` before its sector load instead of the original later `MOV BL,AL`. Next consolidate the true EBX lifetime and whole loop layout, preserving upper bits and volatile order. Evidence: `work/board-panning-context-next/REPORT.md`.

The isolated moving-sector C model emits 610 bytes versus the 555-byte phase under `/4r /s /or /bt=dos`. Its private EBP save and four-byte local add an eight-byte frame bias; separate C field helpers cover the qualified frame operations, but EBP allocation still changes limit/player-Y values and loop bookkeeping. The 90 remaining bytes also include unmatched control transfers. Next model the actual EBP lifetime and whole-loop layout without padding or false preservation contracts. Evidence: `work/board-moving-context-next/REPORT.md`.

The isolated hinge C model emits 997 bytes versus the 895-byte phase under `/4r /s /or /bt=dos`. Its private EBP save and sixteen-byte local bias leave frame addressing, temporary allocation and several control transfers different. Checked frame/CMP contexts cover the qualified stack operations; 227 bytes remain assembled. Next reconstruct the actual EBP and outgoing-argument lifetimes before consolidating, preserving the disabled sound`s RET 8 and rotation`s RET 12. Evidence: `work/board-hinge-context-next/REPORT.md`.

The late rotation/grouped-motion models emit 244/1,158 private bytes for 183/1,075 original bytes with `/4r /s /or /bt=dos`. Checked loop and field contexts supply 1,023 bytes; 235 remain assembled. Next recover the actual outgoing rotation argument layout and wall/player cursor lifetimes before consolidating private frame accesses, increments and loop branches. Preserve callback reload order and the signed low-word wall bound. Evidence: `work/board-late-motion-next/REPORT.md`, `work/board-late-fields-next/REPORT.md` and `work/board-late-integration/accepted.json`.


### Player movement context allocation

Activation contexts cover 501 of 537 bytes and all 33 DATA sites; eight branches retain 36 assembly bytes. With Watcom 10.5 `/4r /s /or /bt=dos`, a full-context trial returning the genuine raw ESI and sequencing coordinate stores before RNG emits 553 bytes. It removes the ESI save, moves the inherited event from ESP+0x14 to +0x10, and chooses EDI rather than EBP for linked X. X/Y stores split across outgoing pushes; no retained branch matches its original displacement. Next recover the actual live save/home and argument staging before retrying branch layout; do not add padding or repeat the raw-ESI-return trial. Evidence: `work/player-activation-flow-next/REPORT.md`.


### Vertical damping sign and final store

The remaining 14-byte tail includes an eight-byte ADD/SBB/CMP/ADC sign producer and six-byte SUB [EDX+velocity],EAX. The full-context comparison form emits SETG/SETL. A separate unsigned volatile compound subtraction under Watcom 10.5 `/4r /s /or /bt=dos` emits 13 bytes, saves EBX, materializes the velocity base in EAX and moves the DATA field from +2 to +4. Arithmetic matches, but EAX is clobbered. Next preserve the real EAX sign as a returned value before testing address folding; do not repeat the void compound-store form. Keep the tail assembled. Evidence: `work/player-vertical-damping-store-next/REPORT.md`.

### Split-screen argument scheduling

With `/4r /s /or /bt=dos`, the whole view context saves ESI/EDI and an angle scratch, shifting its inherited frame by 12 bytes. Direct drawrooms arguments remove that frame but load local Z before Y/X and remote horizon before angle; reordering volatile accesses during placement is not accepted. Binding its short angle to `[cx]` also adds a third stack argument and breaks the real RET-8 contract; retain `[ecx]`. Recover the surrounding renderer's actual local lifetimes before another whole-phase probe. Evidence: `work/render-gameplay-view-direct-next/` and `work/render-gameplay-view-angle-next/`.


### Renderer middle frame and map scaling

The 565-byte middle phase emits a 584-byte context with Watcom 10.5 `/4r /s /or /bt=dos`. Separate contexts cover the complete sector-visibility operation and the map frame reads. The remaining map scale still needs the original ESI player and EBP zoom lifetimes: the signed C surrogate emits three divisions instead of the wide multiply/divide. Recover that wide product and surrounding frame before another whole-phase trial; do not compensate with padding or false callee clobbers. Evidence: `work/render-gameplay-middle-next/REPORT.md` and `attempt-1/bound-virtual.disasm`.


### Split-view routing and frame layout

The isolated 518-byte selection model emits 529 bytes under Watcom 10.5 `/4r /s /or /bt=dos`. Its first private short JNE differs from the owner's near JE to the map continuation; a 12-byte private frame bias and spilled best score leave routing, frame and winner operations assembled. Next recover the genuine F+0 homes and ECX score lifetime before another whole-phase probe. Preserve the carried winner when no score improves; keep the original distance island outside native credit. A whole-owner model must also account for the unwritten F+0x40 home on all-INT_MIN paths; do not replace this input with an uninitialized C local without proving write dominance. Use the isolated model rather than repeating the whole-prefix limb-arithmetic trial. Evidence: `work/render-gameplay-selection-next/REPORT.md`.


### World frame and argument staging

The 774-byte region emits an 833-byte context with `/4r /s /or /bt=dos`. The split counter read has a four-byte private bias; the single-view body has a 20-byte bias, uses EAX instead of EBP for the cached handle, and explicitly masks shift counts. Recover genuine owner-frame and carrier lifetimes before consolidating the remaining frame accesses, clip loops and call arguments. The separate clip contexts restore 123 of 131 loop bytes, including the complete 48-byte post-draw loop. The remaining eight bytes are two minimum register transfers and the pre-draw entry/back-edge branches; preserve the successful trailing width checks. Preserve chronological clip reads and the 200-by-320 rectangular tile orientation. Evidence: `work/render-gameplay-world-next/REPORT.md` and `work/render-gameplay-world-corrected-next/attempt-1/placement.json`.

### Timed-message offset and width registers

The 200-byte phase emits 205 bytes with `/4r /s /or /bt=dos`. The natural ESI save aligns the F+8 suffix, but the private width-to-EDI copy shifts the initial JBE displacement by two bytes, and offset/width carriers differ from owner EBP/ESI. A BP-return trial emits 215 bytes: Watcom retains width in EDI and offset in ESI, adding EAX-to-EBP exit copies without increasing the 158 qualified bytes. A return-only ABI change does not solve allocation. Next recover those actual long-lived register roles while preserving callback rereads and the signed deadline comparison; avoid artificial saves or false clobbers. Evidence: `work/render-gameplay-timed-offset-next/`.


### Weapon-overlay outgoing argument staging

Watcom 10.5 `/4r /s /or /bt=dos` emits 134 bytes for the 115-byte phase; 104 are qualified. The private EDI save and X local keep Y in EDI rather than the original EAX and defer both outgoing pushes. The remaining 11 bytes are the enabled branch and Y/push staging. Recover the real caller argument lifetimes before consolidating this prefix; preserve the ordered signed input/sector reads and the callee's RET 8. Evidence: `work/render-weapon-staging-next/attempt-2/`.


### Actor profile two: mode-two frame and inherited sector

Watcom 10.5 `/4r /s /or /bt=dos` emits 1,455 bytes for the original 1,515-byte routine. Five qualified sections replace 76 bytes; 1,439 remain assembled. The private context has a 64-byte frame versus 48 and caller-cleaned arguments versus original RET 12. Original local ESP+0x20 reaches updatesector before a write; the explicit private inherited-sector argument preserves that input, including overlapping-sector seeds. Do not initialize it to a fixed sector or claim whole-routine ABI equivalence. Recover the original frame and caller-owned seed before extending placement. Thirty-one ABI-stubbed callback/memory traces agree and visit all original/private branch sites; they do not establish all branch outcomes or real engine behavior. Evidence: `work/actor-profile-two-mode-two-next/attempt-3/`.

### Moving-sprite physics: frame and index lifetime

Watcom 10.5 `/4r /s /or /bt=dos` emits 1,239 bytes/79 DATA LE sites versus 1,343/80. Five placed operations qualify 92 bytes; 1,251 remain assembled. First mismatch is frame 0x2c versus 0x30 at +8, followed by a signed EDI list index instead of the original EAX conversion/AX load and ESP+0x24 home. An initialized word/dword union with a volatile index home instead emits 1,590 bytes, frame 0x28 and an ESI home at ESP+0x10. Recover the complete owner-frame roles before widening placement; a volatile index alone does not recover the layout. The readable whole model passes 22 focused scenarios with modeled engine callbacks; modulo-dword reflection produces correct output words but shorter code than the original double-width products. It does not qualify whole bytes or ABI/frame placement. Evidence: `work/moving-sprite-physics-next/REPORT.md` and `work/physics-tile-modes-build/`.

### Sequence start: original save set

Watcom 10.5 `/4r /s /or /bt=dos` emits 1,158 bytes versus 1,017 for the aggregate context with a volatile short argument. Its argument push and all original local ESP homes now agree, but it omits the original EBP save (first mismatch at 0x11fe2). The scalar context remains 971 bytes with a different decoded-sequence home. Together with the positive-tile helper, qualified placements cover 316 bytes; 701 remain assembled. Recover the original save set and register lifetimes before whole placement. Both contexts pass 28 bounded original/private scenarios; callbacks are simulated, GS/audio and actual fatal exit remain untested. Evidence: `work/start-sequence-next/argument-home/REPORT.md` and `work/sequence-floor-debris-build/`.


The six-tile classifier has the original six CMP EDX/JE pairs under the same flags, but the ordinary-path gap remains 41 instead of 39 bytes in the closest context. First mismatch is the rel8 at 0x120f3 (0x51 versus 0x4f); no branch rewriting is accepted. The next useful probe must recover the ordinary flag-test/clear/sector-load allocation and its 39-byte gap, rather than changing the comparison expression again. All signed-short inputs classify correctly, which does not qualify placement. Evidence: `work/sequence-classify-next/REPORT.md`.


### Mouse-held sprite: predicates and motion lifetimes

Watcom 10.5 `/4r /s /or /bt=dos`: the 1,084-byte context and three ordinary helpers qualify 423 of 1,159 original bytes, preserving the six saved GPRs and 28-byte frame. Button word masks and six signed-index prefixes now match. Remaining field predicates and drag/Z register lifetimes still differ. The centered-flag helper reads through AX and clobbers the index product; a byte-offset interface adds base materialization and EAX save/restore. Keep the original record index live when trying to recover its DX mask operation. Three private branch displacements differ and remain assembled. Private clamp paths emit extra volatile bias writes, so they are not trace-equivalent and receive no credit. Evidence: `work/held-sprite-next/abi-repair/REPORT.md`, `work/held-button-next/` and `work/held-buttons-build/`.

### Video-mode menu saved-local layout

Watcom 10.5 `/4r /s /or /bt=dos` produces a 904-byte private function versus the 898-byte owner; 533 bytes are placed. The first mismatch at +0x2a stores mode at ESP+4 instead of ESP+8, with height in the opposite home. Snapshot donors qualify 25 additional bytes through separate contexts. The saved focus-switch probe recovers the repaint comparison tree but reloads the arrow coordinate from the stack instead of pushing ECX, widening that path by five bytes. Next retain the focus selector in ECX and investigate snapshot lifetimes after control-flow recovery. Evidence: `work/apply-video-focus-next/HANDOFF.md` and `work/apply-video-frame-next/HANDOFF.md`.
