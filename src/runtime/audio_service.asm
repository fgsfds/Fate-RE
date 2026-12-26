; Flat image for the exact build.
BITS 32
ORG 0x66b75

; Translate MASM operand qualifiers for the shared instruction body.
%define ptr
%define offset
%define fword far

_pcm_mix_buffer_bytes equ 0x16c14
_pcm_mix_end equ 0x16c10
_pcm_previous_sample equ 0x16c1c
_pcm_current_sample equ 0x16c0c
_pcm_mix_flags equ 0x16c30
_pcm_left_gain equ 0x16c3c
_pcm_right_gain equ 0x16c40
_pcm_fractional_step equ 0x16c24
_pcm_source_step equ 0x16c28
_audio_input_dispatch equ 0x5bdb9
_pcm_selected_mixer equ 0x16c48
_pcm_sample_end equ 0x16c20
_pcm_mix_cursor equ 0x16c18
_pcm_output_flags equ 0x16c38
_audio_output_dispatch equ 0x5dcfd

service_audio_driver:
%include "src/runtime/mixbody.inc"
