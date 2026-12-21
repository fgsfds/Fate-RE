/* Pinned Watcom/x86 ABI: little-endian, 16-bit two's-complement short with
   no trapping representation. Snapshot the complete incoming AX/BX on every
   invocation, then replace only its high representation byte; AL/BL survive.
   Union reinterpretation is target-specific, not portable sample arithmetic.
   The empty Watcom bindings below constrain register allocation. */
typedef union { short word; unsigned char byte[2]; } PcmWord;
typedef char pcm_word_size[sizeof(PcmWord) == 2 ? 1 : -1];
extern short incoming_left_word(void);
#pragma aux incoming_left_word = "" value [ax] modify exact [ax];
extern short incoming_right_word(void);
#pragma aux incoming_right_word = "" value [bx] modify exact [bx];
extern short constrain_left_word(short);
#pragma aux constrain_left_word = "" parm [ax] value [ax] modify exact [];
extern short constrain_right_word(short);
#pragma aux constrain_right_word = "" parm [bx] value [bx] modify exact [];
extern unsigned char left_high(unsigned char);
#pragma aux left_high = "" parm [ah] value [ah] modify exact [];
extern unsigned char right_high(unsigned char);
#pragma aux right_high = "" parm [bh] value [bh] modify exact [];
#define load_left_byte(p) (left_bits.word = incoming_left_word(), \
                           left_bits.byte[1] = left_high(*(p)), \
                           constrain_left_word(left_bits.word))
#define load_right_byte(p) (right_bits.word = incoming_right_word(), \
                            right_bits.byte[1] = right_high(*(p)), \
                            constrain_right_word(right_bits.word))
#define read_left_byte(p) load_left_byte(p)
#define read_right_byte(p) load_right_byte((p) + 1)
#define read_swapped_left_byte(p) load_left_byte((p) + 1)
#define read_swapped_right_byte(p) load_right_byte(p)

/*
 * Add PCM input to the mixer accumulators, with optional channel swapping,
 * gain scaling and fractional source stepping. The source end is exclusive.
 * The output end is the last permitted frame start and is tested after each
 * frame, as in the original mixer ABI.
 *
 * The byte loads replace AH or BH and preserve the incoming low byte.
 * Keep the source cursor in ESI and the accumulator cursor in EDI.
 */
extern const unsigned char * volatile pcm_sample_end;
extern unsigned long * volatile pcm_mix_end;
/* Pinned Watcom/x86 supports unaligned little-endian 16-bit loads. */
#define pcm_word_at(p, offset) (*(const volatile short *)((p) + (offset)))
#define read_left_word(p) constrain_left_word(pcm_word_at(p, 0))
extern long extend_left(short);
#pragma aux extend_left = 0x0f 0xbf 0xc0 parm [ax] value [eax] modify exact [eax];
#define advance_word_src(p) ((p) + 2)
#define advance_dst(p) ((p) + 1)
extern short flip_left_bias(short);
#pragma aux flip_left_bias = "xor eax,8000h" parm [ax] value [ax] modify exact [eax];

extern const unsigned char *mix_source(void);
#pragma aux mix_source = "" value [esi] modify exact [];
extern unsigned long *mix_destination(void);
#pragma aux mix_destination = "" value [edi] modify exact [];
extern void set_mix_source(const unsigned char *);
#pragma aux set_mix_source = parm [esi] modify exact [];
extern void set_mix_destination(unsigned long *);
#pragma aux set_mix_destination = parm [edi] modify exact [];
extern const unsigned char *advance_byte_src(const unsigned char *);
#pragma aux advance_byte_src = "add esi,1" parm [esi] value [esi] modify exact [esi];

#define read_right_word(p) constrain_right_word(pcm_word_at(p, 2))
#define read_swapped_right_word(p) constrain_right_word(pcm_word_at(p, 0))
#define read_swapped_left_word(p) constrain_left_word(pcm_word_at(p, 2))

extern short flip_right_bias(short);
#pragma aux flip_right_bias = "xor ebx,8000h" parm [bx] value [bx] modify exact [ebx];
extern long constrain_extended_right(long);
#pragma aux constrain_extended_right = "" parm [ebx] value [ebx] modify exact [];
#define extend_right(value) constrain_extended_right((long)(value))
extern short duplicate_left(short);
#pragma aux duplicate_left = 0x8b 0xd8 parm [ax] value [bx] modify exact [ebx];

