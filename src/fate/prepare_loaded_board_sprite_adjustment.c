/* Matching C context: original owner inputs and bounds are verified at placement. */
typedef struct { unsigned char prefix[8]; unsigned long z; unsigned short cstat; short tile; unsigned char appearance[5],yrepeat,suffix[22]; } AdjustSprite;
typedef union { unsigned long full; unsigned short low; unsigned char byte[4]; } RegisterWord;
typedef char AdjustLayout[sizeof(AdjustSprite)==44 && sizeof(long)==4 && sizeof(short)==2 ? 1:-1];
extern volatile AdjustSprite board_adjustment_sprites[4096];
extern const volatile short board_adjustment_heights[4096];
extern unsigned offset_in_eax(unsigned);
#pragma aux offset_in_eax = "" parm [eax] value [eax] modify exact [];
extern long signed_in_edx(long);
#pragma aux signed_in_edx = "" parm [edx] value [edx] modify exact [];
extern long signed_in_ebx(long);
#pragma aux signed_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long word_in_edx(unsigned long);
#pragma aux word_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long word_in_ebx(unsigned long);
#pragma aux word_in_ebx = "" parm [ebx] value [ebx] modify exact [];
unsigned long board_sprite_adjust_context(unsigned);
#pragma aux board_sprite_adjust_context parm [eax] value [edx] modify exact [ebx edx];
/* Offset44*i, i<4096; tile0..4095. Height*repeat*2 fits signed32. */
unsigned long board_sprite_adjust_context(unsigned offset)
{
#define SPRITE ((volatile AdjustSprite *)((volatile unsigned char *)&board_adjustment_sprites+offset))
    long tile,height,product;
    unsigned long z;
    RegisterWord value;
    offset=offset_in_eax(offset);
    tile=signed_in_edx(SPRITE->tile);
    height=signed_in_ebx(board_adjustment_heights[tile]);
    value.full=word_in_edx(0);
    offset=offset_in_eax(offset);
    value.byte[0]=SPRITE->yrepeat;
    value.full=word_in_edx(value.full);
    product=signed_in_edx((long)value.full*height);
    offset=offset_in_eax(offset);
    z=word_in_ebx(SPRITE->z);
    product=signed_in_edx(product+product);
    z=word_in_ebx(z-(unsigned long)product);
    value.full=(unsigned long)product;
    offset=offset_in_eax(offset);
    value.low=SPRITE->cstat;
    offset=offset_in_eax(offset);
    SPRITE->z=z;
    value.full=word_in_edx(value.full|0x181UL);
    offset=offset_in_eax(offset);
    SPRITE->cstat=value.low;
    return value.full;
}
