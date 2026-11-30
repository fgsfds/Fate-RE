; Clip a masked portal wall and dispatch its masked or translucent raster.
BITS 32
ORG 0x4d193

sector equ 0x27c3a0
wall equ 0x2310a0
picanm equ 0x1ed3a0
picsiz equ 0x1e5fe0
pow2long equ 0x14031
move_tile_heights equ 0x1f4020
dwall equ 0x1a63e0
globalpal equ 0x286adc
globalpicnum equ 0x289144
globalshade equ 0x286a88
globalxpanning equ 0x286abc
globalyscale equ 0x286ab4
globalzd equ 0x286a8c
globvis equ 0x286ab8
lwall equ 0x199150
swall equ 0x1a18e0
uwall equ 0x19aa60
globalorientation equ 0x286a84
globalypanning equ 0x286ac0
maskwall equ 0x19b6e0
scan_sector equ 0x1dbde0
scan_wall equ 0x1c2160
xb2 equ 0x1c3160
xb1 equ 0x1c5160
engine_1a3e60 equ 0x1a3e60
engine_19f360 equ 0x19f360
engine_286a9c equ 0x286a9c
engine_289146 equ 0x289146
engine_286ad8 equ 0x286ad8
engine_286a85 equ 0x286a85
engine_140b1 equ 0x140b1
engine_1d5560 equ 0x1d5560
engine_1db5e0 equ 0x1db5e0
engine_1da560 equ 0x1da560
engine_1a8960 equ 0x1a8960
engine_28912a equ 0x28912a
engine_14187 equ 0x14187
engine_2863cc equ 0x2863cc
engine_289124 equ 0x289124
engine_289128 equ 0x289128
engine_289122 equ 0x289122
wallmost equ 0x5e824
prepwall equ 0x4751e
animateoffs equ 0x50758
wallfront equ 0x45313
maskwallscan equ 0x49190
settransreverse equ 0x74450
settransnormal equ 0x743d0
transmaskwallscan equ 0x49dd1
transmaskvline_restore equ 0x4abbe

drawmaskwall_:
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp

; C prepares the original portal frame and computes the height comparison.
section .portal_upper_wallmost align=1 vstart=0x4d20b follows=.text
    jge short .branch_07e
    mov eax, edx
    jmp short .branch_080

.branch_07e:
    mov eax, esi

.branch_080 equ 0x4d213
; C supplies the tile guard, panning, and animation flag test.
section .animation align=1 vstart=0x4d312 follows=.portal_upper_wallmost
    je short .branch_19b

.branch_19b equ 0x4d32e
; C supplies the base visibility, coefficient, and tile scaling.
section .visibility_exit align=1 vstart=0x4d34a follows=.animation
    je short .branch_1d1

section .visibility_product align=1 vstart=0x4d359 follows=.visibility_exit
    imul ebx
    shrd eax, edx, 4

.branch_1d1 equ 0x4d364
section .scale_ceiling_entry align=1 vstart=0x4d3d9 follows=.visibility_product
    jne short .branch_25d

section .scale_floor_entry align=1 vstart=0x4d3ee follows=.scale_ceiling_entry
    jmp short .branch_271

.branch_25d equ 0x4d3f0

.branch_271 equ 0x4d404
; The depth and vertical flip block comes from C.
.branch_2b4 equ 0x4d447
section .occlusion align=1 vstart=0x4d451 follows=.scale_floor_entry
    jmp near .branch_452

.branch_2c3 equ 0x4d456
; C supplies the overlap checks. Preserve their original near exits.
section .occlusion_left_exit align=1 vstart=0x4d46e follows=.occlusion
    jl near .branch_44e

section .occlusion_wallfront align=1 vstart=0x4d480 follows=.occlusion_left_exit
    jl near .branch_44e
section .occlusion_wallfront_exit align=1 vstart=0x4d491 follows=.occlusion_wallfront
    jne near .branch_44e
; C selects the left endpoint and loads and compares the right bounds.
section .occlusion_intersection_select align=1 vstart=0x4d4c1 follows=.occlusion_wallfront_exit
    jge short .branch_334
    mov ecx, ebx
    jmp short .branch_336

.branch_334:
    mov ecx, edi

