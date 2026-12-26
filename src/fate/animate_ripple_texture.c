/* Update the 128 by 128 water tile. Each pass spawns and ages rings,
 * wraps a five-bit copy around the edges, then filters four pixels at
 * a time. Watcom needs explicit initial jumps to keep the shared loop
 * tests at the bottom, including on the first iteration. */
#define RIPPLE_SIDE 128
#define RIPPLE_STRIDE (RIPPLE_SIDE + 4)
#define RIPPLE_BOTTOM ((RIPPLE_SIDE + 1) * RIPPLE_STRIDE)
#define RIPPLE_RIGHT (RIPPLE_SIDE + 1)
#define RIPPLE_ROW_WORDS (RIPPLE_SIDE / 4)
#define RIPPLE_MAX_COUNT 32

/* The DOS tile is byte-addressable. A packed word permits the original
 * four-pixel accesses even at the unaligned start of a bordered row. */
#pragma pack(1)
typedef struct {
    unsigned long value;
} RippleWord;

typedef struct {
    RippleWord words[RIPPLE_SIDE * RIPPLE_ROW_WORDS];
} RippleTexture;

typedef struct {
    unsigned char left;
    RippleWord word[RIPPLE_ROW_WORDS];
    unsigned char tail[3];
} RippleRow;

typedef struct {
    RippleRow row[RIPPLE_SIDE + 2];
} RippleBuffer;
#pragma pack()

extern int radial_sample_count[], ripple_speed[];
extern unsigned int radial_x_offsets[32 * RIPPLE_SIDE], radial_y_offsets[32 * RIPPLE_SIDE];
extern int ripple_radius[], ripple_origin_x[], ripple_origin_y[];
extern int ripple_count, ripple_frame;
extern RippleBuffer ripple_buffer;

#define RIPPLE_PLANE ((unsigned char *)&ripple_buffer)

#define RADIAL_AT(table, offset) \
    (*(const unsigned int *)((const unsigned char *)&(table) + (offset)))

typedef struct {
    int index;
    unsigned char *end;
    unsigned int amplitude, origin_x;
    unsigned char last_column;
} RippleScratch;

extern unsigned int ripple_random(void);
#pragma aux ripple_random "random_value_" value [eax] modify exact [eax];

/* These empty Watcom intrinsics emit no instructions. They constrain
 * register allocation across the RNG calls, the stack frame and the
 * four unrolled sums. lookup_index leaves the live slot in EBP. Only AL is
 * defined by from_al, so every consumer masks off the upper bits. */
extern int int_eax(int);
#pragma aux int_eax = "" parm [eax] value [eax] modify exact [eax];
extern unsigned char *ptr_ecx(unsigned char *);
#pragma aux ptr_ecx = "" parm [ecx] value [ecx] modify exact [ecx];

extern unsigned int uint_edi(unsigned int);
#pragma aux uint_edi = "" parm [edi] value [edi] modify exact [edi];

extern unsigned char *ptr_ebx(unsigned char *);
#pragma aux ptr_ebx = "" parm [ebx] value [ebx] modify exact [ebx];
extern unsigned char byte_al(unsigned char);
#pragma aux byte_al = "" parm [al] value [al] modify exact [al];
extern int int_edi(int);
#pragma aux int_edi = "" parm [edi] value [edi] modify exact [edi];

extern unsigned char *ptr_eax(unsigned char *);
#pragma aux ptr_eax = "" parm [eax] value [eax] modify exact [eax];
extern unsigned int uint_eax(unsigned int);
#pragma aux uint_eax = "" parm [eax] value [eax] modify exact [eax];
extern int int_ecx(int);
#pragma aux int_ecx = "" parm [ecx] value [ecx] modify exact [ecx];
extern unsigned int uint_ebx(unsigned int);
#pragma aux uint_ebx = "" parm [ebx] value [ebx] modify exact [ebx];
extern int int_esi(int);
#pragma aux int_esi = "" parm [esi] value [esi] modify exact [esi];
extern unsigned char byte_cl(unsigned char);
#pragma aux byte_cl = "" parm [cl] value [cl] modify exact [cl];
extern int from_al(unsigned char);
#pragma aux from_al = "" parm [al] value [eax] modify exact [];

extern void save_countdown(void);
#pragma aux save_countdown = "" modify exact [ecx edi];

extern int lookup_index(int);
#pragma aux lookup_index = "" parm [eax] value [eax] modify exact [eax ebx ecx esi edi];

