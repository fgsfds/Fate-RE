#include "subsys.h"

/* The shutdown routine clears each flag after the final call. */
unsigned char shutdown_network = 0;
unsigned char shutdown_audio = 0;
unsigned char shutdown_cd = 0;
unsigned char shutdown_timer = 0;
unsigned char shutdown_keyboard = 0;
unsigned char shutdown_video = 0;
unsigned char shutdown_group = 0;
unsigned char shutdown_text = 0;

#pragma data_seg("CONST", "DATA")
const char shutdown_message[] = "Fate Game Over.\n";
#pragma data_seg()
