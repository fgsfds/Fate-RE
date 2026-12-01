; Prompt video mode.
BITS 32

frame_state_9e3 equ 0x9e3
frame_state_9eb equ 0x9eb
frame_state_9fd equ 0x9fd
frame_state_a0d equ 0xa0d
frame_state_12d30 equ 0x12d30
frame_state_12d48 equ 0x12d48
frame_state_12d4e equ 0x12d4e
frame_state_12d54 equ 0x12d54
frame_state_12d60 equ 0x12d60
frame_state_12d64 equ 0x12d64
frame_state_12d68 equ 0x12d68
frame_state_12d70 equ 0x12d70
frame_state_12d74 equ 0x12d74
frame_state_12d78 equ 0x12d78
video_default_mode_offset equ 0x2694a
video_default_width_offset equ 0x2694e
video_default_height_offset equ 0x26950
print_video_text_at equ 0x36b0e
set_background_color equ 0x6f1bf
get_text_color equ 0x6f22c
set_text_color equ 0x6f25d
frame_state_173d54 equ 0x173d54
frame_state_173d56 equ 0x173d56

prompt_video_mode.branch_36da1 equ 0x36da1
prompt_video_mode.branch_36dbc equ 0x36dbc
prompt_video_mode.branch_36e05 equ 0x36e05
prompt_video_mode.branch_36e06 equ 0x36e06
prompt_video_mode.branch_36e37 equ 0x36e37
prompt_video_mode.branch_36e3c equ 0x36e3c
prompt_video_mode.branch_36e7c equ 0x36e7c
prompt_video_mode.branch_36e81 equ 0x36e81
prompt_video_mode.branch_36e8e equ 0x36e8e
prompt_video_mode.branch_36ead equ 0x36ead
prompt_video_mode.branch_36ec2 equ 0x36ec2
prompt_video_mode.branch_36ec7 equ 0x36ec7
prompt_video_mode.branch_36f37 equ 0x36f37
prompt_video_mode.branch_36f3c equ 0x36f3c
prompt_video_mode.branch_36f42 equ 0x36f42
prompt_video_mode.branch_36f43 equ 0x36f43

section .keep_36cf1 align=1 vstart=0x36cf1
    nop

prompt_video_mode_dispatch:
    dd prompt_video_mode.dispatch_case_36d45 - 0x10000
    dd prompt_video_mode.dispatch_case_36d66 - 0x10000
    dd prompt_video_mode.dispatch_case_36d87 - 0x10000
    dd prompt_video_mode.dispatch_case_36d87 - 0x10000
    dd prompt_video_mode.dispatch_case_36d87 - 0x10000
    dd prompt_video_mode.dispatch_case_36d87 - 0x10000

section .owner_36d0a align=1 vstart=0x36d0a follows=.keep_36cf1
prompt_video_mode:

section .keep_36d24 align=1 vstart=0x36d24 follows=.owner_36d0a
    mov [esp + 0x10], eax

section .keep_36d2e align=1 vstart=0x36d2e follows=.keep_36d24
    mov [esp + 0xc], eax

section .keep_36d36 align=1 vstart=0x36d36 follows=.keep_36d2e
    ja short .branch_36da1

section .keep_36d45 align=1 vstart=0x36d45 follows=.keep_36d36
.dispatch_case_36d45:
    mov ebp, frame_state_12d54
    mov ebx, frame_state_12d48
    mov esi, frame_state_12d4e
    mov edi, 0x3
    mov [esp + 0x4], ebx
    mov [frame_state_173d56], di
    jmp short .branch_36da1
.dispatch_case_36d66:
    mov ebp, frame_state_12d68
    mov edx, frame_state_12d60
    mov esi, frame_state_12d64
    mov ebx, 0x2
    mov [esp + 0x4], edx
    mov [frame_state_173d56], bx
    jmp short .branch_36da1
.dispatch_case_36d87:
    mov ebp, esp
    lea eax, [esp + 0x10]
    lea esi, [esp + 0xc]
    mov edx, 0x1
    mov [esp + 0x4], eax
    mov [frame_state_173d56], dx

section .keep_36dbe align=1 vstart=0x36dbe follows=.keep_36d45
    jmp short .branch_36e06
.branch_36dc0:
    movsx eax, dx
    mov bx, [ebp + eax*4 + 0x0]
    mov [esp + 0x8], ebx
    mov bx, [ebp + eax*4 + 0x2]
    movsx eax, word [esp + 0x8]
    mov edi, [esp + 0x4]
    add eax, eax
    add eax, edi
    mov di, [eax]
    movsx eax, bx
    mov bx, [esi + eax*2]
    movsx eax, di
    cmp eax, [frame_state_12d74]
    jnz short .branch_36e05
    movsx eax, bx
    cmp eax, [frame_state_12d78]

section .keep_36e0d align=1 vstart=0x36e0d follows=.keep_36dbe
    jl short .branch_36dc0
    mov bx, [frame_state_173d54]
    sub ebx, 0x5
    test bx, bx
    jnl short .branch_36e20
    xor ebx, ebx
.branch_36e20:
    mov eax, ebx

section .keep_36e4d align=1 vstart=0x36e4d follows=.keep_36e0d
    mov edi, [nosplit eax*4 + frame_state_12d30]
    push edi

section .keep_36e87 align=1 vstart=0x36e87 follows=.keep_36e4d
    mov edx, ebx
    jmp near .branch_36f43

section .keep_36ea8 align=1 vstart=0x36ea8 follows=.keep_36e87
    jmp near .branch_36f42

section .keep_36ed6 align=1 vstart=0x36ed6 follows=.keep_36ea8
.branch_36ed6:
    movsx eax, dx
    mov di, [ebp + eax*4 + 0x0]
    mov ax, [ebp + eax*4 + 0x2]
    cwde
    movsx eax, word [esi + eax*2]
    mov [esp + 0x8], edi
    push eax
    movsx eax, di
    mov edi, [esp + 0x8]
    add eax, eax
    add eax, edi
    movsx eax, word [eax]
    push eax
    mov eax, edx
    add eax, strict dword 0x6
    sub eax, ebx

section .keep_36f4a align=1 vstart=0x36f4a follows=.keep_36ed6
    mov edi, [esp + 0x14]
    sub eax, ebx
    cmp dx, di
    jl near .branch_36e8e
