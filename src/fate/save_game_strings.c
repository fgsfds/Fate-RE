/* The two slot routines use separate copies of the format and basename. */
#include "svtext.h"

#pragma data_seg("_DATA", "DATA")
const char load_slot_format[] = ".G%.2i";
const SlotBasename load_basename = { "GAMEDATA" };
const char load_mode[] = "rb";
const LoadedMessage save_loaded_message = { "Game loaded." };
const char save_slot_format[] = ".G%.2i";
const SlotBasename save_basename = { "GAMEDATA" };
const char save_mode[] = "wb";
const SavedMessage save_saved_message = { "Game saved." };
