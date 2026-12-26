; DOS descriptor I/O using the buffer selector supplied by the caller.
.386
.model flat
_TEXT segment word public use32 'CODE'
extrn dos_search_status_:near
public _dos_read_, _dos_write_
include dosio.inc
_TEXT ends
end
