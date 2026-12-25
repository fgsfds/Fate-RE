#ifndef FATE_SVTEXT_H
#define FATE_SVTEXT_H

typedef struct { char text[9]; } SlotBasename;
typedef struct { char text[13]; } LoadedMessage;
typedef struct { char text[12]; } SavedMessage;

extern const SlotBasename load_basename, save_basename;
extern const char load_mode[], save_mode[], load_slot_format[], save_slot_format[];
extern const LoadedMessage save_loaded_message;
extern const SavedMessage save_saved_message;

#endif
