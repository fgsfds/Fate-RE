; Render clipped, textured columns for an opaque wall span.
BITS 32

picsiz equ 0x1e5fe0
pow2long equ 0x14031
tilesizx equ 0x1f2020
tilesizy equ 0x1f4020
walock equ 0x1f8ca0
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
globalxpanning equ 0x286abc
globalyscale equ 0x286ab4
globalzd equ 0x286a8c
globvis equ 0x286ab8
viewoffset equ 0x286ae8
gotpic equ 0x1ecda0
projection_scale equ 0x286b00
tile_y_shift equ 0x2891d6
engine_286af4 equ 0x286af4
engine_289146 equ 0x289146
engine_19e6e0 equ 0x19e6e0
engine_1a7ce0 equ 0x1a7ce0
engine_199010 equ 0x199010
engine_199040 equ 0x199040
engine_199020 equ 0x199020
engine_199030 equ 0x199030
engine_19901c equ 0x19901c
engine_199014 equ 0x199014
engine_199018 equ 0x199018
engine_199044 equ 0x199044
engine_199034 equ 0x199034
engine_199024 equ 0x199024
engine_199048 equ 0x199048
engine_199038 equ 0x199038
engine_199028 equ 0x199028
engine_19904c equ 0x19904c
engine_19903c equ 0x19903c
engine_19902c equ 0x19902c
engine_286bb4 equ 0x286bb4
loadtile equ 0x4bb0d
setupvlineasm equ 0x742d0
getpalookup equ 0x5fed7
vlineasm1 equ 0x74340
prevlineasm1 equ 0x74320
vlineasm4 equ 0x74510
faketimerhandler equ 0x31ec4

; The remaining instructions retain their original virtual addresses.
wall_branch_0a6 equ 0x4862c
wall_branch_0c7 equ 0x4864d
wall_branch_0dd equ 0x48663
wall_branch_132 equ 0x486b8
wall_branch_140 equ 0x486c6
wall_branch_152 equ 0x486d8
wall_branch_18c equ 0x48712
wall_branch_1d5 equ 0x4875b
wall_branch_1f1 equ 0x48777
wall_branch_1f9 equ 0x4877f
wall_branch_21f equ 0x487a5
wall_branch_23b equ 0x487c1
wall_branch_246 equ 0x487cc
wall_branch_25a equ 0x487e0
wall_branch_275 equ 0x487fb
wall_branch_277 equ 0x487fd
wall_branch_29a equ 0x48820
wall_branch_29c equ 0x48822
wall_branch_311 equ 0x48897
wall_branch_31b equ 0x488a1
wall_branch_335 equ 0x488bb
wall_branch_33f equ 0x488c5
wall_branch_3c1 equ 0x48947
wall_branch_3d8 equ 0x4895e
wall_branch_3f6 equ 0x4897c
wall_branch_409 equ 0x4898f
wall_branch_426 equ 0x489ac
wall_branch_428 equ 0x489ae
wall_branch_44b equ 0x489d1
wall_branch_44d equ 0x489d3
wall_branch_471 equ 0x489f7
wall_branch_4a7 equ 0x48a2d
wall_branch_4a9 equ 0x48a2f
wall_branch_4b7 equ 0x48a3d
wall_branch_4bd equ 0x48a43
wall_branch_517 equ 0x48a9d
wall_branch_51e equ 0x48aa4
wall_branch_5d0 equ 0x48b56
wall_branch_646 equ 0x48bcc
wall_branch_654 equ 0x48bda
wall_branch_661 equ 0x48be7
wall_branch_674 equ 0x48bfa
wall_branch_682 equ 0x48c08
wall_branch_694 equ 0x48c1a
wall_branch_696 equ 0x48c1c
wall_branch_6a4 equ 0x48c2a
wall_branch_6b8 equ 0x48c3e
wall_branch_6c6 equ 0x48c4c
wall_branch_6da equ 0x48c60
wall_branch_719 equ 0x48c9f
wall_branch_75e equ 0x48ce4
wall_branch_7a1 equ 0x48d27
wall_branch_7ec equ 0x48d72
wall_branch_829 equ 0x48daf
wall_branch_867 equ 0x48ded
wall_branch_8a7 equ 0x48e2d
wall_branch_8e7 equ 0x48e6d
wall_branch_906 equ 0x48e8c
wall_branch_94a equ 0x48ed0
wall_branch_97c equ 0x48f02
wall_branch_9ae equ 0x48f34
wall_branch_9db equ 0x48f61
wall_branch_9e0 equ 0x48f66
wall_branch_9fc equ 0x48f82
wall_branch_a17 equ 0x48f9d
wall_branch_a32 equ 0x48fb8
wall_branch_a34 equ 0x48fba
wall_branch_a57 equ 0x48fdd
wall_branch_a59 equ 0x48fdf
wall_branch_ad6 equ 0x4905c
wall_branch_ae0 equ 0x49066
wall_branch_afa equ 0x49080
wall_branch_b04 equ 0x4908a
wall_branch_b8c equ 0x49112
wall_branch_ba3 equ 0x49129
wall_branch_bd2 equ 0x49158
wall_branch_be7 equ 0x4916d
wall_branch_bfc equ 0x49182
wall_branch_c01 equ 0x49187

