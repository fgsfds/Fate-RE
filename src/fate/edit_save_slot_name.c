#include "menurec.h"

#pragma pack(push, 1)
typedef struct {
    unsigned char enabled;
    short kind;
    char *name;
    long current, maximum, reserved;
    short marker;
} SaveMenuRow;
#pragma pack(pop)
typedef char save_menu_row_size[(sizeof(SaveMenuRow) == 21) ? 1 : -1];

extern char save_slot_name_format[];
extern char save_name_key_ascii[];
extern MenuRecord *save_slot_menu_rows[];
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
#define ROW_NAME(row) (((SaveMenuRow *)(row))->name)

extern long initial_slot_in_eax(long);
#pragma aux initial_slot_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuRecord *initial_row_in_eax(MenuRecord *);
#pragma aux initial_row_in_eax = "" parm [eax] value [eax] modify exact [];
extern void presentation_reset(void);
#pragma aux presentation_reset modify exact [eax];
extern long presentation_input(void);
#pragma aux presentation_input modify exact [eax];

typedef struct MenuEntry MenuEntry;
extern void draw_menu_frame(long, long, long, const void *, MenuEntry **);
extern unsigned editor_read_key(unsigned char, int, long, const char *, MenuRecord **);
#pragma aux editor_read_key = \
    "mov [editing_save_slot_name],ah" "mov eax,[editing_save_slot]" \
    "call draw_menu_frame" "xor dl,dl" "mov [editing_save_slot_name],dl" \
    "call presentation_input" "mov edx,eax" \
    parm routine [ah] [ebx] [edx] [ecx] value [eax] modify exact [eax ebx ecx edx];
/* The existing editing operations share the buffer cursor and length registers. */
extern void edit_buffer_in_edi(char *);
#pragma aux edit_buffer_in_edi = "" parm [edi] modify exact [];
extern void edit_length_in_esi(int);
#pragma aux edit_length_in_esi = "" parm [esi] modify exact [];
extern unsigned char editing_flag(unsigned char);
#pragma aux editing_flag = "" parm [ah] value [ah] modify exact [];

extern void prepare_edit_slot_offset(void);
#pragma aux prepare_edit_slot_offset = "mov ebx,[editing_save_slot]" "shl ebx,2" modify exact [ebx];
extern void restore_original_slot_name(void);
#pragma aux restore_original_slot_name = \
    "mov eax,[ebx+save_slot_menu_rows]" "lea edx,[esp+18h]" "mov eax,[eax+3]" \
    "call strcpy" modify exact [eax edx];

extern int current_name_length(void);
#pragma aux current_name_length = value [esi] modify exact [];
extern char *edit_name_buffer(void);
#pragma aux edit_name_buffer = value [edi] modify exact [];
#pragma aux shorten_slot_name = "dec esi" modify exact [esi];

extern void reuse_original_if_empty(void);
#pragma aux reuse_original_if_empty = \
    "lea eax,[esp+18h]" "push eax" "mov eax,[ebx+save_slot_menu_rows]" \
    "push offset save_slot_name_format" "mov ebx,[eax+3]" "push ebx" "call sprintf" \
    "add esp,12" modify exact [eax ebx];

extern unsigned char current_name_character(void);
#pragma aux current_name_character = "mov bl,[edx+save_name_key_ascii]" value [bl] modify exact [ebx];
extern int toupper(int);
extern void append_uppercase_character(unsigned char);
#pragma aux append_uppercase_character = \
    "xor eax,eax" "mov al,bl" "call toupper" "mov edx,eax" "mov eax,esi" "inc esi" \
    "mov [edi+eax],dl" parm [bl] modify exact [eax edx esi];
extern void clamp_name_length(void);
#pragma aux clamp_name_length = "mov esi,16" modify exact [esi];

#ifdef SAVE_NAME_REFRESH_CONTEXT
/* Keep the destination for the caller-cleaned formatting call in ECX. */
extern char *refresh_name_in_ecx(char *);
#pragma aux refresh_name_in_ecx = parm [ecx] value [ecx] modify exact [];
#else
extern void refresh_edited_slot_name(void);
#pragma aux refresh_edited_slot_name = \
    "lea eax,[esp+4]" "push eax" "mov eax,[editing_save_slot]" "mov eax,[eax*4+save_slot_menu_rows]" \
    "push offset save_slot_name_format" "mov ecx,[eax+3]" "push ecx" \
    "call sprintf" "add esp,12" modify exact [eax ecx];
#endif
extern int return_slot_name_result(int);
#pragma aux return_slot_name_result = parm [eax] value [eax] modify exact [];

extern int edit_save_slot_name(int, const char *);
#ifdef SAVE_NAME_REFRESH_CONTEXT
#pragma aux edit_save_slot_name "save_name_refresh_context_" parm [eax] [edx] modify exact [eax edx];
#else
#pragma aux edit_save_slot_name parm [eax] [edx] modify exact [eax edx];
#endif

int edit_save_slot_name(volatile int background, const char *title)
{
    /* The native refresh context reverses its private array homes. Only its
     * call phase is linked; the retained LEA supplies placed edited at ESP+4. */
    /* Placed frame (0x44 bytes): background at ESP, edited at +4, original at +0x24.
     * Retained suffix helpers borrow those homes. Like the original strcpy,
     * this requires a NUL within the saved name's 17-byte field. */
    char edited[20], original[20];
    char *buffer;
    int length;
    unsigned key;
    unsigned char character, enabling;
    int accepted;

    strcpy(original,
           ROW_NAME(initial_row_in_eax(save_slot_menu_rows[initial_slot_in_eax(editing_save_slot)])));
    strcpy(edited, original);
    trim_and_uppercase(edited);
    memset(edited, 0, 17);
    sprintf(ROW_NAME(save_slot_menu_rows[editing_save_slot]), save_slot_name_format, edited);
    edit_buffer_in_edi(edited);
    edit_length_in_esi(0);
    presentation_reset();
draw:
    enabling = editing_flag(1);
    key = editor_read_key(enabling, (short)background, 10, title, save_slot_menu_rows);
    if (!key)
        goto draw;
    prepare_edit_slot_offset();
    if (key < 0xe)
        goto early_key;
    if (key <= 0xe)
        goto backspace;
    if (key == 0x1c)
        goto enter;
    goto type_character;
early_key:
    if (key != 1)
        goto type_character;
    restore_original_slot_name();
    accepted = return_slot_name_result(0);
    goto done;
backspace:
    if (current_name_length() <= 0)
        goto refresh;
    /* Use the same buffer and length for both terminators before shortening the name. */
    buffer = edit_name_buffer();
    length = current_name_length();
    buffer[length] = 0;
    buffer[length - 1] = 0;
    shorten_slot_name();
    goto refresh;
enter:
    if (!edit_name_buffer()[0])
        reuse_original_if_empty();
    accepted = return_slot_name_result(1);
    goto done;
type_character:
    character = current_name_character();
    if (!character)
        goto refresh;
    append_uppercase_character(character);
    if (current_name_length() >= 17)
        clamp_name_length();
    edit_name_buffer()[current_name_length()] = 0;
refresh:
#ifdef SAVE_NAME_REFRESH_CONTEXT
    sprintf(refresh_name_in_ecx(ROW_NAME(initial_row_in_eax(
                save_slot_menu_rows[editing_save_slot]))),
            save_slot_name_format, edited);
#else
    refresh_edited_slot_name();
#endif
    goto draw;
done:
    return accepted;
}
