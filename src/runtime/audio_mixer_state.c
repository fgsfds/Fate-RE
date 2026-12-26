/* Locked working storage shared by the IRQ mixer and its two dispatch tables. */
#include "mixstate.h"

char mixer_state_start[4] = { 0 };
struct AudioSample *pcm_current_sample = 0;
unsigned long *volatile pcm_mix_end = 0;
unsigned long pcm_mix_buffer_bytes = 0;
unsigned long *pcm_mix_cursor = 0;
struct AudioSample *pcm_previous_sample = 0;
const unsigned char *volatile pcm_sample_end = 0;
unsigned long pcm_fractional_step = 0;
unsigned long pcm_source_step[2] = { 0, 0 };
unsigned long pcm_mix_flags = 0;
static unsigned long reserved_2c = 0;
unsigned long pcm_output_flags = 0;
volatile long pcm_left_gain = 0x1fff;
volatile long pcm_right_gain = 0x1fff;
static unsigned long reserved_3c = 0;
void (*pcm_selected_mixer)(void) = 0;
char mixer_state_end[4] = { 0 };