section .wall_48588 align=1 vstart=0x48588 follows=.text
    push ebp

section .wall_485f1 align=1 vstart=0x485f1 follows=.wall_48588
    jle near wall_branch_c01

section .wall_485fc align=1 vstart=0x485fc follows=.wall_485f1
    jle near wall_branch_c01

section .wall_48617 align=1 vstart=0x48617 follows=.wall_485fc
    jle short wall_branch_0a6

section .wall_48626 align=1 vstart=0x48626 follows=.wall_48617
    jg near wall_branch_c01

section .wall_48639 align=1 vstart=0x48639 follows=.wall_48626
    jge short wall_branch_0c7

section .wall_48647 align=1 vstart=0x48647 follows=.wall_48639
    jl near wall_branch_c01

section .wall_4865c align=1 vstart=0x4865c follows=.wall_48647
    jne short wall_branch_0dd

section .wall_4866a align=1 vstart=0x4866a follows=.wall_4865c
    je short wall_branch_140
    mov eax, dword [viewoffset]
    add eax, esi
    and eax, 3
    mov edx, 4
    mov al, byte [eax + pow2char]
    mov ebx, 0xc
    mov byte [esp + 0x60], al
    mov byte [esp + 0x5c], al
    mov eax, dword [esp + 0x28]
    mov dword [esp + 0x44], edx
    sub eax, esi
    mov dword [esp + 0x24], ebx

section .wall_4869e align=1 vstart=0x4869e follows=.wall_4866a
    jge short wall_branch_132

section .wall_486bf align=1 vstart=0x486bf follows=.wall_4869e
    mov al, byte [esp + 0x60]
    out dx, al
    jmp short wall_branch_152

section .wall_48709 align=1 vstart=0x48709 follows=.wall_486bf
    je short wall_branch_18c

section .wall_48740 align=1 vstart=0x48740 follows=.wall_48709
    je short wall_branch_1d5

section .wall_4875b align=1 vstart=0x4875b follows=.wall_48740
    mov eax, dword [globalpal]
    mov eax, dword [eax*4 + palookup]
    mov dword [esp + 0x2c], eax
    movsx eax, word [engine_289146]
    call setupvlineasm
    mov eax, dword [esp + 0x20]
    mov dword [esp + 0x50], eax

section .wall_48783 align=1 vstart=0x48783 follows=.wall_4875b
    mov dx, word [nosplit eax*2 + engine_19e6e0]
    cmp dx, word [nosplit eax*2 + engine_1a7ce0]
    jle short wall_branch_21f
    cmp eax, dword [esp + 0x28]
    jg short wall_branch_21f

section .wall_487a3 align=1 vstart=0x487a3 follows=.wall_48783
    jmp short wall_branch_1f9

section .wall_487ac align=1 vstart=0x487ac follows=.wall_487a3
    je short wall_branch_246

