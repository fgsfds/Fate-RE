; The exact build, WASM trials and this library share the same fill instructions.
bits 32

segment _TEXT public use32 class=CODE align=16
global __STOSB, __STOSD

%include "rtfill.inc"

segment _DATA public use32 class=DATA align=2
group DGROUP _DATA
