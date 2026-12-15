extern long dispatch_play;
extern void update_palette_fade(void);
#pragma aux update_palette_fade modify exact [eax];

extern void start_fade_out(long);
extern void start_fade_in(long);
extern int presentation_input(void);
#pragma aux presentation_input modify exact [eax];
extern void presentation_reset(void);
#pragma aux presentation_reset modify exact [eax];

/* Recheck the direction after the input callback before forcing completion. */
void run_palette_fade(void)
{
    presentation_reset();
    for (;;) {
        if (fade_out_active)
            start_fade_out(fade_speed);
        else if (fade_in_active)
            start_fade_in(fade_speed);
        else
            return;
        if (presentation_input())
            break;
    }
    if (fade_out_active)
        start_fade_out(255);
    else if (fade_in_active)
        start_fade_in(255);
}