section .wall_487c7 align=1 vstart=0x487c7 follows=.wall_487ac
    jmp near wall_branch_3d8

section .wall_487d0 align=1 vstart=0x487d0 follows=.wall_487c7
    mov ebx, dword [frameplace]
    mov edx, dword [viewoffset]
    add eax, ebx
    jmp short wall_branch_23b
    mov ebx, dword [esp + 0x3c]

section .wall_487e6 align=1 vstart=0x487e6 follows=.wall_487d0
    add ebx, eax
    mov si, word [eax + engine_19e6e0]
    mov dx, word [ebx]
    cmp dx, si
    jle short wall_branch_275

section .wall_487f9 align=1 vstart=0x487f9 follows=.wall_487e6
    jmp short wall_branch_277

section .wall_487fd align=1 vstart=0x487fd follows=.wall_487f9
    cwde
    mov dword [esp], eax

section .wall_48805 align=1 vstart=0x48805 follows=.wall_487fd
    mov ebx, dword [esp + 0x40]

section .wall_4880b align=1 vstart=0x4880b follows=.wall_48805
    add ebx, eax
    mov di, word [eax + engine_1a7ce0]
    mov dx, word [ebx]
    cmp dx, di
    jge short wall_branch_29a

section .wall_4881e align=1 vstart=0x4881e follows=.wall_4880b
    jmp short wall_branch_29c

section .wall_48822 align=1 vstart=0x48822 follows=.wall_4881e
    cwde

section .wall_48826 align=1 vstart=0x48826 follows=.wall_48822
    mov dword [esp + 0x10], eax
    cmp eax, ebp
    jle near wall_branch_3c1
    mov esi, dword [esp + 0x50]
    mov eax, dword [esp + 0x74]
    mov ebx, dword [globvis]
    mov eax, dword [eax + esi*4]
    mov ecx, dword [globalshade]
    imul ebx
    shrd eax, edx, 0x10

section .wall_48869 align=1 vstart=0x48869 follows=.wall_48826
    mov edx, dword [globalxpanning]
    mov eax, dword [eax + esi*4]
    add eax, edx
    mov ebx, dword [esp + 0x54]
    mov dword [engine_199040], eax
    cmp eax, ebx
    jl short wall_branch_31b

section .wall_48886 align=1 vstart=0x48886 follows=.wall_48869
    jne short wall_branch_311

section .wall_4888d align=1 vstart=0x4888d follows=.wall_48886
    idiv ebx

section .wall_48895 align=1 vstart=0x48895 follows=.wall_4888d
    jmp short wall_branch_31b
    mov esi, eax
    and esi, ebx
    mov dword [engine_199040], esi

section .wall_488a6 align=1 vstart=0x488a6 follows=.wall_48895
    jne short wall_branch_335
    mov edx, dword [esp + 0x4c]

section .wall_488b1 align=1 vstart=0x488b1 follows=.wall_488a6
    imul eax, edx
    mov dword [engine_199040], eax
    jmp short wall_branch_33f

section .wall_488c9 align=1 vstart=0x488c9 follows=.wall_488b1
    mov ebx, dword [esp + 0x74]
    shl eax, 2
    add eax, ebx
    mov ecx, dword [globalyscale]
    mov eax, dword [eax]
    imul eax, ecx
    mov esi, dword [globalhoriz]
    mov dword [engine_199020], eax

section .wall_488eb align=1 vstart=0x488eb follows=.wall_488c9
    sub eax, esi
    mov edi, dword [engine_199020]
    inc eax
    imul eax, edi
    mov edx, dword [globalzd]
    mov ecx, dword [esp + 0x10]
    mov esi, dword [engine_199040]
    mov edi, dword [esp + 0x48]
    add eax, edx
    movsx edx, word [globalpicnum]
    mov dword [engine_199030], eax

