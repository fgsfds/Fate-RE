; Link-only exit until the shared transcol epilogue is available.
.386
.model flat
.code
public completemirror_restore_
completemirror_restore_:
    add esp, 10h
    pop ebp
ifdef SPRITE_RETURN
public shared_graphics_epilogue_
shared_graphics_epilogue_:
endif
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    ret
end