/* WCC386 /3r zero-extends each input into EAX. IMUL uses the low
   signed word. Keep the original DX:AX product and double its high
   word before the signed conversion, including 16-bit wraparound. */
extern volatile short pcm_left_gain, pcm_right_gain;
extern long scaled_result(long);
#pragma aux scaled_result = parm [edx] value [edx] modify exact [];
extern short multiply_left_word(unsigned long);
#pragma aux multiply_left_word = "imul word ptr pcm_left_gain" 0x03 0xd2 parm [eax] value [dx] modify exact [eax edx];
extern short multiply_right_word(unsigned long);
#pragma aux multiply_right_word = "imul word ptr pcm_right_gain" 0x03 0xd2 parm [eax] value [dx] modify exact [eax edx];

#define scale_left(v) scaled_result((long)multiply_left_word((unsigned short)(v)))
#define scale_right(v) scaled_result((long)multiply_right_word((unsigned short)(v)))
/* ECX holds the fractional source position. Each addition must compile
   to ADD ECX,[step] immediately before ADC. This mixer relies on the
   carry flag left by Watcom /3r when it compiles the addition. */
extern unsigned long pcm_fractional_step, pcm_source_step[2];
extern unsigned long fractional_position(void);
#pragma aux fractional_position = "" value [ecx] modify exact [ecx];
extern const unsigned char *step_byte_with_carry(const unsigned char *, unsigned long);
#pragma aux step_byte_with_carry = "adc esi,pcm_source_step" parm [esi] [ecx] value [esi] modify exact [ecx esi];
#define step_mono_byte(p) step_byte_with_carry(p, fractional_position() + pcm_fractional_step)

/* For larger frames the carry picks one of two byte strides. EBP is
   scratch here. Keep the original XOR EBP,EBP and ADC EBP,EBP encodings. */
extern unsigned long reset_frame_carry(void);
#pragma aux reset_frame_carry = 0x33 0xed value [ecx] modify exact [ecx];
extern unsigned long source_carry(unsigned long);
#pragma aux source_carry = 0x13 0xed parm [ecx] value [ebp] modify exact [ecx];
#define step_frame(p) ((p) + pcm_source_step[source_carry(reset_frame_carry() + pcm_fractional_step)])

#define advance_double_word_src(p) ((p) + 4)
#define advance_stereo_dst(p) ((p) + 2)

#define MIX_PCM(name, read_left, read_right, step, advance_output, \
                unsigned_pcm, stereo_in, stereo_out, scaled, swapped) \
    void name(const unsigned char *src, unsigned long *dst) \
    { \
        short left, right = 0; \
        PcmWord left_bits, right_bits; \
        long sample; \
        set_mix_source(src); \
        set_mix_destination(dst); \
        do { \
            if (mix_source() >= pcm_sample_end) \
                return; \
            if (stereo_in && swapped) \
                right = read_right(mix_source()); \
            left = read_left(mix_source()); \
            if (stereo_in && !swapped) \
                right = read_right(mix_source()); \
            if (unsigned_pcm) { \
                left = flip_left_bias(left); \
                if (stereo_in) \
                    right = flip_right_bias(right); \
            } \
 \
            if (scaled) { \
                if (stereo_out && !stereo_in) \
                    right = duplicate_left(left); \
                mix_destination()[0] += scale_left(left); \
                if (stereo_out) \
                    mix_destination()[1] += scale_right(right); \
            } else { \
                sample = extend_left(left); \
                mix_destination()[0] += sample; \
                if (stereo_out) \
                    mix_destination()[1] += stereo_in ? extend_right(right) : sample; \
            } \
 \
            set_mix_destination(advance_output(mix_destination())); \
            set_mix_source(step(mix_source())); \
        } while (mix_destination() <= pcm_mix_end); \
    }

void mix_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 0, 0, 0, 0, 0)

void mix_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 1, 0, 0, 0, 0)

void mix_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_mono_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 0, 0, 0, 0, 0)

void mix_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 1, 0, 0, 0, 0)

void mix_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 0, 0, 1, 0, 0)

void mix_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 1, 0, 1, 0, 0)

void mix_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_stereo_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 0, 0, 1, 0, 0)

void mix_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 1, 0, 1, 0, 0)

void mix_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_word_src, advance_dst, 0, 1, 0, 0, 0)