section .wall_4891c align=1 vstart=0x4891c follows=.wall_488eb
    mov ebx, dword [edx*4 + waloff]
    mov edx, dword [engine_199030]
    mov ebp, dword [eax*4 + row_offset]
    add esi, ebx
    sub ecx, eax
    mov ebx, dword [engine_199010]
    mov eax, dword [engine_199020]
    dec ecx
    add edi, ebp
    call vlineasm1

section .wall_48966 align=1 vstart=0x48966 follows=.wall_4891c
    jg near wall_branch_9fc

section .wall_48971 align=1 vstart=0x48971 follows=.wall_48966
    jne near wall_branch_25a
    jmp near wall_branch_9fc

section .wall_4897e align=1 vstart=0x4897e follows=.wall_48971
    lea edi, [esi + ecx]
    mov byte [esp + 0x58], bl
    mov ebx, 3
    jmp near wall_branch_51e

section .wall_48993 align=1 vstart=0x48993 follows=.wall_4897e
    lea eax, [edi + edi]
    add ebp, eax
    mov cx, word [eax + engine_19e6e0]
    mov dx, word [ebp]
    cmp dx, cx
    jle short wall_branch_426

section .wall_489aa align=1 vstart=0x489aa follows=.wall_48993
    jmp short wall_branch_428

section .wall_489ae align=1 vstart=0x489ae follows=.wall_489aa
    movsx ebp, ax
    lea eax, [edi + edi]
    mov dword [esp + ebx*4], ebp

section .wall_489bb align=1 vstart=0x489bb follows=.wall_489ae
    add ebp, eax
    mov si, word [eax + engine_1a7ce0]
    mov dx, word [ebp]
    cmp dx, si
    jge short wall_branch_44b

section .wall_489cf align=1 vstart=0x489cf follows=.wall_489bb
    jmp short wall_branch_44d

section .wall_489d3 align=1 vstart=0x489d3 follows=.wall_489cf
    movsx ebp, ax
    dec ebp
    mov edx, dword [esp + ebx*4]
    mov dword [esp + ebx*4 + 0x10], ebp

section .wall_489e0 align=1 vstart=0x489e0 follows=.wall_489d3
    jge short wall_branch_471
    mov dh, byte [esp + 0x58]
    mov al, byte [ebx + pow2char]
    add dh, al
    mov byte [esp + 0x58], dh
    jmp near wall_branch_517
    mov ebp, edi

section .wall_48a13 align=1 vstart=0x48a13 follows=.wall_489e0
    jl short wall_branch_4a9

section .wall_48a1a align=1 vstart=0x48a1a follows=.wall_48a13
    jne short wall_branch_4a7

section .wall_48a27 align=1 vstart=0x48a27 follows=.wall_48a1a
    idiv esi

section .wall_48a2b align=1 vstart=0x48a2b follows=.wall_48a27
    jmp short wall_branch_4a9

section .wall_48a34 align=1 vstart=0x48a34 follows=.wall_48a2b
    jne short wall_branch_4b7

section .wall_48a3b align=1 vstart=0x48a3b follows=.wall_48a34
    jmp short wall_branch_4bd

section .wall_48a53 align=1 vstart=0x48a53 follows=.wall_48a3b
    mov dword [ebx*4 + engine_199040], ebp
    mov ebp, edi

section .wall_48a71 align=1 vstart=0x48a71 follows=.wall_48a53
    mov ecx, dword [globalhoriz]
    mov dword [ebx*4 + engine_199020], ebp
    mov ebp, dword [esp + ebx*4]
    sub ebp, ecx
    mov esi, dword [ebx*4 + engine_199020]
    inc ebp
    imul ebp, esi

section .wall_48a96 align=1 vstart=0x48a96 follows=.wall_48a71
    mov dword [ebx*4 + engine_199030], ebp

section .wall_48aa1 align=1 vstart=0x48aa1 follows=.wall_48a96
    dec ebx
    sub edi, ecx
    test ebx, ebx
    jge near wall_branch_409

section .wall_48aae align=1 vstart=0x48aae follows=.wall_48aa1
    mov al, byte [esp + 0x58]
    cmp eax, 0xf
    je near wall_branch_9e0

