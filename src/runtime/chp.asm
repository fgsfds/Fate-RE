; Watcom-style x87 truncation. Leave the caller's control word intact.
BITS 32
%ifidn __OUTPUT_FORMAT__,obj
segment _TEXT public use32 class=CODE align=2
segment _DATA public use32 class=DATA align=2
group DGROUP _DATA
; Keep the original reference that selects floating point support.
required __8087
global __CHP
segment _TEXT
%else
ORG 0x60304
%endif

__CHP:
    push eax
    wait
    fnstcw [esp]
    wait
    push dword [esp]
    mov byte [esp+1],0x1f
    fldcw [esp]
    frndint
    fldcw [esp+4]
    wait
    lea esp,[esp+8]
    ret
