#include "saveio.h"
#include "svfields.h"

/* One-byte transfers retain their shared size/count value in EBX. */

unsigned char *save_read_bytes_0(RuntimeStream *);
#pragma aux save_read_bytes_0 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_bytes_0(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_read, input_forward);
    SAVE_BYTE(save_io_read, rotate_saved_local_a);
    SAVE_BYTE(save_io_read, input_strafe);
    SAVE_BYTE(save_io_read, rotate_saved_local_b);
    SAVE_BYTE(save_io_read, input_turn);
    SAVE_BYTE(save_io_read, rotate_saved_local_c);
    return SAVE_END(rotate_saved_local_c);
}

unsigned char *save_read_bytes_1(RuntimeStream *);
#pragma aux save_read_bytes_1 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_bytes_1(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_read, parallaxtype);
    return SAVE_END(parallaxtype);
}

unsigned char *save_read_bytes_2(RuntimeStream *);
#pragma aux save_read_bytes_2 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_bytes_2(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_read, loaded_level);
    SAVE_BYTE(save_io_read, current_board);
    SAVE_BYTE(save_io_read, destination_level);
    return SAVE_END(destination_level);
}

unsigned char *save_read_bytes_3(RuntimeStream *);
#pragma aux save_read_bytes_3 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_bytes_3(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_read, cursor_mode);
    return SAVE_END(cursor_mode);
}

unsigned char *save_write_bytes_0(RuntimeStream *);
#pragma aux save_write_bytes_0 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_bytes_0(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_write, input_forward);
    SAVE_BYTE(save_io_write, rotate_saved_local_a);
    SAVE_BYTE(save_io_write, input_strafe);
    SAVE_BYTE(save_io_write, rotate_saved_local_b);
    SAVE_BYTE(save_io_write, input_turn);
    SAVE_BYTE(save_io_write, rotate_saved_local_c);
    return SAVE_END(rotate_saved_local_c);
}

unsigned char *save_write_bytes_1(RuntimeStream *);
#pragma aux save_write_bytes_1 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_bytes_1(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_write, parallaxtype);
    return SAVE_END(parallaxtype);
}

unsigned char *save_write_bytes_2(RuntimeStream *);
#pragma aux save_write_bytes_2 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_bytes_2(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_write, loaded_level);
    SAVE_BYTE(save_io_write, current_board);
    SAVE_BYTE(save_io_write, destination_level);
    return SAVE_END(destination_level);
}

unsigned char *save_write_bytes_3(RuntimeStream *);
#pragma aux save_write_bytes_3 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_bytes_3(RuntimeStream *stream)
{
    unsigned result;
    SAVE_BYTE(save_io_write, cursor_mode);
    return SAVE_END(cursor_mode);
}
