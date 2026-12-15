void start_fade_out(long speed)
{
    if (fade_level > 0) {
        fade_speed = speed;
        fade_out_active = 1;
        fade_in_active = 0;
    }
    if (dispatch_play)
        update_palette_fade();
}

void palette_fade_out_entry(long speed)
{
    start_fade_out(speed);
    run_palette_fade();
}

void start_fade_in(long speed)
{
    if (fade_level < FULL_BRIGHTNESS) {
        fade_speed = speed;
        fade_in_active = 1;
        fade_out_active = 0;
    }
    if (dispatch_play)
        update_palette_fade();
}
