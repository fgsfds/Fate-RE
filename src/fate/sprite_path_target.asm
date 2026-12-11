; Select a waypoint for sprite movement and cache intermediate targets.
BITS 32

integer_square_root equ 0x4ca38
absolute_int equ 0x6032c
sprite_y equ 0x2040a4
sprite_x equ 0x2040a0
sprite_sector equ 0x2040b8
sector_floor_z equ 0x27c3a8
cansee equ 0x50d33
report_error equ 0x26a03
move_sprite_toward_target equ 0x197f8
destination_scan_limit_message equ 0x2d8
destination_search_limit_message equ 0x2f9
sprite_scan_limit_message equ 0x325
sprite_search_limit_message equ 0x347
sector_ceiling_z equ 0x27c3a4

select_sprite_path_target equ 0x19c7d
.check_route_state equ 0x19cd2
.skip_ceiling_trace equ 0x19d28
.check_floor_trace equ 0x19d2d
.skip_floor_trace equ 0x19d7c
.check_direct_visibility equ 0x19d81
.find_waypoint_near_destination equ 0x19d92
.restart_destination_scan equ 0x19d9c
.measure_destination_waypoint equ 0x19da0
.advance_destination_scan equ 0x19dec
.check_destination_scan_limit equ 0x19ded
.check_destination_search_result equ 0x19dff
.expand_destination_search equ 0x19e19
.use_supplied_destination_waypoint equ 0x19e20
.find_waypoint_near_sprite equ 0x19e28
.restart_sprite_scan equ 0x19e32
.measure_sprite_waypoint equ 0x19e36
.advance_sprite_scan equ 0x19e83
.check_sprite_scan_limit equ 0x19e84
.check_sprite_search_result equ 0x19e96
.expand_sprite_search equ 0x19eb0
.look_up_next_waypoint equ 0x19eb7
.load_selected_waypoint equ 0x19f42
.check_cache_distance equ 0x19f54
.invalidate_cached_target equ 0x19f87
.store_cached_target equ 0x19f93
.move_sprite equ 0x19f9f

section .keep_19c92 align=1 vstart=0x19c92
    mov edi, ecx
    mov ebx, [esp + 0x48]

section .keep_19cc9 align=1 vstart=0x19cc9 follows=.keep_19c92
    mov [esp + 0x4], edx
    jmp near .check_cache_distance

section .keep_19cd9 align=1 vstart=0x19cd9 follows=.keep_19cc9
    jnz near .use_supplied_destination_waypoint

section .keep_19ce3 align=1 vstart=0x19ce3 follows=.keep_19cd9
    movsx eax, cx
    push eax
    mov edx, eax

section .keep_19d07 align=1 vstart=0x19d07 follows=.keep_19ce3
    mov esi, [esp + 0x10]

section .keep_19d0e align=1 vstart=0x19d0e follows=.keep_19d07
    mov edx, [nosplit eax*8 + sector_ceiling_z]
    mov eax, [esp + 0x1c]

section .keep_19d33 align=1 vstart=0x19d33 follows=.keep_19d0e
    jz short .skip_floor_trace

section .keep_19d3f align=1 vstart=0x19d3f follows=.keep_19d33
    mov eax, [nosplit eax*8 + sector_floor_z]

section .keep_19d47 align=1 vstart=0x19d47 follows=.keep_19d3f
    add eax, ebx

section .keep_19d4a align=1 vstart=0x19d4a follows=.keep_19d47
    mov edi, [esp + 0x8]
    mov eax, [esp + 0xc]
    push edi

section .keep_19d60 align=1 vstart=0x19d60 follows=.keep_19d4a
    mov edx, [esp + 0x54]

section .keep_19d6f align=1 vstart=0x19d6f follows=.keep_19d60
    add ebx, edx
    mov edx, [esp + 0x18]

section .keep_19d8c align=1 vstart=0x19d8c follows=.keep_19d6f
    jz near .move_sprite

section .keep_19ed5 align=1 vstart=0x19ed5 follows=.keep_19d8c
    times 3 db 0 ; C-owned signed waypoint-index conversion
    mov ecx, [esp + 0x38]
    times 3 db 0 ; C-owned doubled waypoint-index offset
    mov edx, [ebp + eax*8 + 0x0]
    add edi, ecx
    mov [esp + 0x4], edx
    mov di, [edi]
    mov eax, [ebp + eax*8 + 0x4]
    times 3 db 0 ; C-owned signed waypoint-sector conversion

section .keep_19ef6 align=1 vstart=0x19ef6 follows=.keep_19ed5
    mov eax, edx

section .keep_19efd align=1 vstart=0x19efd follows=.keep_19ef6
    mov edi, [esp + 0x44]

section .keep_19f08 align=1 vstart=0x19f08 follows=.keep_19efd
    push edx
    add eax, edi

section .keep_19f10 align=1 vstart=0x19f10 follows=.keep_19f08
    times 5 db 0 ; C-owned origin-sector load and sign extension

section .keep_19f1b align=1 vstart=0x19f1b follows=.keep_19f10
    mov edx, [esp + 0x10]

section .keep_19f21 align=1 vstart=0x19f21 follows=.keep_19f1b
    push edx

section .keep_19f26 align=1 vstart=0x19f26 follows=.keep_19f21
    mov ebx, [nosplit eax*8 + sector_floor_z]

section .keep_19f31 align=1 vstart=0x19f31 follows=.keep_19f26
    add ebx, edi

section .keep_19f38 align=1 vstart=0x19f38 follows=.keep_19f31
    cwde
    cmp eax, 0x1

section .keep_19f5b align=1 vstart=0x19f5b follows=.keep_19f38
    mov ebp, [esp + 0x4]
    sub edx, ebp

section .keep_19f64 align=1 vstart=0x19f64 follows=.keep_19f5b
    mov ebx, [esp + 0x8]
    mov eax, [esp]
    sub ebx, eax
    mov eax, ebx
    imul eax, ebx

section .keep_19f91 align=1 vstart=0x19f91 follows=.keep_19f64
    jmp short .move_sprite

section .keep_19f97 align=1 vstart=0x19f97 follows=.keep_19f91
    mov eax, [esp]
    mov [edx], ebp

section .keep_19fa4 align=1 vstart=0x19fa4 follows=.keep_19f97
    mov ebx, [esp]
    xor ecx, ecx
    mov edx, [esp + 0x4]
    mov cl, [esp + 0x4c]
