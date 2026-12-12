/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

/* The frame starts at ESP after begin_screen_text. The two stack
 * arguments follow the saved registers and return address. */
struct screen_frame {
    short background, padding;
    long foreground, y;
    long bits, mask;
    unsigned char *font;
    long index, width, x;
    long saved_registers[3], return_address;
    const unsigned char *text;
    unsigned char small_font;
};

extern unsigned char chainstat, textfont[], smalltextfont[], pow2char[];
extern long chainplace, draw_page_address, ylookup[], pow2long[];

/* Preserve the coordinates and colors in the frame used by the shared return. */
extern void begin_screen_text(long x, long y, long foreground, long background);
#pragma aux begin_screen_text = "push esi" "push edi" "push ebp" "sub esp,18h" \
    "push edx" "push ebx" "push ecx" \
    parm [eax] [edx] [ebx] [ecx] modify exact [];
extern void begin_planar_text(long port, long index);
#pragma aux begin_planar_text = "xor ebp,ebp" "out dx,al" parm [edx] [eax] modify exact [];
extern long select_planar_glyph(long offset, long scanline);
#pragma aux select_planar_glyph = "add ebp,eax" parm [eax] [edi] value [edi] modify exact [];
extern const unsigned char *text_cursor(const unsigned char *);
#pragma aux text_cursor = parm [eax] value [eax] modify exact [eax];
extern unsigned char planar_character(unsigned char);
#pragma aux planar_character = parm [bl] value [bl] modify exact [bl];
extern unsigned char linear_character(unsigned char);
#pragma aux linear_character = parm [dh] value [dh] modify exact [dh];
/* These bindings end the previous register lifetimes before the
 * mask bytes are cleared or the linear row counter is initialized. */
extern void column_bit(long);
#pragma aux column_bit = parm [ecx] modify exact [edx];
extern void linear_bit(long);
#pragma aux linear_bit = parm [eax] modify exact [ecx edx];
extern void row_origin(long);
#pragma aux row_origin = parm [edx] modify exact [esi];
extern long initial_index(void);
#pragma aux initial_index = value [ebp] modify exact [];
extern void load_font(unsigned char character);
#pragma aux load_font = "mov ebp,[esp+14h]" parm [al] modify exact [eax];
extern void add_glyph_offset(long);
#pragma aux add_glyph_offset = "add ebp,eax" parm [eax] modify exact [];
extern long get_eax(void);
#pragma aux get_eax = value [eax] modify exact [];
extern long put_eax(long);
#pragma aux put_eax = parm [eax] value [eax] modify exact [];
extern long get_ebx(void);
#pragma aux get_ebx = value [ebx] modify exact [];
extern long put_ebx(long);
#pragma aux put_ebx = parm [ebx] value [ebx] modify exact [];
extern long get_ecx(void);
#pragma aux get_ecx = value [ecx] modify exact [];
extern long put_ecx(long);
#pragma aux put_ecx = parm [ecx] value [ecx] modify exact [];
extern long get_edx(void);
#pragma aux get_edx = value [edx] modify exact [];
extern long put_edx(long);
#pragma aux put_edx = parm [edx] value [edx] modify exact [];
extern long get_edi(void);
#pragma aux get_edi = value [edi] modify exact [];
extern long put_edi(long);
#pragma aux put_edi = parm [edi] value [edi] modify exact [];
extern long get_esi(void);
#pragma aux get_esi = value [esi] modify exact [];
extern long put_esi(long);
#pragma aux put_esi = parm [esi] value [esi] modify exact [];
#define ADVANCE_CHARACTER() do { \
    long next_x, index; \
    put_eax(frame.width); \
    put_ecx(frame.x); \
    put_esi(frame.index); \
    next_x = put_ecx(get_ecx() + get_eax()); \
    index = put_esi(get_esi() + 1); \
    frame.x = next_x; \
    frame.index = index; \
} while (0)
#define PRECEDING_ROW() do { \
    long stride = put_eax(ylookup[1]); \
    put_esi(get_esi() - 1); \
    put_edi(get_edi() - stride); \
} while (0)

/* The plane mask is indexed by byte offset into pow2long. */
extern void select_plane(long port, long mask);
#pragma aux select_plane = "out dx,al" parm [edx] [eax] modify exact [];
extern unsigned char bind_al(unsigned char);
#pragma aux bind_al = parm [al] value [al] modify exact [al];
extern unsigned char bind_dl(unsigned char);
#pragma aux bind_dl = parm [dl] value [dl] modify exact [dl];

extern unsigned char current_character(void);
#pragma aux current_character = value [dh] modify exact [];
extern void set_mask_bit(unsigned char);
#pragma aux set_mask_bit = parm [cl] modify exact [cl];
extern void set_row_bits(unsigned char);
#pragma aux set_row_bits = parm [dl] modify exact [dl];
extern unsigned char *active_glyph(void);
#pragma aux active_glyph = value [ebp] modify exact [];
extern void drop_text_frame(void);
#pragma aux drop_text_frame = "add esp,24h" modify exact [];
extern void finish_screen_text(void);
#pragma aux finish_screen_text aborts modify exact [];
#pragma aux draw_screen_text parm caller [eax] [edx] [ebx] [ecx] aborts modify exact [eax ebx ecx edx esi edi];