section .wall_48abf align=1 vstart=0x48abf follows=.wall_48aae
    mov edx, dword [esp + 0x74]
    shl eax, 2
    add eax, edx

section .wall_48ad6 align=1 vstart=0x48ad6 follows=.wall_48abf
    imul ebx
    shrd eax, edx, 0x10

section .wall_48aea align=1 vstart=0x48aea follows=.wall_48ad6
    mov esi, dword [esp + 0x24]

section .wall_48af4 align=1 vstart=0x48af4 follows=.wall_48aea
    add eax, esi
    mov edi, dword [esp + 0x74]
    shl eax, 2
    add eax, edi
    mov dword [engine_199010], edx

section .wall_48b13 align=1 vstart=0x48b13 follows=.wall_48af4
    imul ebx
    shrd eax, edx, 0x10

section .wall_48b36 align=1 vstart=0x48b36 follows=.wall_48b13
    jne short wall_branch_5d0
    mov al, byte [esp + 0x58]
    and al, 9

section .wall_48b43 align=1 vstart=0x48b43 follows=.wall_48b36
    jne short wall_branch_5d0

section .wall_48b54 align=1 vstart=0x48b54 follows=.wall_48b43
    jmp short wall_branch_646

section .wall_48b5a align=1 vstart=0x48b5a follows=.wall_48b54
    add eax, dword [esp + 0x44]

section .wall_48b62 align=1 vstart=0x48b62 follows=.wall_48b5a
    shl eax, 2
    add eax, esi

section .wall_48b75 align=1 vstart=0x48b75 follows=.wall_48b62
    imul ebx
    shrd eax, edx, 0x10

section .wall_48b8b align=1 vstart=0x48b8b follows=.wall_48b75
    mov eax, dword [esp + 0x44]
    mov edi, dword [esp + 0x50]

section .wall_48b95 align=1 vstart=0x48b95 follows=.wall_48b8b
    add eax, edi
    shl eax, 2
    add eax, esi
    mov dword [engine_199014], edx

section .wall_48bb0 align=1 vstart=0x48bb0 follows=.wall_48b95
    imul ebx
    shrd eax, edx, 0x10

section .wall_48bcc align=1 vstart=0x48bcc follows=.wall_48bb0
    mov eax, dword [esp + 8]

section .wall_48bd6 align=1 vstart=0x48bd6 follows=.wall_48bcc
    jle short wall_branch_654

section .wall_48bdd align=1 vstart=0x48bdd follows=.wall_48bd6
    mov ebx, dword [esp + 4]
    cmp eax, ebx
    jg short wall_branch_661

section .wall_48be9 align=1 vstart=0x48be9 follows=.wall_48bdd
    jle short wall_branch_674

section .wall_48bee align=1 vstart=0x48bee follows=.wall_48be9
    mov esi, dword [esp + 4]

section .wall_48bf4 align=1 vstart=0x48bf4 follows=.wall_48bee
    jg short wall_branch_682

section .wall_48bf8 align=1 vstart=0x48bf8 follows=.wall_48bf4
    jmp short wall_branch_682
    mov eax, dword [esp + 8]
    mov ecx, dword [esp + 0xc]
    cmp eax, ecx
    jg short wall_branch_682

section .wall_48c08 align=1 vstart=0x48c08 follows=.wall_48bf8
    mov edi, dword [esp + 0x1c]

section .wall_48c12 align=1 vstart=0x48c12 follows=.wall_48c08
    cmp eax, edi
    jge short wall_branch_694

section .wall_48c18 align=1 vstart=0x48c18 follows=.wall_48c12
    jmp short wall_branch_696
    mov edx, edi

section .wall_48c26 align=1 vstart=0x48c26 follows=.wall_48c18
    jl short wall_branch_6a4

section .wall_48c2c align=1 vstart=0x48c2c follows=.wall_48c26
    jge short wall_branch_6b8

section .wall_48c38 align=1 vstart=0x48c38 follows=.wall_48c2c
    jl short wall_branch_6c6

section .wall_48c3c align=1 vstart=0x48c3c follows=.wall_48c38
    jmp short wall_branch_6c6

