/* Build four tint levels for each primary color. Each level contains 256
 * RGB triplets. Divide signed channel deltas by eight to truncate toward zero.
 * At weight w, mix v toward the selected primary (64) or black (0)
 * using v + (target - v) * w / 8. Always read the original palette.
 */
extern unsigned char palette_red_fade[], palette_green_fade[], palette_blue_fade[], saved_palette[];

/* The updater enters the same six-register return after the local frame
 * has been released. Keep the spills in their original 20-byte layout. */
typedef union { long sample, row; } FadeSlot;
typedef struct {
    long blue, green;
    FadeSlot primary, secondary;
    unsigned char mixed;
} FadeWork;

/* These Watcom register constraints emit no instructions. A boundary
 * keeps the channel local in EBP across the other live values. */
extern long get_eax(void);
#pragma aux get_eax = "" value [eax] modify exact [];
extern long put_eax(long);
#pragma aux put_eax = "" parm [eax] value [eax] modify exact [];
extern long color_index(void);
#pragma aux color_index = "" value [ebx] modify exact [];
extern long set_color(long);
#pragma aux set_color = "" parm [ebx] value [ebx] modify exact [];
extern long level(void);
#pragma aux level = "" value [ecx] modify exact [];
extern long set_level(long);
#pragma aux set_level = "" parm [ecx] value [ecx] modify exact [];
extern long get_edx(void);
#pragma aux get_edx = "" value [edx] modify exact [];
extern long put_edx(long);
#pragma aux put_edx = "" parm [edx] value [edx] modify exact [];
extern long get_esi(void);
#pragma aux get_esi = "" value [esi] modify exact [];
extern long put_esi(long);
#pragma aux put_esi = "" parm [esi] value [esi] modify exact [];
extern long weight(void);
#pragma aux weight = "" value [edi] modify exact [];
extern long set_weight(long);
#pragma aux set_weight = "" parm [edi] value [edi] modify exact [];
extern unsigned char get_al(void);
#pragma aux get_al = "" value [al] modify exact [];
extern unsigned char put_al(unsigned char);
#pragma aux put_al = "" parm [al] value [al] modify exact [];
extern unsigned char get_dl(void);
#pragma aux get_dl = "" value [dl] modify exact [];
extern unsigned char put_dl(unsigned char);
#pragma aux put_dl = "" parm [dl] value [dl] modify exact [];

extern void channel_boundary(void);
#pragma aux channel_boundary = parm [] modify exact [eax ebx ecx edx esi edi];

