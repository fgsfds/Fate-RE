; Move a far buffer, copying backwards when source and destination overlap.
.386
.model flat
_TEXT segment byte public use32 'CODE'
public _fmemmove_
WORD_COUNT macro
    shr ecx, 1
endm
_fmemmove_:
include dosmove.inc
_TEXT ends
end