void draw_screen_text(long x, long y, long foreground, long background,
                      volatile struct screen_frame frame)
{
    begin_screen_text(x, y, foreground, background);
    frame.x = get_eax();
    if (frame.small_font) {
        long font = put_ecx((long)smalltextfont);
        long width = put_esi(4);
        frame.font = (unsigned char *)font;
        frame.width = width;
    } else {
        long font = put_edx((long)textfont);
        long width = put_ebx(8);
        frame.font = (unsigned char *)font;
        frame.width = width;
    }

    if (!chainstat)
        goto linear;
    /* Select the VGA sequencer map mask register for planar writes. */
    begin_planar_text(0x3c4, 2);
    frame.index = initial_index();
    goto check_planar_character;
    do {
        {
            long row;
            long glyph, base, scanline;

            load_font((unsigned char)get_ebx());
            row = put_edi(frame.y);
            put_esi(7);

            glyph = put_eax(get_eax() & 255);
            base = put_ebx(chainplace);
            glyph = put_eax(glyph << 3);
            scanline = put_edi(ylookup[row + 7]);
            scanline = select_planar_glyph(glyph, scanline);
            put_edi(scanline + base);
        }
        goto check_planar_row;
        do {
            put_ebx(frame.width);
            goto check_planar_column;
            do {
                {
                    long shift;
                    long bit, pixel, offset, plane;

                    put_eax(0);
                    put_ecx(7);
                    bind_al(frame.small_font);
                    shift = get_eax();
                    bit = put_ecx(get_ecx() - shift);
                    bit = put_ecx(bit - get_ebx());
                    column_bit(bit);
                    put_edx(0);
                    set_row_bits(pow2char[bit]);
                    frame.mask = get_edx();
                    put_edx(0);
                    set_row_bits(active_glyph()[get_esi()]);
                    frame.bits = get_edx();
                    pixel = put_edx(frame.x);
                    pixel = put_edx(pixel + get_ebx());
                    pixel = put_edx(pixel - shift);
                    offset = put_eax(pixel);
                    offset = put_eax(offset >> 2);
                    plane = put_edx(pixel & 3);
                    put_ecx(get_edi() + get_eax());
                    put_eax(plane);
                    put_edx(frame.bits);
                    put_eax(get_eax() << 2);
                }
                {
                    unsigned char color;
                    if (frame.mask & get_edx()) {
                        long port = put_edx(0x3c5);
                        select_plane(port, *(long *)((char *)pow2long + get_eax()));
                        color = bind_al((unsigned char)frame.foreground);
                    } else {
                        long port;
                        if (frame.background < 0)
                            goto check_planar_column;
                        port = put_edx(0x3c5);
                        select_plane(port, *(long *)((char *)pow2long + get_eax()));
                        color = bind_al((unsigned char)frame.background);
                    }
                    *(unsigned char *)get_ecx() = color;
                }
check_planar_column:;
            } while (put_ebx(get_ebx() - 1) >= 0);
            PRECEDING_ROW();
check_planar_row:;
        } while (get_esi() >= 0);
        ADVANCE_CHARACTER();
check_planar_character:;
    } while (planar_character(*text_cursor(frame.text + frame.index)));
    goto done;

linear:
    frame.index = put_edi(0);
    goto check_linear_character;
    do {
        {
            long column;
            long glyph, shift, row, base;

            load_font(current_character());
            column = put_ebx(frame.x);

            glyph = put_eax(get_eax() & 255);
            put_edx(0);
            glyph = put_eax(glyph << 3);
            set_row_bits(frame.small_font);
            add_glyph_offset(glyph);
            shift = get_edx();
            put_ebx(column - shift);
            row = put_eax(frame.y);
            column = put_edx(get_ebx());
            row = put_ebx(ylookup[row + 7]);
            base = put_edi(draw_page_address);
            column = put_edx(column + row);
            row_origin(column);
            put_esi(7);
            put_edi(base + get_edx());
        }
        goto check_linear_row;
        do {
            put_ebx(frame.width);
            goto check_linear_column;
            do {
                {
                    long shift;
                    long bit;

                    put_eax(0);
                    put_edx(7);
                    bind_al(frame.small_font);
                    shift = get_eax();
                    bit = put_edx(get_edx() - shift);
                    bit = put_eax(bit);
                    bit = put_eax(bit - get_ebx());
                    linear_bit(bit);
                    put_ecx(0);
                    put_edx(0);
                    set_mask_bit(pow2char[bit]);
                    set_row_bits(active_glyph()[get_esi()]);
                    put_eax(get_edi() + get_ebx());
                }
                {
                    unsigned char color;
                    if (get_edx() & get_ecx())
                        color = bind_dl((unsigned char)frame.foreground);
                    else {
                        if (frame.background < 0)
                            goto check_linear_column;
                        color = bind_dl((unsigned char)frame.background);
                    }
                    *(unsigned char *)get_eax() = color;
                }
check_linear_column:;
            } while (put_ebx(get_ebx() - 1) >= 0);
            PRECEDING_ROW();
check_linear_row:;
        } while (get_esi() >= 0);
        ADVANCE_CHARACTER();
check_linear_character:;
    } while (linear_character(*text_cursor(frame.text + frame.index)));
done:
    drop_text_frame();
    finish_screen_text();
}