void build_palette_fade_tables(void);
#pragma aux build_palette_fade_tables modify exact [eax];
void build_palette_fade_tables(void)
{
    volatile FadeWork work;
    long channel;

    /* Red, then green and blue. */
    set_level(0);
    do {
        set_weight(level() + 1);
        set_color(0);
        do {
            put_esi(color_index());
            put_esi(get_esi() << 2);
            put_esi(get_esi() - color_index());
            put_eax(get_esi() + 1);
            work.green = get_eax();
            put_eax(0);
            put_al(saved_palette[get_esi()]);
            work.primary.sample = get_eax();
            put_eax(64);
            put_eax(get_eax() - work.primary.sample);
            put_eax(get_eax() * weight() / 8);
            put_eax(get_eax() + work.primary.sample);
            channel_boundary();
            work.mixed = get_al();
            put_eax(3 * level());
            channel = get_esi() + 2;
            channel_boundary();
            put_eax(get_eax() * 256);
            put_esi(get_esi() + get_eax());
            work.primary.row = get_eax();
            put_al(work.mixed);
            palette_red_fade[get_esi()] = get_al();

            put_esi(work.green);
            put_esi(saved_palette[get_esi()]);
            put_edx(get_esi());
            put_eax((-get_edx() * weight()) / 8);
            put_eax(get_eax() + get_esi());
            put_esi(work.green);
            put_dl(get_al());
            put_eax(work.primary.row);
            put_eax(get_eax() + get_esi());
            put_esi(saved_palette[channel]);
            palette_red_fade[get_eax()] = get_dl();

            put_edx(get_esi());
            put_eax((-get_edx() * weight()) / 8);
            put_edx(work.primary.row);
            channel += get_edx();
            channel_boundary();
            put_eax(get_eax() + get_esi());
            set_color(color_index() + 1);
            palette_red_fade[channel] = get_al();
        } while (color_index() < 256);
        set_level(weight());
    } while (weight() < 4);

    /* Green, then red and blue. */
    set_level(0);
    do {
        set_weight(level() + 1);
        set_color(0);
        do {
            put_esi(color_index());
            put_esi(get_esi() << 2);
            put_esi(get_esi() - color_index());
            put_eax(get_esi() + 1);
            work.green = get_eax();
            put_edx(work.green);
            put_eax(0);
            put_al(saved_palette[get_edx()]);
            put_edx(64);
            put_edx(get_edx() - get_eax());
            put_edx(get_edx() * weight());
            work.primary.sample = get_eax();
            put_eax(get_edx() / 8);
            put_eax(get_eax() + work.primary.sample);
            channel_boundary();
            work.mixed = get_al();
            put_eax(768 * level());
            put_edx(work.green);
            work.secondary.row = get_eax();
            put_eax(get_eax() + get_edx());
            put_dl(work.mixed);
            palette_green_fade[get_eax()] = get_dl();

            put_eax(0);
            put_al(saved_palette[get_esi()]);
            put_edx(get_eax());
            put_edx(-get_edx() * weight());
            work.primary.sample = get_eax();
            put_eax(get_edx() / 8);
            put_edx(work.primary.sample);
            channel = get_esi() + 2;
            channel_boundary();
            put_eax(get_eax() + get_edx());
            put_esi(get_esi() + work.secondary.row);
            channel_boundary();
            palette_green_fade[get_esi()] = get_al();

            put_esi(saved_palette[channel]);
            put_edx(get_esi());
            put_eax((-get_edx() * weight()) / 8);
            put_eax(get_eax() + get_esi());
            channel += work.secondary.row;
            channel_boundary();
            set_color(color_index() + 1);
            palette_green_fade[channel] = get_al();
        } while (color_index() < 256);
        set_level(weight());
    } while (weight() < 4);

    /* Blue, then green and red. */
    set_level(0);
    do {
        set_weight(level() + 1);
        set_color(0);
        do {
            put_esi(color_index());
            put_esi(get_esi() << 2);
            put_esi(get_esi() - color_index());
            channel = get_esi() + 1;
            put_eax(get_esi() + 2);
            work.blue = get_eax();
            put_edx(work.blue);
            put_eax(0);
            put_al(saved_palette[get_edx()]);
            put_edx(64);
            put_edx(get_edx() - get_eax());
            put_edx(get_edx() * weight());
            work.primary.sample = get_eax();
            put_eax(get_edx() / 8);
            put_eax(get_eax() + work.primary.sample);
            channel_boundary();
            work.mixed = get_al();
            put_eax(768 * level());
            put_edx(work.blue);
            work.primary.row = get_eax();
            put_eax(get_eax() + get_edx());
            put_dl(work.mixed);
            palette_blue_fade[get_eax()] = get_dl();

            put_eax(0);
            put_al(saved_palette[channel]);
            put_edx(get_eax());
            put_edx(-get_edx() * weight());
            work.secondary.sample = get_eax();
            put_eax(get_edx() / 8);
            put_eax(get_eax() + work.secondary.sample);
            channel_boundary();
            channel += work.primary.row;
            palette_blue_fade[channel] = get_al();

            channel = saved_palette[get_esi()];
            put_edx(channel);
            put_eax((-get_edx() * weight()) / 8);
            put_eax(get_eax() + channel);
            put_esi(get_esi() + work.primary.row);
            channel_boundary();
            set_color(color_index() + 1);
            palette_blue_fade[get_esi()] = get_al();
        } while (color_index() < 256);
        set_level(weight());
    } while (weight() < 4);
}
