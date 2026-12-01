; Draw world-space overlays for the overhead map.
BITS 32

view_state_3ccb equ 0x3ccb
listener_index equ 0x3cfa
projectile_positions equ 0x20a2c
frame_state_20a30 equ 0x20a30
drawline256 equ 0x5446b
rotatesprite equ 0x57181
player_mode equ 0x62f1c
player_sprite equ 0x62f2c
view_state_770bc equ 0x770bc
processed_frame_count equ 0x770d4
engine_1ec920 equ 0x1ec920
engine_1ecd20 equ 0x1ecd20
sprite_visibility equ 0x1ecfa0
picanm equ 0x1ed3a0
tilesizx equ 0x1f2020
tilesizy equ 0x1f4020
next_sprite_in_sector equ 0x1f9ca0
sprite equ 0x2040a0
sintable equ 0x2300a0
walls equ 0x2310a0
engine_2310ae equ 0x2310ae
sectors equ 0x27c3a0
sector_wall_count equ 0x27c3a2
ceil_base equ 0x27c3a4
floor_base equ 0x27c3a8
sector_floor_tile equ 0x27c3b8
engine_27c3bc equ 0x27c3bc
window_bottom equ 0x286b90
window_top equ 0x286b94
window_right equ 0x286b98
window_left equ 0x286b9c
engine_287e7c equ 0x287e7c
presentation_height equ 0x287e8c
presentation_width equ 0x287e90
sector_sprite_head equ 0x28891e
numsectors equ 0x289154

section .text align=1 vstart=0x3279b
draw_map_overlays:
    push esi
    push edi
    push ebp
    sub esp, strict dword 0xa0
    push eax
    push edx
    push ebx
    push ecx
    movsx eax, cx
    mov edx, eax
    neg edx
    and edx, strict dword 0x7ff
    movsx edx, word [nosplit edx*2 + sintable]
    imul ebx, edx
    mov edx, 0x600
    sub edx, eax
    mov eax, edx
    and eax, strict dword 0x7ff
    mov edx, [esp + 0x4]
    movsx eax, word [nosplit eax*2 + sintable]
    imul edx, eax
    mov [esp + 0x8c], ebx
    mov ebx, [engine_287e7c]
    mov eax, [esp + 0x8c]
    mov [esp + 0x88], edx
    imul ebx
    shrd eax, edx, byte 0x10
    mov ebx, [engine_287e7c]
    mov [esp + 0x84], eax
    mov eax, [esp + 0x88]
    imul ebx
    shrd eax, edx, byte 0x10
    xor edx, edx
    mov [esp + 0x80], eax
    mov [esp + 0x74], edx
    jmp near .branch_32b51

.branch_3282a:

.branch_32871 equ 0x32871
.branch_328df equ 0x328df
.branch_32921 equ 0x32921

section .keep_32844 align=1 vstart=0x32844 follows=.text
    mov ebp, walls

section .keep_3286a align=1 vstart=0x3286a follows=.keep_32844
    add ebp, edx
    jmp near .branch_32b3f

section .keep_3287e align=1 vstart=0x3287e follows=.keep_3286a
    jl near .branch_32b33

section .keep_328a3 align=1 vstart=0x328a3 follows=.keep_3287e
    jz near .branch_32b33

section .keep_328b4 align=1 vstart=0x328b4 follows=.keep_328a3
    jng short .branch_328df

section .keep_328d9 align=1 vstart=0x328d9 follows=.keep_328b4
    jg near .branch_32b33

section .keep_328f7 align=1 vstart=0x328f7 follows=.keep_328d9
    jnz short .branch_32921

section .keep_32903 align=1 vstart=0x32903 follows=.keep_328f7
    jnz short .branch_32921

section .keep_3291b align=1 vstart=0x3291b follows=.keep_32903
    jz near .branch_32b33

.branch_329a7 equ 0x329a7

section .keep_3293e align=1 vstart=0x3293e follows=.keep_3291b
    jnz near .branch_329f1

section .keep_3295e align=1 vstart=0x3295e follows=.keep_3293e
    jz short .branch_329a7

section .keep_3297a align=1 vstart=0x3297a follows=.keep_3295e
    jz short .branch_329a7

section .keep_32993 align=1 vstart=0x32993 follows=.keep_3297a
    jnz short .branch_329a7

section .keep_329a1 align=1 vstart=0x329a1 follows=.keep_32993
    jz near .branch_32b33

section .keep_329d1 align=1 vstart=0x329d1 follows=.keep_329a1
    jnz near .branch_32b33

section .keep_329e3 align=1 vstart=0x329e3 follows=.keep_329d1
    jnz near .branch_32b33

