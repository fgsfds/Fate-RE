/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

/* The frame starts at ESP after begin_ega_frame. The two stack
 * arguments follow the saved registers and return address. */
struct ega_frame {
    short foreground, padding;
    unsigned long y;
    long scratch, width, mask, row;
    unsigned long index;
    unsigned char *font;
    long x, shift;
    unsigned char character;
    unsigned char reserved[3];
    long saved_registers[3], return_address;
    const unsigned char *text;
    unsigned char small_font;
};

extern unsigned char textfont[], smalltextfont[];
extern unsigned char *bind_font_ecx(unsigned char *);
#pragma aux bind_font_ecx = parm [ecx] value [ecx] modify exact [ecx];
extern unsigned char *bind_font_edx(unsigned char *);
#pragma aux bind_font_edx = parm [edx] value [edx] modify exact [edx];
extern long bind_edi(long);
#pragma aux bind_edi = parm [edi] value [edi] modify exact [edi];
extern void clear_row(void);
#pragma aux clear_row = "xor ebp,ebp" modify exact [];
extern void read_row(void);
#pragma aux read_row = "mov ebp,[esp+14h]" modify exact [];
extern void prepare_right_byte(void);
#pragma aux prepare_right_byte = "lea ebp,[ebx+1]" modify exact [];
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
#pragma aux draw_ega_text parm caller [eax] [edx] [ebx] [ecx] aborts modify exact [eax ebx ecx edx esi edi];

/* An aligned glyph reads the byte immediately after the eight-entry table. */
extern const volatile unsigned char engine_data[];
#define EGA_MASK_TABLE_OFFSET 0x14029UL

/* Carry the byte width in EDX and pass the table result to the shared frame code in CH. */
extern const unsigned char *text_cursor(const unsigned char *);
#pragma aux text_cursor = parm [eax] value [eax] modify exact [eax];
extern unsigned char bind_character(unsigned char);
#pragma aux bind_character = parm [dl] value [dl] modify exact [dl];
extern unsigned long bind_edx(unsigned long width);
#pragma aux bind_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long ega_mask_index(unsigned long remaining_bits);
#pragma aux ega_mask_index = "" parm [edx] value [edx] modify exact [];
extern void keep_ega_mask_base(unsigned char mask_base);
#pragma aux keep_ega_mask_base = "" parm [ch] modify exact [];
extern unsigned long row_offset(unsigned long);
#pragma aux row_offset = parm [eax] value [eax] modify exact [];
extern unsigned long character_index(void);
#pragma aux character_index = value [ebx] modify exact [];
extern unsigned long bind_ebx(unsigned long);
#pragma aux bind_ebx = parm [ebx] value [ebx] modify exact [];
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
/* EBP holds the glyph address until the row counter is reloaded. */
extern unsigned char *glyph_pointer(void);
#pragma aux glyph_pointer = value [ebp] modify exact [];
extern void glyph_address(void);
#pragma aux glyph_address = "movzx ebp,byte ptr [esp+28h]" modify exact [];
extern void select_glyph_row(long, unsigned char *);
#pragma aux select_glyph_row = "shl ebp,3" "add ebp,edx" "add ebp,ecx" parm [edx] [ecx] modify exact [];
extern long background_value(void);
#pragma aux background_value = value [esi] modify exact [];
extern void keep_background(long);
#pragma aux keep_background = parm [esi] modify exact [];
extern void step_row(void);
#pragma aux step_row = "inc ebp" modify exact [];
extern unsigned char *aligned_font(void);
#pragma aux aligned_font = value [ecx] modify exact [];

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
extern void carry_row(long);
#pragma aux carry_row = parm [edi] modify exact [edi];
extern void carry_column(unsigned char *);
#pragma aux carry_column = parm [ebx] modify exact [ebx];

extern long raw_glyph(void);
#pragma aux raw_glyph = value [edx] modify exact [];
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
extern long row_number(void);
#pragma aux row_number = value [ebp] modify exact [];
extern void keep_row_bits(unsigned char);
#pragma aux keep_row_bits = parm [dl] modify exact [dl];
extern long current_edi(void);
#pragma aux current_edi = value [edi] modify exact [];

