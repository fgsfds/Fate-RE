extern unsigned long menu_animation_clock;
extern const char *video_mode_names[];

void reset_menu_animation_clock(void)
{
    menu_animation_clock = 0;
}

const char *video_mode_name(int mode)
{
    return video_mode_names[mode];
}
