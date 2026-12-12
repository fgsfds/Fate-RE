/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern unsigned char textfont[], smalltextfont[];
extern void begin_ega_frame(long x, long y, long foreground, long background);
#pragma aux begin_ega_frame = "push esi" "push edi" "push ebp" "sub esp,24h" \
    "push edx" "push ebx" "mov esi,ecx" "mov edx,3ceh" "mov [esp+20h],eax" \
    parm [eax] [edx] [ebx] [ecx] modify exact [esi edx];
extern void write_ega_controller(long value);
#pragma aux write_ega_controller = "out dx,al" parm [eax] modify exact [];
extern long read_ega_controller(void);
#pragma aux read_ega_controller = "mov edx,3cfh" "in al,dx" value [eax] modify exact [eax edx];
extern void select_ega_controller(long index);
#pragma aux select_ega_controller = "mov edx,3ceh" "out dx,al" parm [eax] modify exact [edx];
extern void restore_ega_text_frame(void);
#pragma aux restore_ega_text_frame = "add esp,2ch" modify exact [];
extern void finish_ega_text(void);
#pragma aux finish_ega_text aborts modify exact [];
extern void split_ega_row_check(void);
#pragma aux split_ega_row_check aborts modify exact [];
extern void split_ega_row_start(void);
#pragma aux split_ega_row_start aborts modify exact [];
#pragma aux draw_ega_text modify exact [eax ebx ecx edx esi edi];

extern long ega_font_type(void);
#pragma aux ega_font_type = "xor eax,eax" "mov al,[esp+40h]" value [eax] modify exact [eax];
extern void select_small_ega_font(long, unsigned char *);
#pragma aux select_small_ega_font = "mov [esp + 1ch], ecx" "mov [esp + 0ch], edi" parm [edi] [ecx] modify exact [];
extern void select_regular_ega_font(long, unsigned char *);
#pragma aux select_regular_ega_font = "mov [esp + 1ch], edx" "mov [esp + 0ch], ebx" parm [ebx] [edx] modify exact [];
extern void start_ega_characters(void);
#pragma aux start_ega_characters = "xor ebp, ebp" "mov [esp + 18h], ebp" modify exact [];
extern unsigned char get_ega_character(void);
#pragma aux get_ega_character = "mov eax, [esp + 3ch]" "add eax, [esp + 18h]" "mov dl, [eax]" value [dl] modify exact [eax edx];
/* An aligned glyph reads the byte immediately after the eight-entry table. */
extern const volatile unsigned char engine_data[];
#define EGA_MASK_TABLE_OFFSET 0x14029UL

extern unsigned long begin_ega_glyph(unsigned char character);
#pragma aux begin_ega_glyph = "mov eax, [esp + 20h]" "mov [esp + 28h], dl" parm [dl] value [eax] modify exact [eax];
/* Carry the byte width in EDX and pass the table result to the shared frame code in CH. */
extern unsigned long ega_byte_width(unsigned long width);
#pragma aux ega_byte_width = "" parm [edx] value [edx] modify exact [];
extern unsigned long ega_mask_index(unsigned long remaining_bits);
#pragma aux ega_mask_index = "" parm [edx] value [edx] modify exact [];
extern void keep_ega_mask_base(unsigned char mask_base);
#pragma aux keep_ega_mask_base = "" parm [ch] modify exact [];
extern unsigned long ega_row(void);
#pragma aux ega_row = "mov edx,[esp+4]" "mov ebx,[esp+18h]" value [edx] modify exact [edx ebx];
extern unsigned long row_offset(unsigned long);
#pragma aux row_offset = parm [eax] value [eax] modify exact [];
extern unsigned long character_index(void);
#pragma aux character_index = value [ebx] modify exact [];
extern unsigned long next_index(unsigned long);
#pragma aux next_index = parm [ebx] value [ebx] modify exact [];
extern unsigned long save_index(unsigned long, unsigned long);
#pragma aux save_index = "mov [esp+18h],ebx" parm [ebx] [eax] value [eax] modify exact [];
extern long pixel_x(void);
#pragma aux pixel_x = "mov edx,[esp+20h]" value [edx] modify exact [edx];
extern long byte_x(long);
#pragma aux byte_x = parm [edx] value [edx] modify exact [];
extern void position_ega_glyph(unsigned long);
#pragma aux position_ega_glyph = "mov dh,[esp+20h]" "lea ebx,[eax+0a0000h]" parm [eax] modify exact [ebx edx];
extern unsigned long decrement_mask(unsigned long, long);
#pragma aux decrement_mask = "dec ch" parm [eax] [edx] value [eax] modify exact [ecx];
extern unsigned char ega_glyph_alignment(void);
#pragma aux ega_glyph_alignment = value [dh] modify exact [];
extern short ega_background(void);
#pragma aux ega_background = value [si] modify exact [];
/* Keep the byte-aligned row loop and its short, stack-relative test together. */
extern void draw_aligned_ega_glyph(void);
#pragma aux draw_aligned_ega_glyph = "xor ebp, ebp" "mov ecx, [esp + 1ch]" "jmp check_aligned_row" "aligned_row:" \
    "test si, si" "jl aligned_foreground" "mov eax, 0ffh" "mov edx, 3cfh" \
    "out dx, al" "cmp dword ptr [esp + 0ch], 4h" "jnz aligned_background_write" "mov eax, 7ch" \
    "out dx, al" "aligned_background_write:" "mov edi, ebx" "mov al, [edi]" \
    "movsx eax, si" "mov [edi], al" "aligned_foreground:" "movzx ebp, byte ptr [esp + 28h]" \
    "mov edx, [esp + 14h]" "shl ebp, 3h" "add ebp, edx" "add ebp, ecx" \
    "mov al, [ebp + 00h]" "mov edx, 3cfh" "and eax, 0ffh" "mov edi, [esp + 0ch]" \
    "out dx, al" "cmp edi, 4h" "jnz aligned_foreground_write" "mov al, [ebp + 00h]" \
    "and al, 7ch" "and eax, 0ffh" "out dx, al" "aligned_foreground_write:" \
    "mov edi, ebx" "mov al, [edi]" "movsx eax, word ptr [esp]" "mov ebp, [esp + 14h]" \
    "mov [edi], al" "inc ebp" "add ebx, 50h" "check_aligned_row:" \
    "mov [esp + 14h], ebp" "cmp dword ptr [esp + 14h], 8h" "jl aligned_row" modify exact [eax ebx ecx edx edi];
