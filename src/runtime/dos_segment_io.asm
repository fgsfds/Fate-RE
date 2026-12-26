; DOS descriptor I/O using the caller's buffer selector.
BITS 32
ORG 0x6e666

dos_search_status_ equ 0x6e78e

%define _dos_read_ read_driver_image
%define _dos_write_ write_segment_buffer
%include "src/runtime/dosio.inc"
