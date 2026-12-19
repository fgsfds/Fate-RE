extern unsigned short mouse_buttons;

int held_left_button(void)
{
    return (short)(mouse_buttons & 1);
}

int held_right_button(void)
{
    return (short)(mouse_buttons & 2);
}


typedef struct { unsigned char prefix[12]; unsigned short cstat; unsigned char tail[30]; } HeldFlagSprite;
typedef char CheckHeldFlagSprite[sizeof(HeldFlagSprite)==44 ? 1 : -1];
extern HeldFlagSprite held_flag_sprites[];
extern short held_sprite;
int held_centered_flag(void);
#pragma aux held_centered_flag parm [] value [edx] modify exact [eax edx];
int held_centered_flag(void)
{
    return (short)(held_flag_sprites[held_sprite].cstat & 128);
}
