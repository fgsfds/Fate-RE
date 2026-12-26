#ifndef FATE_KEY_DATA_H
#define FATE_KEY_DATA_H

#include "menurec.h"

enum { KEY_ACTION_COUNT = 25 };

typedef struct {
    int id;
    const char *label;
} KeyAction;

extern const char *key_scan_names[256];
extern KeyAction key_actions[KEY_ACTION_COUNT];
extern unsigned char default_key_bindings[KEY_ACTION_COUNT];
extern unsigned char active_key_bindings[KEY_ACTION_COUNT];
extern MenuRecord key_records[KEY_ACTION_COUNT];
extern MenuRecord *key_entries[KEY_ACTION_COUNT];
extern char key_menu_rows[KEY_ACTION_COUNT][30];

/* The menu caller pushes the entry array before loading ECX with the title. */
extern const char *key_menu_caption(const char *);
#pragma aux key_menu_caption = "" parm [ecx] value [ecx] modify exact [eax];

#endif