section .wall_48c48 align=1 vstart=0x48c48 follows=.wall_48c3c
    jl short wall_branch_6c6

section .wall_48c4c align=1 vstart=0x48c4c follows=.wall_48c48
    mov dl, byte [esp + 0x58]
    mov dword [esp + 0x30], eax
    test dl, dl
    jne short wall_branch_6da

section .wall_48c5a align=1 vstart=0x48c5a follows=.wall_48c4c
    jl near wall_branch_7ec
    mov al, byte [esp + 0x58]
    and al, 1

section .wall_48c6b align=1 vstart=0x48c6b follows=.wall_48c5a
    jne short wall_branch_719

section .wall_48c70 align=1 vstart=0x48c70 follows=.wall_48c6b
    mov ecx, dword [esp + 0x48]
    mov esi, dword [engine_199040]
    mov edi, dword [eax*4 + row_offset]
    mov edx, dword [engine_199030]
    add edi, ecx
    mov ecx, dword [esp + 0x10]
    mov ebx, dword [engine_199010]
    sub ecx, eax
    mov eax, dword [engine_199020]
    call prevlineasm1
    mov al, byte [esp + 0x58]
    and al, 2

section .wall_48caa align=1 vstart=0x48caa follows=.wall_48c70
    jne short wall_branch_75e

section .wall_48cdf align=1 vstart=0x48cdf follows=.wall_48caa
    call prevlineasm1
    mov al, byte [esp + 0x58]
    and al, 4

section .wall_48cef align=1 vstart=0x48cef follows=.wall_48cdf
    jne short wall_branch_7a1

section .wall_48d22 align=1 vstart=0x48d22 follows=.wall_48cef
    call prevlineasm1
    mov al, byte [esp + 0x58]
    and al, 8

section .wall_48d32 align=1 vstart=0x48d32 follows=.wall_48d22
    jne near wall_branch_9e0

section .wall_48d6d align=1 vstart=0x48d6d follows=.wall_48d32
    jmp near wall_branch_9db

section .wall_48d77 align=1 vstart=0x48d77 follows=.wall_48d6d
    jle short wall_branch_829
    mov eax, dword [esp + 0x48]
    mov ebx, dword [esp]
    mov esi, dword [engine_199040]
    mov edx, dword [engine_199030]
    mov edi, dword [edi*4 + row_offset]
    mov ecx, ebp
    add edi, eax
    sub ecx, ebx
    mov ebx, dword [engine_199010]
    mov eax, dword [engine_199020]
    dec ecx
    call prevlineasm1
    mov dword [engine_199030], eax

section .wall_48db5 align=1 vstart=0x48db5 follows=.wall_48d77
    jle short wall_branch_867
    mov esi, dword [esp + 0x48]
    mov edx, dword [engine_199034]
    mov ebx, dword [engine_199014]

section .wall_48dc9 align=1 vstart=0x48dc9 follows=.wall_48db5
    mov edi, dword [ecx*4 + row_offset]
    mov ecx, ebp
    add edi, esi
    mov esi, dword [engine_199044]
    inc edi
    sub ecx, eax
    mov eax, dword [engine_199024]
    dec ecx
    call prevlineasm1
    mov dword [engine_199034], eax

section .wall_48df3 align=1 vstart=0x48df3 follows=.wall_48dc9
    jle short wall_branch_8a7
    mov ebx, dword [esp + 0x48]
    mov esi, dword [engine_199048]

section .wall_48e01 align=1 vstart=0x48e01 follows=.wall_48df3
    mov ecx, ebp
    mov edi, dword [edx*4 + row_offset]
    mov edx, dword [engine_199038]
    add edi, ebx
    sub ecx, eax
    mov ebx, dword [engine_199018]
    mov eax, dword [engine_199028]
    add edi, 2
    dec ecx
    call prevlineasm1
    mov dword [engine_199038], eax

section .wall_48e33 align=1 vstart=0x48e33 follows=.wall_48e01
    jle short wall_branch_8e7
    mov ebx, dword [esp + 0x48]
    mov esi, dword [engine_19904c]

