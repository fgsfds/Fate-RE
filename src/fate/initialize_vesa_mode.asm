; Watcom's isolated C procedure ends in a private register restore.
; The shipped image instead reuses the return in ceilspritescan.
BITS 32
ORG 0x44137

restore_ebp_edi_esi_ecx_ebx equ 0x50347

initialize_vesa_mode_return:
    jmp near restore_ebp_edi_esi_ecx_ebx
