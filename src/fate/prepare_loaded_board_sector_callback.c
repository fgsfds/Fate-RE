/* Shared post-dispatch panning callback and sector-loop continuation test. */

typedef struct {
    unsigned char prefix[34];
    short lotag;
    unsigned char suffix[4];
} BoardSectorTag;

typedef struct {
    int reserved;
    int sector_index;
} BoardSectorFrame;

typedef char BoardSectorLayout[
    sizeof(short) == 2 && sizeof(int) == 4 &&
    sizeof(BoardSectorTag) == 40 && sizeof(BoardSectorFrame) == 8 ? 1 : -1];

extern const volatile BoardSectorTag board_callback_sectors[1024];
extern const volatile short board_callback_count;

extern void register_pan_sector(short);
#pragma aux register_pan_sector parm [eax] modify exact [eax];

extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];
extern int sector_index_in_edx(int);
#pragma aux sector_index_in_edx = "" parm [edx] value [edx] modify exact [];
extern int sector_value_in_eax(int);
#pragma aux sector_value_in_eax = "" parm [eax] value [eax] modify exact [];

/* Callback indices are 0..1023; the separate test entry also accepts 1024.
 * The owner already has its index at SP+4. The private seed and boolean tail
 * are unplaced. The extra MOVSX after the EAX identity is redundant in this
 * domain; the real short callee argument is already sign-extended. */
int prepare_board_sector_callback(int);
#pragma aux prepare_board_sector_callback parm [eax] value [eax] modify exact [eax];

int prepare_board_sector_callback(int starting_index)
{
    volatile BoardSectorFrame frame;
    int index, tag, count;

    frame_address((void *)&frame);
    frame.sector_index = starting_index;

    index = sector_index_in_edx(frame.sector_index);
    tag = sector_value_in_eax(board_callback_sectors[index].lotag);
    if (tag < 18)
        goto advance_sector_index;
    if (tag > 29)
        goto advance_sector_index;
    register_pan_sector((short)sector_value_in_eax(index));

advance_sector_index:
    ++frame.sector_index;
    index = sector_index_in_edx(frame.sector_index);
    count = sector_value_in_eax(board_callback_count);
    return count > index;
}
