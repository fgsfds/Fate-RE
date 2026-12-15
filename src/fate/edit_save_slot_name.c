/* Edit a 16-character save name. Both buffers include the terminator.
 * The menu record must point to a terminated name when the editor opens. */
typedef struct MenuEntry MenuEntry;

#pragma pack(1)
typedef struct {
    unsigned char enabled;
    short kind;
    char *name;
    long current, maximum, reserved;
    short marker;
} SaveMenuRow;
#pragma pack()
typedef char save_menu_row_size[(sizeof(SaveMenuRow) == 21) ? 1 : -1];

extern char save_slot_name_format[];
extern unsigned char save_name_key_ascii[];
extern SaveMenuRow *save_slot_menu_rows[];
extern long editing_save_slot;
extern unsigned char editing_save_slot_name;
extern char *strcpy(char *, const char *);
#pragma aux strcpy modify exact [eax edx];
extern void *memset(void *, int, unsigned);
#pragma aux memset modify exact [eax edx ebx];
extern int sprintf(char *, const char *, ...);
#pragma aux sprintf parm caller [] modify exact [eax];
extern void trim_and_uppercase(char *);
#pragma aux trim_and_uppercase modify exact [eax];

extern void presentation_reset(void);
extern long presentation_input(void);
extern void draw_menu_frame(long, long, long, const void *, MenuEntry **);
#pragma aux draw_menu_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern int toupper(int);

/* Bind the first loaded row to EAX. The declaration emits no instructions. */
extern SaveMenuRow *initial_row_in_eax(SaveMenuRow *);
#pragma aux initial_row_in_eax = parm [eax] value [eax] modify exact [];

int edit_save_slot_name(int background, const char *title)
{
    char original[17], edited[17];
    char *buffer;
    int length;
    unsigned key;

    strcpy(original, initial_row_in_eax(save_slot_menu_rows[editing_save_slot])->name);
    strcpy(edited, original);
    /* Preserve the original trim call before clearing the edit buffer. */
    trim_and_uppercase(edited);
    memset(edited, 0, 17);
    sprintf(save_slot_menu_rows[editing_save_slot]->name, save_slot_name_format, edited);
    buffer = edited;
    length = 0;
    presentation_reset();
    for (;;) {
        editing_save_slot_name = 1;
        draw_menu_frame(editing_save_slot, 10, (short)background, title,
                        (MenuEntry **)save_slot_menu_rows);
        editing_save_slot_name = 0;
        key = presentation_input();
        if (!key)
            continue;
        switch (key) {
        case 1:  /* Escape */
            strcpy(save_slot_menu_rows[editing_save_slot]->name, original);
            return 0;
        case 14:  /* Backspace */
            if (length > 0) {
                buffer[length] = 0;
                buffer[length - 1] = 0;
                --length;
            }
            break;
        case 28:  /* Enter */
            if (!buffer[0])
                sprintf(save_slot_menu_rows[editing_save_slot]->name,
                        save_slot_name_format, original);
            return 1;
        default:
            if (save_name_key_ascii[key]) {
                buffer[length++] = toupper(save_name_key_ascii[key]);
                if (length >= 17)
                    length = 16;
                buffer[length] = 0;
            }
        }
        sprintf(save_slot_menu_rows[editing_save_slot]->name, save_slot_name_format, edited);
    }
}
