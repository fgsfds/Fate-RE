#ifndef FATE_MIXSTATE_H
#define FATE_MIXSTATE_H

/* The mixer service writes full gain slots. The input loops multiply by
   their signed low words and use the upper product word. */
extern volatile long pcm_left_gain, pcm_right_gain;
extern const unsigned char *volatile pcm_sample_end;
extern unsigned long *volatile pcm_mix_end;
extern unsigned long pcm_fractional_step, pcm_source_step[2];

#endif
