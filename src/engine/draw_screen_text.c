/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern unsigned char chainstat, textfont[], smalltextfont[], pow2char[];
extern long chainplace, draw_page_address, ylookup[], pow2long[];

/* Preserve the coordinates and colors in the frame used by the shared return. */
extern void begin_screen_text(long x, long y, long foreground, long background);
#pragma aux begin_screen_text = "push esi" "push edi" "push ebp" "sub esp,18h" \
    "push edx" "push ebx" "push ecx" "mov [esp+20h],eax" \
    parm [eax] [edx] [ebx] [ecx] modify exact [];
extern void select_screen_text_font(void);
#pragma aux select_screen_text_font = "cmp byte ptr [esp+38h],0" "jz large_font" \
    "mov ecx,offset smalltextfont" "mov esi,4" "mov [esp+14h],ecx" "mov [esp+1ch],esi" "jmp font_ready" \
    "large_font:" "mov edx,offset textfont" "mov ebx,8" "mov [esp+14h],edx" "mov [esp+1ch],ebx" "font_ready:" \
    modify exact [ebx ecx edx esi];
extern void begin_planar_text(long port, long index);
#pragma aux begin_planar_text = "xor ebp,ebp" "out dx,al" "mov [esp+18h],ebp" parm [edx] [eax] modify exact [];
extern unsigned char next_planar_character(void);
#pragma aux next_planar_character = "mov eax,[esp+34h]" "add eax,[esp+18h]" "mov bl,[eax]" \
    value [bl] modify exact [eax ebx];
extern long planar_glyph_y(unsigned char);
#pragma aux planar_glyph_y = "mov ebp,[esp+14h]" "mov edi,[esp+8]" "mov esi,7" parm [al] value [edi] modify exact [eax edi esi];
extern long select_planar_glyph(long offset, long scanline);
#pragma aux select_planar_glyph = "add ebp,eax" parm [eax] [edi] value [edi] modify exact [];
extern void begin_glyph_columns(void);
#pragma aux begin_glyph_columns = "mov ebx,[esp+1ch]" modify exact [ebx];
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
extern void load_text_cursor(void);
#pragma aux load_text_cursor = "mov eax,[esp+1ch]" "mov ecx,[esp+20h]" "mov esi,[esp+18h]" modify exact [eax ecx esi];
extern void save_text_cursor(long x, long index);
#pragma aux save_text_cursor = "mov [esp+20h],ecx" "mov [esp+18h],esi" parm [ecx] [esi] modify exact [];
#define ADVANCE_CHARACTER() do { \
    long next_x, index; \
    load_text_cursor(); \
    next_x = put_ecx(get_ecx() + get_eax()); \
    index = put_esi(get_esi() + 1); \
    save_text_cursor(next_x, index); \
} while (0)
#define PRECEDING_ROW() do { \
    long stride = put_eax(ylookup[1]); \
    put_esi(get_esi() - 1); \
    put_edi(get_edi() - stride); \
} while (0)

extern long planar_font_shift(void);
#pragma aux planar_font_shift = "xor eax,eax" "mov ecx,7" "mov al,[esp+38h]" value [eax] modify exact [eax ecx];
/* The planar path saves the column mask and the glyph row separately.
 * Linear mode keeps them in CL and DL until the shared pixel test. */
extern void clear_plane_bit(long);
#pragma aux clear_plane_bit = "xor edx,edx" parm [ecx] modify exact [edx];
extern void clear_linear_bit(long);
#pragma aux clear_linear_bit = "xor ecx,ecx" "xor edx,edx" parm [eax] modify exact [ecx edx];
extern void save_plane_bit(long);
#pragma aux save_plane_bit = "mov [esp+10h],edx" parm [edx] modify exact [];
extern long planar_pixel_origin(long);
#pragma aux planar_pixel_origin = "mov [esp+0ch],edx" "mov edx,[esp+20h]" parm [edx] value [edx] modify exact [edx];
extern void select_screen_byte(long offset);
#pragma aux select_screen_byte = "lea ecx,[edi+eax*1]" parm [eax] modify exact [ecx];
extern void planar_row_bits(void);
#pragma aux planar_row_bits = "mov edx,[esp+0ch]" modify exact [edx];
/* Select the VGA plane before writing an opaque or foreground pixel. */
extern void plot_planar_text_pixel(void);
#pragma aux plot_planar_text_pixel = "test [esp+10h],edx" "jz planar_background" \
    "mov edx,3c5h" "mov eax,[eax+pow2long]" "out dx,al" "mov al,[esp+4]" "jmp planar_write" \
    "planar_background:" "cmp word ptr [esp],0" "jl planar_skip" \
    "mov edx,3c5h" "mov eax,[eax+pow2long]" "out dx,al" "mov al,[esp]" \
    "planar_write:" "mov [ecx],al" "planar_skip:" modify exact [eax edx];

extern void begin_linear_text(void);
#pragma aux begin_linear_text = "xor edi,edi" "mov [esp+18h],edi" modify exact [edi];
extern unsigned char next_linear_character(void);
#pragma aux next_linear_character = "mov eax,[esp+34h]" "add eax,[esp+18h]" "mov dh,[eax]" \
    value [dh] modify exact [eax edx];