void mix_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_word_src, advance_dst, 1, 1, 0, 0, 0)

void mix_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_mono_signed_16, read_left_word, read_right_word,
        advance_double_word_src, advance_dst, 0, 1, 0, 0, 0)

void mix_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_double_word_src, advance_dst, 1, 1, 0, 0, 0)

void mix_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_word_src, advance_stereo_dst, 0, 1, 1, 0, 0)

void mix_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_word_src, advance_stereo_dst, 1, 1, 1, 0, 0)

void mix_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_stereo_signed_16, read_left_word, read_right_word,
        advance_double_word_src, advance_stereo_dst, 0, 1, 1, 0, 0)

void mix_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_stereo_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_double_word_src, advance_stereo_dst, 1, 1, 1, 0, 0)

void resample_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 0, 0, 0, 0, 0)

void resample_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 1, 0, 0, 0, 0)

void resample_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 0, 0, 0, 0)

void resample_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 0, 0, 0, 0)

void resample_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 0, 0, 1, 0, 0)

void resample_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 1, 0, 1, 0, 0)

void resample_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 0, 1, 0, 0)

void resample_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 0, 1, 0, 0)

void resample_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_mono_signed_8, read_left_byte, read_right_byte,
        step_frame, advance_dst, 0, 1, 0, 0, 0)

void resample_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_frame, advance_dst, 1, 1, 0, 0, 0)

void resample_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 1, 0, 0, 0)

void resample_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 1, 0, 0, 0)

void resample_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_frame, advance_stereo_dst, 0, 1, 1, 0, 0)

void resample_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_frame, advance_stereo_dst, 1, 1, 1, 0, 0)

void resample_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 1, 1, 0, 0)

void resample_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_stereo_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 1, 1, 0, 0)

void mix_scaled_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 0, 0, 0, 1, 0)

void mix_scaled_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 1, 0, 0, 1, 0)

void mix_scaled_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_mono_to_mono_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 0, 0, 0, 1, 0)

void mix_scaled_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 1, 0, 0, 1, 0)

void mix_scaled_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 0, 0, 1, 1, 0)

void mix_scaled_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 1, 0, 1, 1, 0)

void mix_scaled_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_mono_to_stereo_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 0, 0, 1, 1, 0)

void mix_scaled_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 1, 0, 1, 1, 0)

void mix_scaled_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_word_src, advance_dst, 0, 1, 0, 1, 0)

void mix_scaled_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_word_src, advance_dst, 1, 1, 0, 1, 0)

void mix_scaled_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_mono_signed_16, read_left_word, read_right_word,
        advance_double_word_src, advance_dst, 0, 1, 0, 1, 0)

void mix_scaled_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_double_word_src, advance_dst, 1, 1, 0, 1, 0)

void mix_scaled_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_word_src, advance_stereo_dst, 0, 1, 1, 1, 0)

void mix_scaled_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_word_src, advance_stereo_dst, 1, 1, 1, 1, 0)

void mix_scaled_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_stereo_signed_16, read_left_word, read_right_word,
        advance_double_word_src, advance_stereo_dst, 0, 1, 1, 1, 0)

void mix_scaled_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_stereo_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_double_word_src, advance_stereo_dst, 1, 1, 1, 1, 0)

void resample_scaled_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 0, 0, 0, 1, 0)

void resample_scaled_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 1, 0, 0, 1, 0)

void resample_scaled_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_mono_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 0, 0, 1, 0)

void resample_scaled_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 0, 0, 1, 0)

void resample_scaled_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 0, 0, 1, 1, 0)

void resample_scaled_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 1, 0, 1, 1, 0)

void resample_scaled_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_mono_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 0, 1, 1, 0)

void resample_scaled_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 0, 1, 1, 0)

void resample_scaled_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_mono_signed_8, read_left_byte, read_right_byte,
        step_frame, advance_dst, 0, 1, 0, 1, 0)

void resample_scaled_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_frame, advance_dst, 1, 1, 0, 1, 0)

void resample_scaled_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 1, 0, 1, 0)

void resample_scaled_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 1, 0, 1, 0)

void resample_scaled_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_frame, advance_stereo_dst, 0, 1, 1, 1, 0)

void resample_scaled_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_frame, advance_stereo_dst, 1, 1, 1, 1, 0)

void resample_scaled_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 1, 1, 1, 0)