/* Split-row register bindings. The EGA controller retains its mask until
 * the next port write. Each volatile read primes the hardware latches
 * before the color byte is written, including on the right-hand side. */
extern unsigned char left_mask(void);
#pragma aux left_mask = value [ch] modify exact [];
extern unsigned char *left_byte(void);
#pragma aux left_byte = value [ebx] modify exact [];
extern unsigned char *right_byte(void);
#pragma aux right_byte = value [ebp] modify exact [];
extern volatile unsigned char *ega_destination(unsigned char *);
#pragma aux ega_destination = parm [edi] value [edi] modify exact [edi];
extern long data_port(long);
#pragma aux data_port = parm [edx] value [edx] modify exact [];
extern void output_mask(long, long);
#pragma aux output_mask = "out dx,al" parm [edx] [eax] modify exact [];
extern void prime_latch(unsigned char);
#pragma aux prime_latch = parm [al] modify exact [];
extern long ega_accumulator(long);
#pragma aux ega_accumulator = parm [eax] value [eax] modify exact [];
extern void keep_accumulator(long);
#pragma aux keep_accumulator = parm [eax] modify exact [];
extern void set_mask_byte(unsigned char);
#pragma aux set_mask_byte = parm [al] modify exact [al];
extern long current_accumulator(void);
#pragma aux current_accumulator = value [eax] modify exact [];

/* Row-local alignment and scratch values live in the original stack frame. */
extern long split_pixel_x(void);
#pragma aux split_pixel_x = "mov eax, [esp + 20h]" value [eax] modify exact [eax];
extern unsigned char save_split_bits(long);
#pragma aux save_split_bits = "mov [esp + 8h], eax" "mov cl, [esp + 8h]" parm [eax] value [cl] modify exact [cl];
extern long remaining_split_bits(long);
#pragma aux remaining_split_bits = "sub eax, [esp + 8h]" parm [eax] value [eax] modify exact [eax];
extern unsigned char shift_bits(unsigned char);
#pragma aux shift_bits = parm [cl] value [cl] modify exact [cl];
extern long current_edx(void);
#pragma aux current_edx = value [edx] modify exact [];

/* Keep the variable shifts in CL so the live mask in CH survives. */
extern long start_left_mask(long, unsigned char);
#pragma aux start_left_mask = "mov edx,3cfh" "sar eax,cl" "mov edi,ebx" parm [eax] [cl] value [eax] modify exact [eax edx edi];
extern long right_mask(long, unsigned char);
#pragma aux right_mask = "shl eax,cl" parm [eax] [cl] value [eax] modify exact [eax];
extern volatile unsigned char *current_pixel(void);
#pragma aux current_pixel = value [edi] modify exact [];

