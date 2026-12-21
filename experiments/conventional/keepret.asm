; Temporary link-only exit shared with the ceiling scan in the demo.
.386
.model flat
.code
public finish_keepaway_

finish_keepaway_:
    add esp, 14h
    pop ebp
    pop edi
    pop esi
    pop ecx
    ret
end
