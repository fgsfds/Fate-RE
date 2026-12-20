; Provide the two symbolic slope exits until their owning units are linked.
.386
.model flat
.code
public finish_slope_height_
public finish_combined_height_

finish_slope_height_:
    add esp, 12
    pop ebp
    pop edi
    pop esi
    pop ecx
    ret

finish_combined_height_:
    pop ebp
    pop edi
    pop esi
    ret 4
end