extern unsigned char glyph_bits(void);
#pragma aux glyph_bits = value [dl] modify exact [];
extern unsigned char glyph_alignment(void);
#pragma aux glyph_alignment = value [al] modify exact [];
extern unsigned char narrow_glyph(unsigned char);
#pragma aux narrow_glyph = parm [ah] value [ah] modify exact [ah];
extern long expanded_glyph(long);
#pragma aux expanded_glyph = parm [edx] value [edx] modify exact [edx];
extern long save_glyph(long);
#pragma aux save_glyph = "mov [esp + 10h], edx" parm [edx] value [edx] modify exact [edx];
extern long load_glyph(void);
#pragma aux load_glyph = "mov eax, [esp + 10h]" value [eax] modify exact [eax];
extern unsigned char right_shift(void);
#pragma aux right_shift = "mov cl, [esp + 24h]" value [cl] modify exact [cl];
extern long foreground_color(void);
#pragma aux foreground_color = "movsx eax, word ptr [esp]" value [eax] modify exact [eax];
extern long next_glyph_row(void);
#pragma aux next_glyph_row = "mov edi, [esp + 14h]" value [edi] modify exact [edi];
extern void carry_row(long);
#pragma aux carry_row = parm [edi] modify exact [edi];
extern void carry_column(unsigned char *);
#pragma aux carry_column = parm [ebx] modify exact [ebx];

extern long raw_glyph(void);
#pragma aux raw_glyph = value [edx] modify exact [];
extern long save_wide_glyph(long);
#pragma aux save_wide_glyph = "mov [esp + 8h], edx" parm [edx] value [edx] modify exact [edx];
extern long load_wide_glyph(void);
#pragma aux load_wide_glyph = "mov edx, [esp + 8h]" value [edx] modify exact [edx];
extern void set_edx(long);
#pragma aux set_edx = parm [edx] modify exact [edx];
extern volatile unsigned char *prepare_wide_pixel(void);
#pragma aux prepare_wide_pixel = "mov edi,ebx" "mov dl,ch" value [edi] modify exact [edi dl];
extern long shift_glyph(long, unsigned char);
#pragma aux shift_glyph = "sar eax,cl" parm [eax] [cl] value [eax] modify exact [eax];
extern long shift_wide_glyph(long, unsigned char);
#pragma aux shift_wide_glyph = "shl edx,cl" parm [edx] [cl] value [edx] modify exact [edx];

/* The split path writes each scanline across two adjacent EGA bytes. */
extern void setup_split_ega_glyph(void);
#pragma aux setup_split_ega_glyph = "xor edi,edi" "jmp split_ega_row_check" modify exact [edi];
extern long prepare_split_ega_background(void);
#pragma aux prepare_split_ega_background = "mov edx, [esp + 0ch]" "lea ebp, [ebx + 1h]" value [edx] modify exact [edx];
extern void load_glyph_character(void);
#pragma aux load_glyph_character = "mov al,[esp+28h]" "mov ebp,[esp+14h]" modify exact [al];
extern long row_number(void);
#pragma aux row_number = value [ebp] modify exact [];
extern unsigned char *row_font(void);
#pragma aux row_font = "mov edx,[esp+1ch]" value [edx] modify exact [edx];
extern void keep_row_bits(unsigned char);
#pragma aux keep_row_bits = parm [dl] modify exact [dl];
extern long load_split_position(void);
#pragma aux load_split_position = "mov eax,[esp+20h]" "mov edi,8" value [eax] modify exact [eax edi];
extern long bits_per_byte(void);
#pragma aux bits_per_byte = value [edi] modify exact [];
extern long save_right_shift(long);
#pragma aux save_right_shift = "mov [esp+24h],edi" "mov edi,[esp+0ch]" "lea ebp,[ebx+1]" parm [edi] value [edi] modify exact [edi];
extern void check_split_ega_row(void);
#pragma aux check_split_ega_row = "mov [esp+14h],edi" "cmp dword ptr [esp+14h],8" "jl split_ega_row_start" modify exact [];
extern void advance_ega_character(void);
#pragma aux advance_ega_character = "mov eax, [esp + 0ch]" "add [esp + 20h], eax" modify exact [eax];