/* Finish the Y and radius writes before increasing the live ring count. */
extern void finish_ring(void);
#pragma aux finish_ring = "" modify exact [];

extern unsigned char *ptr_edx(unsigned char *);
#pragma aux ptr_edx = "" parm [edx] value [edx] modify exact [edx];

/* The stencil omits the lower-right sample. Keep the byte sums and the
 * four-pixel assembly order of the original packed output word. */
#define RIPPLE_SUM(source, total, partial) \
    do { \
        unsigned char *center_byte = (source); \
        total = byte_al(center_byte[-133]); \
        partial = center_byte[-1]; \
        total += center_byte[-132]; \
        partial += center_byte[131]; \
        total += center_byte[-131]; \
        partial += center_byte[132]; \
        total = byte_al(total + center_byte[1]); \
        total = byte_al(total + partial); \
    } while (0)

void animate_ripple_texture(RippleTexture *);
#pragma aux animate_ripple_texture parm routine [eax] modify exact [eax];

void animate_ripple_texture(RippleTexture *texture)
{
    volatile RippleScratch frame;
    unsigned char *pixels;
    int remaining, count, one;
    int row, column;

    pixels = ptr_edx((unsigned char *)texture);
    count = RIPPLE_MAX_COUNT - ripple_count;
    --count;
    if (count >= 3)
        count = 3;
    one = 1;
    frame.index = count;
    goto test_spawn;
    do {
        unsigned int x = ripple_random();
        int prior = int_ecx(remaining);
        unsigned int y;
        int next, slot;

        save_countdown();
        slot = ripple_count;

        x &= RIPPLE_SIDE - 1U;
        remaining = prior - one;
        ripple_origin_x[slot] = x;
        y = ripple_random();
        frame.index = remaining;
        y = uint_ebx(y);
        slot = ripple_count;
        y = uint_ebx(y & (RIPPLE_SIDE - 1U));
        next = int_edi(slot + one);
        ripple_origin_y[slot] = y;
        ripple_radius[slot] = one;
        finish_ring();
        ripple_count = next;
    test_spawn:
        remaining = int_ecx(frame.index);
    } while (remaining >= 0);

    /* Walk backwards so replacing a spent ring never updates one twice. */
    frame.index = ripple_count - 1;
    goto test_ring;
    do {
        int slot = int_eax(remaining);
        int index = lookup_index(slot);
        unsigned int sign = (unsigned int)slot;
        unsigned int amplitude;
        int amplitude_radius, radius, sample;
        unsigned int origin_x, origin_y;
        int next_radius;

        sign &= 1U;
        amplitude_radius = ripple_radius[index];
        sign += sign;
        amplitude = uint_eax((unsigned int)ripple_speed[amplitude_radius]);
        --sign;
        amplitude = uint_eax(amplitude * sign);
        radius = ripple_radius[slot];
        sample = radial_sample_count[radius];
        frame.amplitude = amplitude;
        origin_x = uint_eax(ripple_origin_x[slot]);
        --sample;
        frame.origin_x = origin_x;
        origin_y = ripple_origin_y[slot];
        goto test_sample;
        do {
            unsigned int x = uint_eax(radius);
            unsigned int offset = sample;
            unsigned int y;
            unsigned char *pixel;

            /* Each table holds 128 dword offsets per radius. */
            x *= RIPPLE_SIDE * sizeof(unsigned int);
            offset *= sizeof(unsigned int);
            offset += x;
            origin_x = uint_ebx(frame.origin_x);
            x = uint_eax(RADIAL_AT(radial_x_offsets, offset));
            x += origin_x;
            y = uint_ebx(RADIAL_AT(radial_y_offsets, offset));
            x &= RIPPLE_SIDE - 1U;
            y += origin_y;
            x = uint_eax(x << 7);
            y &= RIPPLE_SIDE - 1U;
            x += y;
            pixel = ptr_ecx(pixels + x);
            *pixel += (unsigned char)frame.amplitude;
            if (int_eax(*pixel) < 192)
                *pixel = 192;
            --sample;
        test_sample:
            ;
        } while (sample >= 0);

        slot = frame.index;
        next_radius = ripple_radius[slot] + 1;
        ripple_radius[slot] = next_radius;
        if (next_radius > 10) {
            int last = int_esi(ripple_count - 1);
            int last_x = int_ecx(ripple_origin_x[last]);
            int last_radius = uint_ebx(ripple_radius[last]);
            int last_y;

            ripple_count = last;
            ripple_origin_x[slot] = last_x;
            last_y = ripple_origin_y[last];
            ripple_radius[slot] = last_radius;
            ripple_origin_y[slot] = last_y;
        }
        --frame.index;
    test_ring:
        remaining = int_eax(frame.index);
    } while (remaining >= 0);

    {
        unsigned char *destination = RIPPLE_PLANE + RIPPLE_STRIDE + 1;
        const RippleWord *input = ((RippleTexture *)pixels)->words;

        row = 0;
        goto test_mask_row;
        do {
            int words = RIPPLE_ROW_WORDS;
            unsigned char *next;

            goto test_mask_word;
            do {
                unsigned int masked = uint_edi(input->value);
                words = int_ecx(words - 1);
                masked &= 0x1f1f1f1fU;
                ++input;
                ((RippleWord *)destination)->value = masked;
                destination = next;
            test_mask_word:
                next = ptr_ebx(destination + sizeof(RippleWord));
            } while (words > 0);
            destination = next;
            ++row;
        test_mask_row:
            ;
        } while (row < RIPPLE_SIDE);
    }

    /* Wrap the two rows, the two columns and finally the corners. */
    column = 0;
    goto test_border_column;
    do {
        unsigned char first_row;
        RIPPLE_PLANE[1 + column] = pixels[(RIPPLE_SIDE - 1) * RIPPLE_SIDE + column] & 31;
        first_row = pixels[column];
        column = int_ecx(column + 1);
        RIPPLE_PLANE[RIPPLE_BOTTOM + column] = byte_al(first_row & 31);
    test_border_column:
        ;
    } while (column < RIPPLE_SIDE);

    row = 0;
    goto test_border_row;
    do {
        int source = row * RIPPLE_SIDE;
        unsigned char last_column = byte_al(pixels[source + RIPPLE_SIDE - 1] & 31);
        int dest;

        ++row;
        frame.last_column = last_column;
        dest = row * (RIPPLE_STRIDE / 4);
        RIPPLE_PLANE[dest * 4] = byte_cl(frame.last_column);
        RIPPLE_PLANE[dest * 4 + RIPPLE_RIGHT] = pixels[source] & 31;
    test_border_row:
        ;
    } while (row < RIPPLE_SIDE);

    RIPPLE_PLANE[0] = pixels[RIPPLE_SIDE * RIPPLE_SIDE - 1] & 31;
    RIPPLE_PLANE[RIPPLE_RIGHT] = pixels[(RIPPLE_SIDE - 1) * RIPPLE_SIDE] & 31;
    RIPPLE_PLANE[RIPPLE_BOTTOM] = pixels[RIPPLE_SIDE - 1] & 31;
    /* The unused lower-right value lands in padding in the original. */
    RIPPLE_PLANE[RIPPLE_BOTTOM + RIPPLE_RIGHT + 2] = pixels[0] & 31;

    /* Pack the high five bits of each sum into one palette word. */
    {
        RippleWord *output = ((RippleTexture *)pixels)->words;

        row = 0;
        goto test_output_row;
        do {
            unsigned char *center = ptr_eax(RIPPLE_PLANE + ((row + 1) * RIPPLE_STRIDE + 1));
            unsigned char sum, partial;
            int packed, value;
            unsigned char *byte;

            frame.end = center + RIPPLE_SIDE;
            center = ptr_ecx(center);
            goto test_output_word;
            do {
                byte = ptr_ebx(center);
                RIPPLE_SUM(byte, sum, partial);
                byte = center + 1;
                packed = from_al(sum);
                RIPPLE_SUM(byte, sum, partial);
                value = from_al(sum);
                packed = int_edi(packed & 248);
                value = int_eax(value & 248);
                packed >>= 3;
                value <<= 5;
                byte = ptr_ebx(center + 2);
                packed = int_edi(packed + value);
                RIPPLE_SUM(byte, sum, partial);
                value = int_eax(from_al(sum) & 248);
                value = int_eax(value << 13);
                byte = ptr_ebx(center + 3);
                packed = int_edi(packed + value);
                RIPPLE_SUM(byte, sum, partial);
                value = from_al(sum) & 248;
                value <<= 21;
                packed = int_eax(value + packed);
                center += sizeof(RippleWord);
                output->value = packed - 0x3d3d3d3eU;
                ++output;
            test_output_word:
                ;
            } while ((long)center < (long)frame.end);
            ++row;
        test_output_row:
            ;
        } while (row < RIPPLE_SIDE);
    }

    /* The original frame counter increments modulo 2^32. */
    ++*(unsigned int *)&ripple_frame;
}
