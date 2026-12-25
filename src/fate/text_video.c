extern unsigned char saved_text_mode;
extern int saved_text_width, saved_text_height;
extern void restore_engine_video_mode(int mode, int width, int height);

void restore_text_video_mode(void)
{
    restore_engine_video_mode(saved_text_mode, saved_text_width, saved_text_height);
}
