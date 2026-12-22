; Draw a sloped sector plane using the vertical slope rasterizer.
BITS 32

wall equ 0x2310a0
sqrtable equ 0x1dfa60
picsiz equ 0x1e5fe0
waloff equ 0x1ffca0
chainplace equ 0x286b4c
chainstat equ 0x14003
frameplace equ 0x286b74
row_offset equ 0x286bb0
palookup equ 0x203ca0
pow2char equ 0x14029
globalhoriz equ 0x286ae4
globalpal equ 0x286adc
globalpicnum equ 0x289144
globalshade equ 0x286a88
globalzd equ 0x286a8c
globvis equ 0x286ab8
viewoffset equ 0x286ae8
asm1 equ 0x286aa4
asm3 equ 0x286aac
globalorientation equ 0x286a84
globalx1 equ 0x286a80
globalx2 equ 0x286a4c
globaly1 equ 0x286a50
globaly2 equ 0x286a58
reciptable equ 0x1d3160
projection_scale equ 0x286b00
tile_y_shift equ 0x2891d6
globalposy equ 0x286ad4
globalposx equ 0x286ad0
globalposz equ 0x286ad8
engine_2310a4 equ 0x2310a4
engine_286b23 equ 0x286b23
engine_286b04 equ 0x286b04
engine_286af8 equ 0x286af8
engine_286a78 equ 0x286a78
engine_286ac8 equ 0x286ac8
engine_286a7c equ 0x286a7c
engine_286b08 equ 0x286b08
engine_286b14 equ 0x286b14
engine_286a60 equ 0x286a60
engine_286a70 equ 0x286a70
engine_286a9c equ 0x286a9c
engine_286bb4 equ 0x286bb4
engine_286af4 equ 0x286af4
engine_19e6e0 equ 0x19e6e0
engine_19f360 equ 0x19f360
engine_1e0a60 equ 0x1e0a60
engine_1a3e60 equ 0x1a3e60
engine_1a7ce0 equ 0x1a7ce0
engine_286a48 equ 0x286a48
engine_286a54 equ 0x286a54
setupslopevlin equ 0x74f20
getpalookup equ 0x5fed7
slopevlin equ 0x74f70
faketimerhandler equ 0x31ec4

section .grouscan_start align=1 vstart=0x5f468 follows=.text
grouscan_raster_body_:
; Retained branches use the original virtual targets across sections.
.branch_40a equ 0x5f602
.branch_421 equ 0x5f619

section .grouscan_5f4b5 align=1 vstart=0x5f4b5 follows=.grouscan_start
    imul ebx
    shrd eax, edx, 0x1b

section .grouscan_5f4d1 align=1 vstart=0x5f4d1 follows=.grouscan_5f4b5
    imul ebx
    shrd eax, edx, 0x1b

section .grouscan_5f4fb align=1 vstart=0x5f4fb follows=.grouscan_5f4d1
    imul ebx
    shrd eax, edx, 0xa

section .grouscan_5f525 align=1 vstart=0x5f525 follows=.grouscan_5f4fb
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x11

section .grouscan_5f554 align=1 vstart=0x5f554 follows=.grouscan_5f525
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x19

section .grouscan_5f59c align=1 vstart=0x5f59c follows=.grouscan_5f554
    imul ebx
    shrd eax, edx, 0xe

section .grouscan_5f5c0 align=1 vstart=0x5f5c0 follows=.grouscan_5f59c
    imul ebx
    shrd eax, edx, 0xe

section .grouscan_5f5f4 align=1 vstart=0x5f5f4 follows=.grouscan_5f5c0
    jge short .branch_40a

section .grouscan_5f600 align=1 vstart=0x5f600 follows=.grouscan_5f5f4
    jmp short .branch_421
    lea ecx, [nosplit ebx*2]