void draw_ega_text(long x, long y, long foreground, long background,
                   volatile struct ega_frame frame)
{
    unsigned char character;
    long glyph_width, saved_background;
    unsigned long glyph_x, byte_width, mask_index;

    /* Switch the controller to write mode 2 until the text ends. */
    begin_ega_frame(x, y, foreground, background);
    write_ega_controller(5);
    write_ega_controller((read_ega_controller() & 0xfc) + 2);
    select_ega_controller(8);
    if (ega_accumulator(frame.small_font) == 1) {
        unsigned char *font = bind_font_ecx(smalltextfont);
        long width = bind_edi(4);
        frame.font = font;
        frame.width = width;
    } else {
        unsigned char *font = bind_font_edx(textfont);
        long width = bind_ebx(8);
        frame.font = font;
        frame.width = width;
    }
    clear_row();
    frame.index = row_number();

next_character:
    character = bind_character(*text_cursor(frame.text + frame.index));
    if (!character)
        goto done;
    glyph_x = row_offset(frame.x);
    frame.character = character;
    byte_width = bind_edx(8);
    mask_index = ega_mask_index(byte_width - (glyph_x & 7UL));
    keep_ega_mask_base(engine_data[EGA_MASK_TABLE_OFFSET + mask_index]);
    {
        unsigned long y_pos, offset, index;
        long column;

        /* Each EGA scanline occupies 80 bytes per plane. */
        y_pos = bind_edx(frame.y);
        bind_ebx(frame.index);
        offset = row_offset(y_pos);
        index = bind_ebx(character_index() + 1);
        offset = row_offset(offset << 2);
        frame.index = index;
        offset = row_offset(offset + y_pos);
        column = byte_x(frame.x);
        offset = row_offset(offset << 4);
        column = byte_x(column >> 3);
        offset = decrement_mask(offset, column);
        position_ega_glyph(offset + column);
    }
    if (ega_glyph_alignment() & 7)
        goto split;
    clear_row();
    bind_font_ecx(frame.font);
    goto check_aligned_row;
aligned_row:
    if (ega_background() >= 0) {
        volatile unsigned char *pixel;
        long fill = ega_accumulator(255);
        long port = data_port(0x3cf);
        output_mask(port, fill);
        if (frame.width == 4)
            output_mask(current_edx(), 0x7c);
        pixel = ega_destination(left_byte());
        prime_latch(*pixel);
        *pixel = (unsigned char)ega_accumulator(ega_background());
    }
    {
        long port, bits, width, color;
        volatile unsigned char *pixel;

        glyph_address();
        select_glyph_row(frame.row, aligned_font());
        set_mask_byte(*glyph_pointer());
        port = data_port(0x3cf);
        bits = ega_accumulator(current_accumulator() & 255);
        width = bind_edi(frame.width);
        output_mask(port, bits);
        if (width == 4) {
            set_mask_byte(*glyph_pointer());
            set_mask_byte(glyph_alignment() & 0x7c);
            output_mask(current_edx(), current_accumulator() & 255);
        }
        pixel = ega_destination(left_byte());
        prime_latch(*pixel);
        color = ega_accumulator(frame.foreground);
        read_row();
        *pixel = (unsigned char)color;
        step_row();
        carry_column(left_byte() + 80);
    }
check_aligned_row:
    /* Keep ESI live across the test so the next row still has its color. */
    saved_background = background_value();
    frame.row = row_number();
    if (frame.row < 8)
        goto aligned_row;
    keep_background(saved_background);
    goto advance;

split:
    setup_split_ega_glyph();
    if (ega_background() >= 0) {
        long width = expanded_glyph(frame.width);
        prepare_right_byte();
        if (width == 8) {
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
            frame.scratch = ega_accumulator(frame.x) & 7;
            count = shift_bits((unsigned char)frame.scratch);
            mask = start_left_mask(0x7c, count);
            port = current_edx();
            pixel = current_pixel();
            output_mask(port, mask);
            prime_latch(*pixel);
            *pixel = (unsigned char)ega_accumulator(ega_background());
            count = shift_bits((unsigned char)ega_accumulator(ega_accumulator(8) - frame.scratch));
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
        set_mask_byte(frame.character);
        read_row();
        offset = ega_accumulator(current_accumulator() << 3);
        font = bind_font_edx(frame.font);
        offset = ega_accumulator(offset + row_number());
        offset = ega_accumulator(offset + (long)font);
        keep_row_bits(*(unsigned char *)offset);
        offset = ega_accumulator(frame.x);
        bind_edi(8);
        count = current_edi();
        offset = ega_accumulator(offset & 7);
        frame.shift = bind_edi(count - offset);
        glyph_width = bind_edi(frame.width);
        prepare_right_byte();
    }
    if (glyph_width == 8) {
        long bits, mask, color;
        unsigned char count;
        volatile unsigned char *pixel;

        bits = expanded_glyph(raw_glyph() & 255);
        count = shift_bits(glyph_alignment());
        frame.scratch = bits;
        keep_accumulator(bits);
        set_edx(0);
        pixel = prepare_wide_pixel();
        bits = shift_glyph(current_accumulator(), count);
        mask = current_edx();
        frame.mask = mask;
        keep_accumulator(bits & mask);
        set_edx(0x3cf);
        count = shift_bits((unsigned char)frame.shift);
        output_mask(current_edx(), current_accumulator());
        prime_latch(*pixel);
        color = ega_accumulator(frame.foreground);
        bits = expanded_glyph(frame.scratch);
        *pixel = (unsigned char)color;
        keep_accumulator(ega_accumulator(frame.mask));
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
        frame.mask = mask;
        mask = start_left_mask(mask, count);
        pixel = current_pixel();
        output_mask(current_edx(), mask);
        prime_latch(*pixel);
        color = ega_accumulator(frame.foreground);
        count = shift_bits((unsigned char)frame.shift);
        *pixel = (unsigned char)color;
        keep_accumulator(right_mask(ega_accumulator(frame.mask), count));
    }
    {
        volatile unsigned char *pixel = ega_destination(right_byte());
        output_mask(current_edx(), current_accumulator());
        prime_latch(*pixel);
        *pixel = (unsigned char)ega_accumulator(frame.foreground);
        carry_row(frame.row + 1);
        carry_column(left_byte() + 80);
    }
    frame.row = current_edi();
    if (frame.row < 8)
        split_ega_row_start();

advance:
    frame.x += ega_accumulator(frame.width);
    goto next_character;

done:
    select_ega_controller(5);
    write_ega_controller(read_ega_controller() & 0xfc);
    restore_ega_text_frame();
    finish_ega_text();
}
