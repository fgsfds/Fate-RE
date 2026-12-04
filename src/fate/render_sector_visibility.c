/* EAX carries the renderer's already sign-extended player index. */
extern volatile short player_sector[16];
extern volatile unsigned char sector_visibility_window[8192];

extern void finalize_board_state(long);
#pragma aux finalize_board_state parm [eax] modify exact [eax];

typedef union {
    short word;
    unsigned char bytes[2];
} SectorWord;

extern long visibility_edx(long);
#pragma aux visibility_edx = "" parm [edx] value [edx] modify exact [];
extern long visibility_ebx(long);
#pragma aux visibility_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char visibility_bl(unsigned char);
#pragma aux visibility_bl = "" parm [bl] value [bl] modify exact [];
extern short visibility_ax(short);
#pragma aux visibility_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char visibility_ah(unsigned char);
#pragma aux visibility_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char visibility_al(unsigned char);
#pragma aux visibility_al = "" parm [al] value [al] modify exact [];
extern long visibility_ecx(long);
#pragma aux visibility_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long visibility_eax(unsigned long);
#pragma aux visibility_eax = "" parm [eax] value [eax] modify exact [];

void render_sector_visibility(long);
#pragma aux render_sector_visibility parm [eax] modify exact [eax ebx ecx edx];
void render_sector_visibility(long player)
{
    long sector, byte_index, bit;
    unsigned long mask, visible_bits;
    unsigned char visible;
    SectorWord bit_sector;

    sector = visibility_edx(player_sector[player]);
    byte_index = visibility_ebx(sector);
    byte_index = visibility_ebx(byte_index >> 3);
    visible = visibility_bl(sector_visibility_window[4096 + byte_index]);

    bit_sector.word = visibility_ax(player_sector[player]);
    bit_sector.bytes[1] = visibility_ah(0);
    bit_sector.bytes[0] = visibility_al(bit_sector.bytes[0] & 7);
    bit = visibility_ecx(bit_sector.word);

    mask = visibility_eax(1UL);
    visible_bits = (unsigned long)visibility_ebx(visible);
    if (!(visible_bits & (mask << bit)))
        finalize_board_state(sector);
}
/* Widen the sampled visibility byte while discarding its carrier's high bits. */
unsigned long render_sector_visibility_mask(unsigned long bits);
#pragma aux render_sector_visibility_mask parm [ebx] value [ebx] modify exact [];
unsigned long render_sector_visibility_mask(unsigned long bits)
{
    return bits & 255UL;
}