void resample_scaled_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_stereo_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 1, 1, 1, 0)

void mix_swapped_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 0, 0, 0, 0, 1)

void mix_swapped_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 1, 0, 0, 0, 1)

void mix_swapped_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_mono_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 0, 0, 0, 0, 1)

void mix_swapped_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 1, 0, 0, 0, 1)

void mix_swapped_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 0, 0, 1, 0, 1)

void mix_swapped_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 1, 0, 1, 0, 1)

void mix_swapped_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_stereo_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 0, 0, 1, 0, 1)

void mix_swapped_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi];
MIX_PCM(mix_swapped_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 1, 0, 1, 0, 1)

void mix_swapped_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_mono_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_dst, 0, 1, 0, 0, 1)

void mix_swapped_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_mono_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_dst, 1, 1, 0, 0, 1)

void mix_swapped_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_mono_signed_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_dst, 0, 1, 0, 0, 1)

void mix_swapped_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_mono_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_dst, 1, 1, 0, 0, 1)

void mix_swapped_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_stereo_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_stereo_dst, 0, 1, 1, 0, 1)

void mix_swapped_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_stereo_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_stereo_dst, 1, 1, 1, 0, 1)

void mix_swapped_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_stereo_signed_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_stereo_dst, 0, 1, 1, 0, 1)

void mix_swapped_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_swapped_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx];
MIX_PCM(mix_swapped_stereo_to_stereo_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_stereo_dst, 1, 1, 1, 0, 1)

void resample_swapped_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 0, 0, 0, 0, 1)

void resample_swapped_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 1, 0, 0, 0, 1)

void resample_swapped_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 0, 0, 0, 1)

void resample_swapped_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 0, 0, 0, 1)

void resample_swapped_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 0, 0, 1, 0, 1)

void resample_swapped_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 1, 0, 1, 0, 1)

void resample_swapped_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 0, 1, 0, 1)

void resample_swapped_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ecx];
MIX_PCM(resample_swapped_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 0, 1, 0, 1)

void resample_swapped_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_mono_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_dst, 0, 1, 0, 0, 1)

void resample_swapped_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_mono_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_dst, 1, 1, 0, 0, 1)

void resample_swapped_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_mono_signed_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_dst, 0, 1, 0, 0, 1)

void resample_swapped_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_mono_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_dst, 1, 1, 0, 0, 1)

void resample_swapped_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_stereo_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_stereo_dst, 0, 1, 1, 0, 1)

void resample_swapped_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_stereo_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_stereo_dst, 1, 1, 1, 0, 1)

void resample_swapped_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_stereo_signed_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_stereo_dst, 0, 1, 1, 0, 1)

void resample_swapped_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_swapped_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx ecx];
MIX_PCM(resample_swapped_stereo_to_stereo_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_stereo_dst, 1, 1, 1, 0, 1)

void mix_scaled_swapped_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_swapped_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 0, 0, 0, 1, 1)

void mix_scaled_swapped_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_swapped_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_dst, 1, 0, 0, 1, 1)

void mix_scaled_swapped_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_swapped_mono_to_mono_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 0, 0, 0, 1, 1)

void mix_scaled_swapped_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi edx];
MIX_PCM(mix_scaled_swapped_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_dst, 1, 0, 0, 1, 1)

void mix_scaled_swapped_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 0, 0, 1, 1, 1)

void mix_scaled_swapped_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        advance_byte_src, advance_stereo_dst, 1, 0, 1, 1, 1)

void mix_scaled_swapped_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_mono_to_stereo_signed_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 0, 0, 1, 1, 1)

void mix_scaled_swapped_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        advance_word_src, advance_stereo_dst, 1, 0, 1, 1, 1)

void mix_scaled_swapped_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_mono_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_dst, 0, 1, 0, 1, 1)

void mix_scaled_swapped_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_mono_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_dst, 1, 1, 0, 1, 1)

void mix_scaled_swapped_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_mono_signed_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_dst, 0, 1, 0, 1, 1)

void mix_scaled_swapped_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_mono_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_dst, 1, 1, 0, 1, 1)

void mix_scaled_swapped_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_stereo_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_stereo_dst, 0, 1, 1, 1, 1)

void mix_scaled_swapped_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_stereo_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        advance_word_src, advance_stereo_dst, 1, 1, 1, 1, 1)