extern unsigned char current_character(void);
#pragma aux current_character = value [dh] modify exact [];
extern long linear_glyph_x(unsigned char);
#pragma aux linear_glyph_x = "mov ebp,[esp+14h]" "mov ebx,[esp+20h]" parm [al] value [ebx] modify exact [eax ebx];
extern long linear_font_shift(long glyph, long shift);
#pragma aux linear_font_shift = "mov dl,[esp+38h]" "add ebp,eax" parm [eax] [edx] value [edx] modify exact [edx];
extern long linear_glyph_y(void);
#pragma aux linear_glyph_y = "mov eax,[esp+8]" value [eax] modify exact [eax];
extern void begin_linear_rows(long address);
#pragma aux begin_linear_rows = "mov esi,7" parm [edx] modify exact [esi];
extern long linear_pixel_shift(void);
#pragma aux linear_pixel_shift = "xor eax,eax" "mov edx,7" "mov al,[esp+38h]" value [eax] modify exact [eax edx];
extern void set_mask_bit(unsigned char);
#pragma aux set_mask_bit = parm [cl] modify exact [cl];
extern void set_row_bits(unsigned char);
#pragma aux set_row_bits = parm [dl] modify exact [dl];
extern unsigned char *active_glyph(void);
#pragma aux active_glyph = value [ebp] modify exact [];
extern void select_linear_pixel(void);
#pragma aux select_linear_pixel = "lea eax,[edi+ebx*1]" modify exact [eax];
/* Foreground and opaque background share a single byte store. */
extern void plot_linear_text_pixel(void);
#pragma aux plot_linear_text_pixel = "test edx,ecx" "jz linear_background" \
    "mov dl,[esp+4]" "jmp linear_write" "linear_background:" "cmp word ptr [esp],0" \
    "jl linear_skip" "mov dl,[esp]" "linear_write:" "mov [eax],dl" "linear_skip:" modify exact [edx];
extern void drop_text_frame(void);
#pragma aux drop_text_frame = "add esp,24h" modify exact [];
extern void finish_screen_text(void);
#pragma aux finish_screen_text aborts modify exact [];
#pragma aux draw_screen_text modify exact [eax ebx ecx edx esi edi];

void draw_screen_text(long x, long y, long foreground, long background,
                      const char *text, int small_font)
{
    begin_screen_text(x, y, foreground, background);
    select_screen_text_font();

    if (!chainstat)
        goto linear;
    /* Select the VGA sequencer map mask register for planar writes. */
    begin_planar_text(0x3c4, 2);
    goto check_planar_character;
    do {
        {
            long row = planar_glyph_y((unsigned char)get_ebx());
            long glyph, base, scanline;

            glyph = put_eax(get_eax() & 255);
            base = put_ebx(chainplace);
            glyph = put_eax(glyph << 3);
            scanline = put_edi(ylookup[row + 7]);
            scanline = select_planar_glyph(glyph, scanline);
            put_edi(scanline + base);
        }
        goto check_planar_row;
        do {
            begin_glyph_columns();
            goto check_planar_column;
            do {
                {
                    long shift = planar_font_shift();
                    long bit, pixel, offset, plane;

                    bit = put_ecx(get_ecx() - shift);
                    bit = put_ecx(bit - get_ebx());
                    clear_plane_bit(bit);
                    set_row_bits(pow2char[bit]);
                    save_plane_bit(get_edx());
                    put_edx(0);
                    set_row_bits(active_glyph()[get_esi()]);
                    pixel = planar_pixel_origin(get_edx());
                    pixel = put_edx(pixel + get_ebx());
                    pixel = put_edx(pixel - shift);
                    offset = put_eax(pixel);
                    offset = put_eax(offset >> 2);
                    plane = put_edx(pixel & 3);
                    select_screen_byte(offset);
                    put_eax(plane);
                    planar_row_bits();
                    put_eax(get_eax() << 2);
                }
                plot_planar_text_pixel();
check_planar_column:;
            } while (put_ebx(get_ebx() - 1) >= 0);
            PRECEDING_ROW();
check_planar_row:;
        } while (get_esi() >= 0);
        ADVANCE_CHARACTER();
check_planar_character:;
    } while (next_planar_character());
    goto done;

linear:
    begin_linear_text();
    goto check_linear_character;
    do {
        {
            long column = linear_glyph_x(current_character());
            long glyph, shift, row, base;

            glyph = put_eax(get_eax() & 255);
            shift = put_edx(0);
            glyph = put_eax(glyph << 3);
            shift = linear_font_shift(glyph, shift);
            put_ebx(column - shift);
            row = linear_glyph_y();
            column = put_edx(get_ebx());
            row = put_ebx(ylookup[row + 7]);
            base = put_edi(draw_page_address);
            column = put_edx(column + row);
            begin_linear_rows(column);
            put_edi(base + get_edx());
        }
        goto check_linear_row;
        do {
            begin_glyph_columns();
            goto check_linear_column;
            do {
                {
                    long shift = linear_pixel_shift();
                    long bit = put_edx(get_edx() - shift);
                    bit = put_eax(bit);
                    bit = put_eax(bit - get_ebx());
                    clear_linear_bit(bit);
                    set_mask_bit(pow2char[bit]);
                    set_row_bits(active_glyph()[get_esi()]);
                    select_linear_pixel();
                }
                plot_linear_text_pixel();
check_linear_column:;
            } while (put_ebx(get_ebx() - 1) >= 0);
            PRECEDING_ROW();
check_linear_row:;
        } while (get_esi() >= 0);
        ADVANCE_CHARACTER();
check_linear_character:;
    } while (next_linear_character());
done:
    drop_text_frame();
    finish_screen_text();
}