.branch_329f1 equ 0x329f1

section .keep_32a1e align=1 vstart=0x32a1e follows=.keep_329e3
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32a56 align=1 vstart=0x32a56 follows=.keep_32a1e
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32aaf align=1 vstart=0x32aaf follows=.keep_32a56
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32ae7 align=1 vstart=0x32ae7 follows=.keep_32aaf
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

.branch_32b33 equ 0x32b33
.branch_32b3f equ 0x32b3f
.branch_32b51 equ 0x32b51
.branch_32b85 equ 0x32b85
.branch_32b92 equ 0x32b92
.branch_32bec equ 0x32bec
.branch_32c01 equ 0x32c01

section .keep_32b38 align=1 vstart=0x32b38 follows=.keep_32ae7
    add ebp, 0x20

section .keep_32b47 align=1 vstart=0x32b47 follows=.keep_32b38
    jl near .branch_32871

section .keep_32b5e align=1 vstart=0x32b5e follows=.keep_32b47
    jg near .branch_3282a

section .keep_32b80 align=1 vstart=0x32b80 follows=.keep_32b5e
    jmp near .branch_33772

section .keep_32b8d align=1 vstart=0x32b8d follows=.keep_32b80
    jmp near .branch_3375e

section .keep_32bb2 align=1 vstart=0x32bb2 follows=.keep_32b8d
    jng near .branch_33752
    imul ebp, ebp, 0x2c
    add ebp, sprite

section .keep_32bc8 align=1 vstart=0x32bc8 follows=.keep_32bb2
    jnz near .branch_33752
    mov ax, [ebp + 0xc]
    xor ah, ah
    and al, 0x1
    mov bl, 0x38
    cwde
    mov [esp + 0xac], bl
    test eax, eax
    jz short .branch_32bec

section .keep_32bf7 align=1 vstart=0x32bf7 follows=.keep_32bc8
    jnz short .branch_32c01

section .keep_32c2a align=1 vstart=0x32c2a follows=.keep_32bf7
    jl near .branch_32d05

.branch_32c54 equ 0x32c54
.branch_32c5f equ 0x32c5f
.branch_32c6d equ 0x32c6d
.branch_32c7c equ 0x32c7c
.branch_32c8d equ 0x32c8d
.branch_32c9e equ 0x32c9e
.branch_32cac equ 0x32cac
.branch_32cb5 equ 0x32cb5

section .keep_32c3e align=1 vstart=0x32c3e follows=.keep_32c2a
    jc short .branch_32c54
    jna short .branch_32c7c

section .keep_32c45 align=1 vstart=0x32c45 follows=.keep_32c3e
    jc near .branch_32cb5
    jna short .branch_32c8d

section .keep_32c50 align=1 vstart=0x32c50 follows=.keep_32c45
    jz short .branch_32c9e
    jmp short .branch_32cb5

section .keep_32c56 align=1 vstart=0x32c56 follows=.keep_32c50
    jna short .branch_32c5f

section .keep_32c5b align=1 vstart=0x32c5b follows=.keep_32c56
    jz short .branch_32c6d
    jmp short .branch_32cb5

section .keep_32c6b align=1 vstart=0x32c6b follows=.keep_32c5b
    jmp short .branch_32cb5

section .keep_32c7a align=1 vstart=0x32c7a follows=.keep_32c6b
    jmp short .branch_32cac

section .keep_32c8b align=1 vstart=0x32c8b follows=.keep_32c7a
    jmp short .branch_32cac

section .keep_32c9c align=1 vstart=0x32c9c follows=.keep_32c8b
    jmp short .branch_32cac

section .keep_32cd2 align=1 vstart=0x32cd2 follows=.keep_32c9c
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_32cf2 align=1 vstart=0x32cf2 follows=.keep_32cd2
    imul ebx
    shrd eax, edx, byte 0x10

.branch_32d28 equ 0x32d28
.branch_32e77 equ 0x32e77

section .keep_32d05 align=1 vstart=0x32d05 follows=.keep_32cf2
.branch_32d05:
    mov ax, [ebp + 0xc]
    xor ah, ah
    and al, 0x30
    cmp ax, strict word 0x10
    jc short .branch_32d28
    jna near .branch_3307e
    cmp ax, strict word 0x20
    jz near .branch_332c0
    jmp near .branch_33752

section .keep_32d2b align=1 vstart=0x32d2b follows=.keep_32d05
    jnz near .branch_33752

