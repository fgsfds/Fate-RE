/* Link-only state. This isolated image never opens a file. */
#include "rtstream.h"

StreamLink *open_streams, *recycled_streams;
unsigned char static_streams[20 * 26];
unsigned default_file_mode = 0x200;
unsigned char dos_major_version;
unsigned long psp_selector;
int (*stream_hook)(void);
int errno_value, dos_error_value, pending_console_char;

int main(void) { return 0; }
