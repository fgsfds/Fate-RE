/* Link-only provider for the six mixer state symbols. The service initializes
   this state at playback time. Neither table is called with a C ABI here. */
const unsigned char * volatile pcm_sample_end;
unsigned long * volatile pcm_mix_end;
unsigned long pcm_fractional_step, pcm_source_step[2];
volatile short pcm_left_gain, pcm_right_gain;

typedef void InputMixer(const unsigned char *, unsigned long *);
extern InputMixer * const audio_input_dispatch[256];
extern void (* const audio_output_dispatch[256])(void);

int main(void)
{
    return audio_input_dispatch[0] == 0 || audio_output_dispatch[0] == 0;
}
