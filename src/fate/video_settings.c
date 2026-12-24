/* Watcom places this constant immediately before the two file operations. */
#include "viddefs.h"

const struct VideoModeDefault video_mode_default = { 0, 320, 200 };

#ifdef FATE_DOS_SHORT_NAMES
#include "vidload.c"
#include "vidset.c"
#else
#include "load_video_settings.c"
#include "video_settings_save.c"
#endif