void mix_scaled_swapped_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_stereo_signed_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_stereo_dst, 0, 1, 1, 1, 1)

void mix_scaled_swapped_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux mix_scaled_swapped_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx];
MIX_PCM(mix_scaled_swapped_stereo_to_stereo_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        advance_double_word_src, advance_stereo_dst, 1, 1, 1, 1, 1)

void resample_scaled_swapped_mono_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_mono_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 0, 0, 0, 1, 1)

void resample_scaled_swapped_mono_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_mono_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_dst, 1, 0, 0, 1, 1)

void resample_scaled_swapped_mono_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_mono_signed_16, read_left_word, read_right_word,
        step_frame, advance_dst, 0, 0, 0, 1, 1)

void resample_scaled_swapped_mono_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_mono_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_dst, 1, 0, 0, 1, 1)

void resample_scaled_swapped_mono_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_stereo_signed_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 0, 0, 1, 1, 1)

void resample_scaled_swapped_mono_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_stereo_unsigned_8, read_left_byte, read_right_byte,
        step_mono_byte, advance_stereo_dst, 1, 0, 1, 1, 1)

void resample_scaled_swapped_mono_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_stereo_signed_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 0, 0, 1, 1, 1)

void resample_scaled_swapped_mono_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_mono_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_mono_to_stereo_unsigned_16, read_left_word, read_right_word,
        step_frame, advance_stereo_dst, 1, 0, 1, 1, 1)

void resample_scaled_swapped_stereo_to_mono_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_mono_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_mono_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_dst, 0, 1, 0, 1, 1)

void resample_scaled_swapped_stereo_to_mono_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_mono_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_mono_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_dst, 1, 1, 0, 1, 1)

void resample_scaled_swapped_stereo_to_mono_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_mono_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_mono_signed_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_dst, 0, 1, 0, 1, 1)

void resample_scaled_swapped_stereo_to_mono_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_mono_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_mono_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_dst, 1, 1, 0, 1, 1)

void resample_scaled_swapped_stereo_to_stereo_signed_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_stereo_signed_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_stereo_signed_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_stereo_dst, 0, 1, 1, 1, 1)

void resample_scaled_swapped_stereo_to_stereo_unsigned_8(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_stereo_unsigned_8 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_stereo_unsigned_8, read_swapped_left_byte, read_swapped_right_byte,
        step_frame, advance_stereo_dst, 1, 1, 1, 1, 1)

void resample_scaled_swapped_stereo_to_stereo_signed_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_stereo_signed_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_stereo_signed_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_stereo_dst, 0, 1, 1, 1, 1)

void resample_scaled_swapped_stereo_to_stereo_unsigned_16(const unsigned char *, unsigned long *);
#pragma aux resample_scaled_swapped_stereo_to_stereo_unsigned_16 parm [esi] [edi] modify exact [eax esi edi ebx edx ecx];
MIX_PCM(resample_scaled_swapped_stereo_to_stereo_unsigned_16, read_swapped_left_word, read_swapped_right_word,
        step_frame, advance_stereo_dst, 1, 1, 1, 1, 1)

/*
 * The low seven input flags select bias, width, output and source channel
 * counts, fractional stepping, gain and channel swap. The service indexes
 * the array in CODE and supplies ESI and EDI before entering a mixer.
 */
typedef void InputMixer(const unsigned char *, unsigned long *);

#define FORMATS(X, prefix) \
    X(prefix##_signed_8)    X(prefix##_unsigned_8) \
    X(prefix##_signed_16)   X(prefix##_unsigned_16)

#define CHANNELS(X, operation) \
    FORMATS(X, operation##_mono_to_mono) \
    FORMATS(X, operation##_mono_to_stereo) \
    FORMATS(X, operation##_stereo_to_mono) \
    FORMATS(X, operation##_stereo_to_stereo)

#define INPUTS(X) \
    CHANNELS(X, mix) \
    CHANNELS(X, resample) \
    CHANNELS(X, mix_scaled) \
    CHANNELS(X, resample_scaled) \
    CHANNELS(X, mix_swapped) \
    CHANNELS(X, resample_swapped) \
    CHANNELS(X, mix_scaled_swapped) \
    CHANNELS(X, resample_scaled_swapped)

/* The upper 128 slots are reserved and stay zero. */
#define ENTRY(name) name,
InputMixer * const audio_input_dispatch[256] = { INPUTS(ENTRY) };