section .wall_48e41 align=1 vstart=0x48e41 follows=.wall_48e33
    mov ecx, ebp
    mov edi, dword [edx*4 + row_offset]
    mov edx, dword [engine_19903c]
    add edi, ebx
    sub ecx, eax
    mov ebx, dword [engine_19901c]
    mov eax, dword [engine_19902c]
    add edi, 3
    dec ecx
    call prevlineasm1
    mov dword [engine_19903c], eax

section .wall_48e73 align=1 vstart=0x48e73 follows=.wall_48e41
    jg short wall_branch_906
    mov ebx, dword [esp + 0x48]
    mov ecx, edx
    mov edi, dword [ebp*4 + row_offset]
    sub ecx, ebp
    add edi, ebx
    inc ecx
    call vlineasm4

section .wall_48ea7 align=1 vstart=0x48ea7 follows=.wall_48e73
    jle short wall_branch_94a

section .wall_48ecb align=1 vstart=0x48ecb follows=.wall_48ea7
    call prevlineasm1

section .wall_48ed8 align=1 vstart=0x48ed8 follows=.wall_48ecb
    jle short wall_branch_97c
    mov ebx, dword [esp + 0x30]
    mov esi, dword [engine_199044]
    mov edx, dword [engine_199034]
    lea edi, [ebp + 1]
    mov ecx, eax
    mov eax, dword [engine_199024]
    sub ecx, ebx
    mov ebx, dword [engine_199014]
    dec ecx
    call prevlineasm1

section .wall_48f0a align=1 vstart=0x48f0a follows=.wall_48ed8
    jle short wall_branch_9ae

section .wall_48f2e align=1 vstart=0x48f2e follows=.wall_48f0a
    dec ecx
    call prevlineasm1

section .wall_48f3c align=1 vstart=0x48f3c follows=.wall_48f2e
    jle short wall_branch_9e0

section .wall_48f60 align=1 vstart=0x48f60 follows=.wall_48f3c
    dec ecx
    call prevlineasm1

section .wall_48f92 align=1 vstart=0x48f92 follows=.wall_48f60
    jge near wall_branch_3f6
    jmp near wall_branch_ba3
    mov ebx, dword [esp + 0x3c]

section .wall_48fa3 align=1 vstart=0x48fa3 follows=.wall_48f92
    add ebx, eax
    mov cx, word [eax + engine_19e6e0]
    mov dx, word [ebx]
    cmp dx, cx
    jle short wall_branch_a32

section .wall_48fb6 align=1 vstart=0x48fb6 follows=.wall_48fa3
    jmp short wall_branch_a34

section .wall_48fba align=1 vstart=0x48fba follows=.wall_48fb6
    cwde
    mov dword [esp], eax

section .wall_48fc2 align=1 vstart=0x48fc2 follows=.wall_48fba
    mov ebx, dword [esp + 0x40]

section .wall_48fc8 align=1 vstart=0x48fc8 follows=.wall_48fc2
    add ebx, eax
    mov si, word [eax + engine_1a7ce0]
    mov dx, word [ebx]
    cmp dx, si
    jge short wall_branch_a57

section .wall_48fdb align=1 vstart=0x48fdb follows=.wall_48fc8
    jmp short wall_branch_a59

section .wall_48fdf align=1 vstart=0x48fdf follows=.wall_48fdb
    cwde

section .wall_48fe9 align=1 vstart=0x48fe9 follows=.wall_48fdf
    jle near wall_branch_b8c
    mov ecx, dword [esp + 0x50]
    mov eax, dword [esp + 0x74]
    shl ecx, 2
    mov ebx, dword [globvis]
    mov eax, dword [ecx + eax]
    mov esi, dword [globalshade]
    imul ebx
    shrd eax, edx, 0x10

section .wall_4901d align=1 vstart=0x4901d follows=.wall_48fe9
    mov edi, dword [esp + 0x78]

