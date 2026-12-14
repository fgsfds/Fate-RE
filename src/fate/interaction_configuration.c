/* Stored video modes, keyboard bindings, audio rates and frame state.
   Widths follow the consumers. Names of unreferenced fields are provisional. */
long video_default = -2;
long video_widths[] = { 256, 320, 360, 400 };
long video_heights[] = { 200, 240, 256, 270, 300, 350, 360, 400, 480, 512, 540 };
struct VideoMode { long width, height; };
struct VideoMode vesa_dimensions[] = {
    {320, 200}, {360, 200}, {320, 240}, {360, 240}, {320, 400}, {360, 400},
    {640, 350}, {640, 400}, {640, 480}, {800, 600}, {1024, 768}, {1280, 1024}, {1600, 1200}
};

long reserved_video_value = 0;
unsigned char network_enabled = 0;
unsigned char network_settings = 0;
short reserved_setting = 1;
unsigned char session_key_bindings[19] = {
    0xc8, 0xd0, 0xcb, 0xcd, 0x2a, 0x9d, 0x1d, 0x39, 0x1e, 0x2c,
    0xd1, 0xc9, 0x33, 0x34, 0x9c, 0x1c, 0x0d, 0x0c, 0x0f
};
long sample_rates[] = { 6000, 8000, 11025, 16000, 22050, 32000, 44100 };

/* A negative status mask skips interpolation. The recording flag starts
   immediately after the eleven sprite status entries. */
signed char frame_status_mask[] = { -1, 0, -1, 0, 0, 0, 1, 3, 0, 3, 15 };
long frame_recording_mode = 1;
short sync_error = 0;
long event_write_index = 0;
long received_write_index = 0;
long event_read_index = 0;
unsigned char frame_view_scale_shift = 0;
unsigned char timer_enabled = 0;
unsigned long last_tick = 0;
long input_clock = 0;
long numinterpolations = 0;
long startofdynamicinterpolations = 0;
short viewed_player = 0;
unsigned short saved_mouse_buttons = 0;
short brightness = 0;
short reserved_input_word = 0;
unsigned char board_state_3d02 = 0;
unsigned char input_mode = 0;
