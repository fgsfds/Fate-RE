; Assemble the existing byte and dword fills as one relocatable DOS module.
.386
.model flat
_TEXT segment para public use32 'CODE'
public __STOSB, __STOSD
include rtfill.inc
_TEXT ends
end