void draw_ega_text(long x, long y, long foreground, long background,
                   const char *text, int small_font)
{
    unsigned char character;
    long glyph_width;
    unsigned long glyph_x, byte_width, mask_index;

    /* Switch the controller to write mode 2 until the text ends. */
    begin_ega_frame(x, y, foreground, background);
    write_ega_controller(5);
    write_ega_controller((read_ega_controller() & 0xfc) + 2);
    select_ega_controller(8);
    if (ega_font_type() == 1)
        select_small_ega_font(4, smalltextfont);
    else
        select_regular_ega_font(8, textfont);
    start_ega_characters();

next_character:
    character = get_ega_character();
    if (!character)
        goto done;
    glyph_x = begin_ega_glyph(character);
    byte_width = ega_byte_width(8);
    mask_index = ega_mask_index(byte_width - (glyph_x & 7UL));
    keep_ega_mask_base(engine_data[EGA_MASK_TABLE_OFFSET + mask_index]);
    {
        unsigned long y_pos, offset, index;
        long column;

        /* Each EGA scanline occupies 80 bytes per plane. */
        y_pos = ega_row();
        offset = row_offset(y_pos);
        index = next_index(character_index() + 1);
        offset = row_offset(offset << 2);
        offset = save_index(index, offset);
        offset = row_offset(offset + y_pos);
        column = pixel_x();
        offset = row_offset(offset << 4);
        column = byte_x(column >> 3);
        offset = decrement_mask(offset, column);
        position_ega_glyph(offset + column);
    }
    if (ega_glyph_alignment() & 7)
        goto split;
    draw_aligned_ega_glyph();
    goto advance;

split:
    setup_split_ega_glyph();
    if (ega_background() >= 0) {
        if (prepare_split_ega_background() == 8) {
            long port;
            volatile unsigned char *pixel;

            /* Full-width glyphs use complementary masks for the two bytes. */
            keep_accumulator(0);
            port = data_port(0x3cf);
            set_mask_byte(left_mask());
            pixel = ega_destination(left_byte());
            output_mask(port, current_accumulator());
            prime_latch(*pixel);
            *pixel = (unsigned char)ega_accumulator(ega_background());
            keep_accumulator(~(long)left_mask());
        } else {
            long mask, port;
            unsigned char count;
            volatile unsigned char *pixel;

            /* Small glyphs occupy the middle five bits of each font row. */
            count = save_split_bits(split_pixel_x() & 7);
            mask = start_left_mask(0x7c, count);
            port = current_edx();
            pixel = current_pixel();
            output_mask(port, mask);
            prime_latch(*pixel);
            *pixel = (unsigned char)ega_accumulator(ega_background());
            count = shift_bits((unsigned char)remaining_split_bits(8));
            mask = ega_accumulator(0x7c);
            keep_accumulator(right_mask(mask, count));
        }
        {
            volatile unsigned char *pixel = ega_destination(right_byte());
            output_mask(current_edx(), current_accumulator());
            prime_latch(*pixel);
            *pixel = (unsigned char)ega_accumulator(ega_background());
        }
    }
    /* Split the font row at the same boundary as the background. */
    {
        long offset, count;
        unsigned char *font;

        keep_accumulator(0);
        load_glyph_character();
        offset = ega_accumulator(current_accumulator() << 3);
        font = row_font();
        offset = ega_accumulator(offset + row_number());
        offset = ega_accumulator(offset + (long)font);
        keep_row_bits(*(unsigned char *)offset);
        offset = load_split_position();
        count = bits_per_byte();
        offset = ega_accumulator(offset & 7);
        glyph_width = save_right_shift(count - offset);
    }
    if (glyph_width == 8) {
        long bits, mask, color;
        unsigned char count;
        volatile unsigned char *pixel;

        bits = expanded_glyph(raw_glyph() & 255);
        count = shift_bits(glyph_alignment());
        bits = save_wide_glyph(bits);
        keep_accumulator(bits);
        set_edx(0);
        pixel = prepare_wide_pixel();
        bits = shift_glyph(current_accumulator(), count);
        mask = save_glyph(current_edx());
        keep_accumulator(bits & mask);
        set_edx(0x3cf);
        count = right_shift();
        output_mask(current_edx(), current_accumulator());
        prime_latch(*pixel);
        color = foreground_color();
        bits = load_wide_glyph();
        *pixel = (unsigned char)color;
        keep_accumulator(load_glyph());
        bits = shift_wide_glyph(bits, count);
        keep_accumulator(~current_accumulator() & bits);
        set_edx(0x3cf);
    } else {
        unsigned char count, bits;
        long mask, color;
        volatile unsigned char *pixel;

        bits = narrow_glyph(glyph_bits());
        bits = narrow_glyph(bits & 0x7c);
        mask = expanded_glyph(bits);
        count = shift_bits(glyph_alignment());
        mask = save_glyph(mask);
        mask = start_left_mask(mask, count);
        pixel = current_pixel();
        output_mask(current_edx(), mask);
        prime_latch(*pixel);
        color = foreground_color();
        count = right_shift();
        *pixel = (unsigned char)color;
        keep_accumulator(right_mask(load_glyph(), count));
    }
    {
        volatile unsigned char *pixel = ega_destination(right_byte());
        output_mask(current_edx(), current_accumulator());
        prime_latch(*pixel);
        *pixel = (unsigned char)foreground_color();
        carry_row(next_glyph_row() + 1);
        carry_column(left_byte() + 80);
    }
    check_split_ega_row();

advance:
    advance_ega_character();
    goto next_character;

done:
    select_ega_controller(5);
    write_ega_controller(read_ega_controller() & 0xfc);
    restore_ega_text_frame();
    finish_ega_text();
}
