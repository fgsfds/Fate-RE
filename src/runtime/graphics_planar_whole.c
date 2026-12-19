/* Prepare the whole-byte part of a planar span. The VGA port is in DX,
   the color in AL, and the pixel count in ECX. */
extern unsigned char color(void);
#pragma aux color = "" value [al] modify exact [];
extern void save_color(unsigned char);
#pragma aux save_color = 0x8a 0xf8 parm [al] modify exact [bh];
extern unsigned char low_count(void);
#pragma aux low_count = "" value [cl] modify exact [];
extern void save_remainder(unsigned char);
#pragma aux save_remainder = 0x8a 0xd9 parm [cl] modify exact [bl];
extern unsigned pixel_count(void);
#pragma aux pixel_count = "" value [ecx] modify exact [];
extern unsigned count_reg(unsigned);
#pragma aux count_reg = "" parm [ecx] value [ecx] modify exact [];
extern void low_index(unsigned char);
#pragma aux low_index = "" parm [al] modify exact [];
extern void high_index(unsigned char);
#pragma aux high_index = "" parm [ah] modify exact [];
extern void send_index_word(void);
#pragma aux send_index_word = "out dx,ax" modify exact [];
void prepare_planar_whole(void);
#pragma aux prepare_planar_whole modify exact [eax ebx ecx];
void prepare_planar_whole(void)
{
    unsigned count;
    save_color(color());
    save_remainder(low_count());
    count = pixel_count();
    count = count_reg(count >> 1);
    count = count_reg(count >> 1);
    count = count_reg(count >> 1);
    if (count) {
        low_index(8);
        high_index(0xff);
        send_index_word();
    }
}