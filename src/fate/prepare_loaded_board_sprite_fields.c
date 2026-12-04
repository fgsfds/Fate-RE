/* Matching C context: original owner inputs and bounds are verified at placement. */
typedef struct { unsigned char prefix[8]; unsigned long z; unsigned short cstat; short tile; unsigned char appearance[5],yrepeat,suffix[22]; } AdjustSprite;
typedef union { unsigned long full; unsigned short low; unsigned char byte[4]; } RegisterWord;
typedef char AdjustLayout[sizeof(AdjustSprite)==44 && sizeof(RegisterWord)==4 ? 1:-1];
extern volatile AdjustSprite board_adjustment_sprites[4096];
unsigned long board_sprite_repeat_context(unsigned,unsigned long);
#pragma aux board_sprite_repeat_context parm [eax] [edx] value [edx] modify exact [edx];
unsigned long board_sprite_repeat_context(unsigned offset,unsigned long previous)
{
    RegisterWord value;value.full=previous;
    value.byte[0]=((volatile AdjustSprite *)((volatile unsigned char *)&board_adjustment_sprites+offset))->yrepeat;
    return value.full;
}
unsigned long board_sprite_status_context(unsigned,unsigned long);
#pragma aux board_sprite_status_context parm [eax] [edx] value [edx] modify exact [edx];
unsigned long board_sprite_status_context(unsigned offset,unsigned long previous)
{
    RegisterWord value;value.full=previous;
    value.low=((volatile AdjustSprite *)((volatile unsigned char *)&board_adjustment_sprites+offset))->cstat;
    return value.full;
}

extern const volatile short board_adjustment_heights[4096];
long board_sprite_height_context(int);
#pragma aux board_sprite_height_context parm [edx] value [ebx] modify exact [ebx];
long board_sprite_height_context(int tile) { return board_adjustment_heights[tile]; }
