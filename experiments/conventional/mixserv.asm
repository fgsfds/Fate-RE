; Service the HMI driver cursor and mix queued samples into the output ring.
.386
.model flat
.data
extrn _pcm_mix_buffer_bytes:dword
extrn _pcm_mix_end:dword
extrn _pcm_previous_sample:dword
extrn _pcm_current_sample:dword
extrn _pcm_mix_flags:dword
extrn _pcm_left_gain:dword
extrn _pcm_right_gain:dword
extrn _pcm_fractional_step:dword
extrn _pcm_source_step:dword
extrn _pcm_selected_mixer:dword
extrn _pcm_sample_end:dword
extrn _pcm_mix_cursor:dword
extrn _pcm_output_flags:dword
.code
extrn _audio_input_dispatch:dword, _audio_output_dispatch:dword
public service_driver_
service_driver_:
include mixbody.inc
end
