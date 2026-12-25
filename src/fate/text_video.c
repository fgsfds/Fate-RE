extern unsigned strlen(const char *text);
extern char *strupr(char *text);
extern unsigned char saved_text_mode;
extern int saved_text_width, saved_text_height;
extern void restore_engine_video_mode(int mode, int width, int height);

void trim_and_uppercase(char *text)
{
    int length = strlen(text);
    if (length > 0) {
        int index = length - 1;
        for (;;) {
            char *end = text + index;
            if ((int)(unsigned char)*end != ' ' || index <= 0)
                break;
            --index;
            *end = 0;
        }
        strupr(text);
    }
}

void restore_text_video_mode(void)
{
    restore_engine_video_mode(saved_text_mode, saved_text_width, saved_text_height);
}
