/* Contiguous helpers for the START hook, template lookup and sprite creation. */
#ifdef FATE_DOS_SHORT_NAMES
#include "event.c"
#include "reclook.c"
#include "spawn.c"
#else
#include "append_sprite_event.c"
#include "record_lookups.c"
#include "spawn_template_sprite.c"
#endif