section .wall_49023 align=1 vstart=0x49023 follows=.wall_4901d
    add ecx, edi
    mov dword [engine_199010], edx
    mov ebp, dword [globalxpanning]
    mov eax, dword [ecx]
    add eax, ebp
    mov edx, dword [esp + 0x54]
    mov dword [engine_199040], eax

section .wall_49040 align=1 vstart=0x49040 follows=.wall_49023
    jl short wall_branch_ae0

section .wall_49047 align=1 vstart=0x49047 follows=.wall_49040
    jne short wall_branch_ad6

section .wall_4904b align=1 vstart=0x4904b follows=.wall_49047
    mov esi, dword [esp + 0x54]
    sar edx, 0x1f
    idiv esi

section .wall_4905a align=1 vstart=0x4905a follows=.wall_4904b
    jmp short wall_branch_ae0
    mov ecx, eax
    and ecx, edx
    mov dword [engine_199040], ecx

section .wall_4906b align=1 vstart=0x4906b follows=.wall_4905a
    jne short wall_branch_afa
    mov edx, dword [esp + 0x4c]

section .wall_49076 align=1 vstart=0x49076 follows=.wall_4906b
    imul eax, edx
    mov dword [engine_199040], eax
    jmp short wall_branch_b04

section .wall_4908e align=1 vstart=0x4908e follows=.wall_49076
    mov ebx, dword [esp + 0x74]
    shl eax, 2
    add eax, ebx
    mov ecx, dword [globalyscale]
    mov eax, dword [eax]
    imul eax, ecx
    mov esi, dword [globalhoriz]
    mov dword [engine_199020], eax

section .wall_490b0 align=1 vstart=0x490b0 follows=.wall_4908e
    sub eax, esi
    mov edx, dword [engine_199020]
    inc eax
    imul edx, eax
    mov ecx, dword [esp + 0x10]
    mov esi, dword [esp]
    mov edi, dword [esp + 0x48]
    sub ecx, esi
    mov eax, dword [globalzd]
    dec ecx
    add eax, edx
    movsx edx, word [globalpicnum]
    mov dword [engine_199030], eax

section .wall_490e0 align=1 vstart=0x490e0 follows=.wall_490b0
    mov ebx, dword [edx*4 + waloff]
    mov edx, dword [engine_199030]
    mov ebp, dword [eax*4 + row_offset]

section .wall_490f9 align=1 vstart=0x490f9 follows=.wall_490e0
    add edi, ebp
    mov ebp, dword [engine_199020]
    add eax, ebx
    mov ebx, dword [engine_199010]
    mov esi, eax

section .wall_4910d align=1 vstart=0x4910d follows=.wall_490f9
    call vlineasm1
    mov eax, dword [esp + 0x44]
    mov edi, dword [esp + 0x50]

section .wall_4911e align=1 vstart=0x4911e follows=.wall_4910d
    add edi, eax
    inc ebp
    mov dword [esp + 0x50], edi
    mov dword [esp + 0x48], ebp

section .wall_49131 align=1 vstart=0x49131 follows=.wall_4911e
    jle near wall_branch_a17

section .wall_4913e align=1 vstart=0x4913e follows=.wall_49131
    je short wall_branch_be7
    mov cl, byte [esp + 0x60]

section .wall_49146 align=1 vstart=0x49146 follows=.wall_4913e
    add cl, cl
    mov al, cl
    mov byte [esp + 0x60], cl

section .wall_49151 align=1 vstart=0x49151 follows=.wall_49146
    jne short wall_branch_bd2
    mov byte [esp + 0x60], 1

section .wall_4915f align=1 vstart=0x4915f follows=.wall_49151
    mov ebx, dword [esp + 0x20]
    mov al, byte [esp + 0x60]
    inc ebx
    out dx, al

section .wall_49172 align=1 vstart=0x49172 follows=.wall_4915f
    jne short wall_branch_bfc
    mov al, byte [esp + 0x60]
    cmp al, byte [esp + 0x5c]
    jne near wall_branch_1f1
    call faketimerhandler
    add esp, 0x64
    pop ebp
    pop edi
    pop esi
    ret 8