section .keep_32d60 align=1 vstart=0x32d60 follows=.keep_32d2b
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32d8d align=1 vstart=0x32d8d follows=.keep_32d60
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32db5 align=1 vstart=0x32db5 follows=.keep_32d8d
    jnz near .branch_32f92

section .keep_32dd1 align=1 vstart=0x32dd1 follows=.keep_32db5
    mov ax, [ebp + 0x1c]
    and ah, 0x7
    cwde

section .keep_32e02 align=1 vstart=0x32e02 follows=.keep_32dd1
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32e28 align=1 vstart=0x32e28 follows=.keep_32e02
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_32e53 align=1 vstart=0x32e53 follows=.keep_32e28
    jnz short .branch_32e77


section .keep_32e84 align=1 vstart=0x32e84 follows=.keep_32e53
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_32e90 align=1 vstart=0x32e90 follows=.keep_32e84
    mov ebp, eax

section .keep_32e99 align=1 vstart=0x32e99 follows=.keep_32e90
    imul ebx
    shrd eax, edx, byte 0x10

.branch_32f92 equ 0x32f92

section .keep_32f8d align=1 vstart=0x32f8d follows=.keep_32e99
    jmp near .branch_3374d

section .keep_32fb3 align=1 vstart=0x32fb3 follows=.keep_32f8d
    jng near .branch_33752

section .keep_32fbe align=1 vstart=0x32fbe follows=.keep_32fb3
    jng near .branch_33752
    movsx edx, word [esp]

section .keep_32fe2 align=1 vstart=0x32fe2 follows=.keep_32fbe
    jnz short .branch_32ff8

.branch_32ff8 equ 0x32ff8

section .keep_33040 align=1 vstart=0x33040 follows=.keep_32fe2
    imul ebx
    shrd eax, edx, byte 0x10

.branch_3307e equ 0x3307e
.branch_330c2 equ 0x330c2

section .keep_33079 align=1 vstart=0x33079 follows=.keep_33040
    jmp near .branch_33752

section .keep_330be align=1 vstart=0x330be follows=.keep_33079
    jng short .branch_330c2

section .keep_33120 align=1 vstart=0x33120 follows=.keep_330be
    mov ebp, [esp + 0x9c]


section .keep_33148 align=1 vstart=0x33148 follows=.keep_33120
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_33155 align=1 vstart=0x33155 follows=.keep_33148
    sub ebp, eax

section .keep_33160 align=1 vstart=0x33160 follows=.keep_33155
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_33179 align=1 vstart=0x33179 follows=.keep_33160
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_3318f align=1 vstart=0x3318f follows=.keep_33179
    mov ebp, [esp + 0x8]

section .keep_3319e align=1 vstart=0x3319e follows=.keep_3318f
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_331db align=1 vstart=0x331db follows=.keep_3319e
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_3320c align=1 vstart=0x3320c follows=.keep_331db
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_33249 align=1 vstart=0x33249 follows=.keep_3320c
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10
    mov ebp, eax

section .keep_33278 align=1 vstart=0x33278 follows=.keep_33249
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

.branch_332c0 equ 0x332c0
.branch_33322 equ 0x33322
.branch_33334 equ 0x33334

section .keep_332bb align=1 vstart=0x332bb follows=.keep_33278
    jmp near .branch_3374d

section .keep_332d5 align=1 vstart=0x332d5 follows=.keep_332bb
    jnz near .branch_33752

section .keep_3331e align=1 vstart=0x3331e follows=.keep_332d5
    jng short .branch_33322

section .keep_33330 align=1 vstart=0x33330 follows=.keep_3331e
    jng short .branch_33334

section .keep_33387 align=1 vstart=0x33387 follows=.keep_33330
    mov ebp, [esp + 0x14]
    add eax, edx
    imul ebp, eax

section .keep_333bc align=1 vstart=0x333bc follows=.keep_33387
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10


section .keep_333e6 align=1 vstart=0x333e6 follows=.keep_333bc
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_33418 align=1 vstart=0x33418 follows=.keep_333e6
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_33432 align=1 vstart=0x33432 follows=.keep_33418
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_3343f align=1 vstart=0x3343f follows=.keep_33432
    mov ebp, [esp + 0x10]

section .keep_33460 align=1 vstart=0x33460 follows=.keep_3343f
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_33499 align=1 vstart=0x33499 follows=.keep_33460
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_334b3 align=1 vstart=0x334b3 follows=.keep_33499
    mov ebp, [esp + 0xc]

section .keep_33500 align=1 vstart=0x33500 follows=.keep_334b3
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_33531 align=1 vstart=0x33531 follows=.keep_33500
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10