section .grouscan_5f63a align=1 vstart=0x5f63a follows=.grouscan_5f600
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f65c align=1 vstart=0x5f65c follows=.grouscan_5f63a
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f66d align=1 vstart=0x5f66d follows=.grouscan_5f65c
    imul ebx
    shrd eax, edx, 0xc

section .grouscan_5f6b9 align=1 vstart=0x5f6b9 follows=.grouscan_5f66d
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f6d9 align=1 vstart=0x5f6d9 follows=.grouscan_5f6b9
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f6ea align=1 vstart=0x5f6ea follows=.grouscan_5f6d9
    imul ebx
    shrd eax, edx, 0xc

section .grouscan_5f711 align=1 vstart=0x5f711 follows=.grouscan_5f6ea
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f733 align=1 vstart=0x5f733 follows=.grouscan_5f711
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10

section .grouscan_5f744 align=1 vstart=0x5f744 follows=.grouscan_5f733
    imul ebx
    shrd eax, edx, 0xc

section .grouscan_5f86a align=1 vstart=0x5f86a follows=.grouscan_5f744
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 9

section .grouscan_5f888 align=1 vstart=0x5f888 follows=.grouscan_5f86a
    imul ebx
    shrd eax, edx, 0x14

section .grouscan_5f898 align=1 vstart=0x5f898 follows=.grouscan_5f888
    imul ebx
    shrd eax, edx, 0x1c

section .grouscan_5f8aa align=1 vstart=0x5f8aa follows=.grouscan_5f898
    imul ebx
    shrd eax, edx, 0x14

section .grouscan_5f8ba align=1 vstart=0x5f8ba follows=.grouscan_5f8aa
    imul ebx
    shrd eax, edx, 0x1c

section .grouscan_5fa0c align=1 vstart=0x5fa0c follows=.grouscan_5f8ba
    imul ebx
    shrd eax, edx, 4

section .grouscan_5fa20 align=1 vstart=0x5fa20 follows=.grouscan_5fa0c
    imul ebx
    shrd eax, edx, 0xd

section .grouscan_5fa31 align=1 vstart=0x5fa31 follows=.grouscan_5fa20
    imul ebx
    shrd eax, edx, 0x10

section .grouscan_5fa9b align=1 vstart=0x5fa9b follows=.grouscan_5fa31
    imul ebx
    shrd eax, edx, 0x10

section .grouscan_5fb04 align=1 vstart=0x5fb04 follows=.grouscan_5fa9b
    imul ebx
    shrd eax, edx, 0x10

section .grouscan_5fc20 align=1 vstart=0x5fc20 follows=.grouscan_5fb04
    add eax, eax

section .grouscan_5fc28 align=1 vstart=0x5fc28 follows=.grouscan_5fc20
    sbb ebx, ebx

section .grouscan_5fc4e align=1 vstart=0x5fc4e follows=.grouscan_5fc28
    imul ebx
    shrd eax, edx, 0x18

section .grouscan_5fca1 align=1 vstart=0x5fca1 follows=.grouscan_5fc4e
    add eax, eax

section .grouscan_5fca9 align=1 vstart=0x5fca9 follows=.grouscan_5fca1
    sbb ebx, ebx

section .grouscan_5fccf align=1 vstart=0x5fccf follows=.grouscan_5fca9
    imul ebx
    shrd eax, edx, 0x18

section .grouscan_5fd29 align=1 vstart=0x5fd29 follows=.grouscan_5fccf
    imul ebx
    shrd eax, edx, 0x10

section .grouscan_5fda0 align=1 vstart=0x5fda0 follows=.grouscan_5fd29
    add eax, eax

section .grouscan_5fda8 align=1 vstart=0x5fda8 follows=.grouscan_5fda0
    sbb ebx, ebx

section .grouscan_5fe06 align=1 vstart=0x5fe06 follows=.grouscan_5fda8
    add eax, eax

section .grouscan_5fe0e align=1 vstart=0x5fe0e follows=.grouscan_5fe06
    sbb ebx, ebx