.branch_336 equ 0x4d4c9
.branch_367 equ 0x4d4fa
; C supplies the mode predicates and clip profile offsets.
section .occlusion_zero_dispatch align=1 vstart=0x4d4d8 follows=.occlusion_intersection_select
    jb short .branch_367

section .occlusion_upper_dispatch align=1 vstart=0x4d4e6 follows=.occlusion_zero_dispatch
    jbe near .branch_3e6

section .occlusion_lower_dispatch align=1 vstart=0x4d4ef follows=.occlusion_upper_dispatch
    je near .branch_41b
    jmp near .branch_44e

section .occlusion_zero_exit align=1 vstart=0x4d4fc follows=.occlusion_lower_dispatch
    jne near .branch_44e

section .occlusion_empty_exit align=1 vstart=0x4d504 follows=.occlusion_zero_exit
    jg near .branch_44e

.branch_390 equ 0x4d523
; C supplies the bounds comparisons and prepares the fill registers.
section .occlusion_left_coverage_exit align=1 vstart=0x4d515 follows=.occlusion_empty_exit
    jne short .branch_390

section .occlusion_right_coverage_exit align=1 vstart=0x4d51d follows=.occlusion_left_coverage_exit
    je near .branch_52f

    ; C supplies the fill count tests and arithmetic.
.branch_3af equ 0x4d542
.branch_3b6 equ 0x4d549
.branch_3cd equ 0x4d560
.branch_3db equ 0x4d56e

section .occlusion_fill align=1 vstart=0x4d53a follows=.occlusion_right_coverage_exit
    jae short .branch_3b6

section .fill_odd_byte align=1 vstart=0x4d53f follows=.occlusion_fill
    je short .branch_3af
    stosb

section .fill_short_words align=1 vstart=0x4d544 follows=.fill_odd_byte
    db 0xf3                       ; REP precedes the operand-size prefix
    stosw
    jmp short .branch_3e1
    test edi, 1
    je short .branch_3c0
    stosb

section .fill_align_word align=1 vstart=0x4d553 follows=.fill_short_words
.branch_3c0:
    test edi, 2
    je short .branch_3cd
    stosw

section .fill_dwords align=1 vstart=0x4d565 follows=.fill_align_word
    rep stosd

section .fill_tail_word align=1 vstart=0x4d56a follows=.fill_dwords
    je short .branch_3db
    stosw

section .fill_tail_byte align=1 vstart=0x4d571 follows=.fill_tail_word
    je short .branch_3e1
    stosb

.branch_3e1:
    jmp near .branch_44e

.branch_3e6 equ 0x4d579
; C computes the signed profile deltas for both merge loops.
section .occlusion_upper_merge_jump align=1 vstart=0x4d586 follows=.fill_tail_byte
    jmp short .branch_415

.branch_415 equ 0x4d5a8
; The upper merge loop is supplied by C.
section .occlusion_lower_entry align=1 vstart=0x4d5ac follows=.occlusion_upper_merge_jump
    jmp short .branch_44e

.branch_41b equ 0x4d5ae
section .occlusion_lower_merge_jump align=1 vstart=0x4d5bb follows=.occlusion_lower_entry
    jmp short .branch_44a

.branch_44a equ 0x4d5dd
; The lower merge loop falls through directly to the common advance.
.branch_44e equ 0x4d5e1
.branch_452 equ 0x4d5e5
section .occlusion_advance align=1 vstart=0x4d5f0 follows=.occlusion_lower_merge_jump
    jge near .branch_2c3

; C checks and records the picked wall and tests the raster flags.
.branch_4d1 equ 0x4d664
.branch_503 equ 0x4d696
.branch_51c equ 0x4d6af
.branch_52f equ 0x4d6c2

section .raster_select align=1 vstart=0x4d66b follows=.occlusion_advance
    jne short .branch_503

section .raster_opaque_exit align=1 vstart=0x4d694 follows=.raster_select
    jmp short .branch_52f

section .raster_translucent_check align=1 vstart=0x4d698 follows=.raster_opaque_exit
    je short .branch_51c

section .raster_return align=1 vstart=0x4d6c5 follows=.raster_translucent_check
    jmp near transmaskvline_restore