section .keep_3356e align=1 vstart=0x3356e follows=.keep_33531
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_335a3 align=1 vstart=0x335a3 follows=.keep_3356e
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_335c1 align=1 vstart=0x335c1 follows=.keep_335a3
    mov ebp, eax

section .keep_335e6 align=1 vstart=0x335e6 follows=.keep_335c1
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_33614 align=1 vstart=0x33614 follows=.keep_335e6
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_33652 align=1 vstart=0x33652 follows=.keep_33614
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_3367c align=1 vstart=0x3367c follows=.keep_33652
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

.branch_3374d equ 0x3374d

section .keep_336ee align=1 vstart=0x336ee follows=.keep_3367c
    mov ebp, [esp + 0x74]

section .keep_33708 align=1 vstart=0x33708 follows=.keep_336ee
    mov ebp, [presentation_width]

section .keep_33712 align=1 vstart=0x33712 follows=.keep_33708
    shl ebp, byte 0xb

.branch_33752 equ 0x33752
.branch_3375e equ 0x3375e
.branch_33772 equ 0x33772
.branch_337cd equ 0x337cd
.branch_33842 equ 0x33842
.branch_338c1 equ 0x338c1
.branch_3397e equ 0x3397e
.branch_3398a equ 0x3398a

section .keep_33762 align=1 vstart=0x33762 follows=.keep_33712
    mov ebp, [esp + 0x28]
    test ebp, ebp
    jnl near .branch_32b92
    inc dword [esp + 0x74]

section .keep_3377f align=1 vstart=0x3377f follows=.keep_33762
    jg near .branch_32b85

section .keep_3378b align=1 vstart=0x3378b follows=.keep_3377f
    jmp near .branch_3399c
.branch_33790:
    mov eax, ebp
    shl eax, byte 0x2
    add eax, ebp
    movsx edx, word [nosplit eax*8 + sectors]
    movsx eax, word [nosplit eax*8 + sector_wall_count]
    mov ebp, walls
    lea ebx, [edx + eax]
    mov eax, 0xffffffff
    mov [esp + 0x58], ebx
    mov [esp + 0x28], edx
    shl edx, byte 0x5
    mov [esp + 0xa4], eax
    add ebp, edx
    jmp near .branch_3398a

section .keep_337d2 align=1 vstart=0x337d2 follows=.keep_3378b
    jnl near .branch_3397e

section .keep_337f3 align=1 vstart=0x337f3 follows=.keep_337d2
    jz near .branch_3397e

section .keep_33807 align=1 vstart=0x33807 follows=.keep_337f3
    jz near .branch_3397e

section .keep_33815 align=1 vstart=0x33815 follows=.keep_33807
    jz near .branch_3397e

section .keep_33826 align=1 vstart=0x33826 follows=.keep_33815
    jnz short .branch_33842

section .keep_3383d align=1 vstart=0x3383d follows=.keep_33826
    jmp near .branch_338c1

section .keep_3386f align=1 vstart=0x3386f follows=.keep_3383d
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_338a7 align=1 vstart=0x338a7 follows=.keep_3386f
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_338c8 align=1 vstart=0x338c8 follows=.keep_338a7
    movsx eax, word [ebp + 0x8]
    mov [esp + 0xa4], eax
    shl eax, byte 0x5
    mov edx, [esp + 0xc]
    add eax, walls
    mov ebx, [esp + 0x8]
    mov edi, [esp + 0x88]
    mov ecx, [eax]
    mov eax, [eax + 0x4]
    sub ecx, edx
    sub eax, ebx
    mov ebx, [esp + 0x8c]
    mov esi, eax
    mov [esp + 0xa8], eax
    neg esi
    mov eax, ecx
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10

section .keep_3393f align=1 vstart=0x3393f follows=.keep_338c8
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10
    mov edx, [presentation_height]
    push strict byte 0x18
    shl edx, byte 0xb
    mov ebx, [esp + 0x98]
    add eax, edx
    mov edx, [esp + 0xa4]
    mov [esp + 0x94], eax
    mov ecx, eax
    mov eax, [esp + 0xa0]

section .keep_33983 align=1 vstart=0x33983 follows=.keep_3393f
    add ebp, 0x20

section .keep_33992 align=1 vstart=0x33992 follows=.keep_33983
    jl near .branch_337cd

section .keep_3399c align=1 vstart=0x3399c follows=.keep_33992
.branch_3399c:
    mov ebp, [esp + 0x74]

section .keep_339a7 align=1 vstart=0x339a7 follows=.keep_3399c
    cmp eax, ebp
    jg near .branch_33790
    add esp, strict dword 0xb0
    pop ebp
    pop edi
    pop esi
    ret
