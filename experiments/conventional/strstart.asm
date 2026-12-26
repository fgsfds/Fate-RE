; Supply a stack and a safe DOS return without linking a runtime library.
; The verification scope excludes this harness.
.386
.model flat
.stack 8192
.code
public strstart
strstart:
    mov ax, 4c00h
    int 21h
end strstart
