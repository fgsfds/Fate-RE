/* Look up a board's registered sector and prepare its activation sound.
 * EAX holds the sector number on entry. The overlay starts at ESP after
 * save_activation. The assembly dispatcher shares this frame and restores
 * the six registers on both the match and miss paths. */
extern unsigned char sector[];
struct sector_slot { short id, active; };
extern struct sector_slot level_sector_ids[][32];
extern signed char current_board;
extern short level_sector_count[];
extern unsigned char level_sector_x[], level_sector_y[];
extern void set_wall_cursor(short);
#pragma aux set_wall_cursor = parm [si] modify exact [si];
extern long wall_cursor(void);
#pragma aux wall_cursor = value [esi] modify exact [];
extern long position_index(long);
#pragma aux position_index = parm [edx] value [edx] modify exact [edx eax];
extern long registered_index(void);
#pragma aux registered_index = value [ebx] modify exact [];

struct activation_frame {
    long sector_index, spare, y, x, local[6];
    long wall_end, wall_first, tag, index;
};

/* Only the shared frame setup needs instructions here. The empty
 * register bindings preserve the values consumed by the dispatch. */
extern void save_activation(void);
#pragma aux save_activation = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push ebp" "sub esp,34h" "push eax" modify exact [];
extern void activation_return(void);
#pragma aux activation_return aborts modify exact [];
extern void check_floor_activation(void);
#pragma aux check_floor_activation aborts modify exact [];
extern void activate_ceiling(unsigned long);
#pragma aux activate_ceiling = "" parm [edi] aborts modify exact [];
extern short current_si(void);
#pragma aux current_si = value [si] modify exact [];
extern short slot_index(void);
#pragma aux slot_index = value [bx] modify exact [];
extern short sector_arg(void);
#pragma aux sector_arg = value [ax] modify exact [];
extern long ax(long);
#pragma aux ax = parm [eax] value [eax] modify exact [eax];
extern long dx(long);
#pragma aux dx = parm [edx] value [edx] modify exact [edx];
extern long bx(long);
#pragma aux bx = parm [ebx] value [ebx] modify exact [ebx];
extern long si(long);
#pragma aux si = parm [esi] value [esi] modify exact [esi];
extern void load_hitag(short);
#pragma aux load_hitag = parm [ax] modify exact [ax];
extern unsigned long keep_kind(long);
#pragma aux keep_kind = parm [edi] value [edi] modify exact [edi];
extern void set_ah(unsigned char);
#pragma aux set_ah = parm [ah] modify exact [ah];
extern long current_eax(void);
#pragma aux current_eax = value [eax] modify exact [];
extern short sector_id(short);
#pragma aux sector_id = parm [dx] value [dx] modify exact [dx];

/* The sound dispatcher consumes ECX for recognized tags and EDI for all tags. */
extern short left_icon, middle_icon, right_icon;
extern void play_sound(int sound, long x, long y, int repeat);
extern void select_item(int);
extern short sound_number(void);
#pragma aux sound_number = value [cx] modify exact [];
extern void set_sound(long);
#pragma aux set_sound = parm [ecx] modify exact [ecx];
void activate_sector(volatile struct activation_frame frame);
#pragma aux activate_sector parm caller [] aborts;
void activate_sector(volatile struct activation_frame frame)
{
    long offset, id, board, index, start, record;
    unsigned long kind;
    short registered;

    save_activation();
    id = dx(sector_arg());
    offset = ax(id);
    offset = ax(offset << 2);
    offset = ax(offset + id);
    kind = keep_kind(*(short *)(sector + offset * 8 + 34));
    load_hitag(*(short *)(sector + offset * 8 + 36));
    start = dx(1);
    set_ah(0);
    frame.index = start;
    frame.tag = current_eax();

    /* Each board has 32 four-byte registrations, numbered from one. */
    goto test;
    do {
        offset = dx(board);
        index = bx(slot_index());
        offset = dx((unsigned long)offset << 7);
        record = si(index);
        registered = sector_id(*(short *)((unsigned char *)level_sector_ids + offset + record * 4));
        id = si(frame.sector_index);
        if (registered == (short)id)
            goto found;
        ++frame.index;
test:
        board = ax(current_board);
        index = bx(frame.index);
    } while ((short)index <= level_sector_count[board]);
    activation_return();
found:
    /* Sector records are 40 bytes. Keep the exclusive wall limit in SI. */
    id = si(current_si());
    offset = dx(id);
    offset = dx(offset << 2);
    offset = dx(offset + id);
    set_wall_cursor(*(short *)(sector + offset * 8));
    frame.wall_first = wall_cursor();
    set_wall_cursor(current_si() + *(short *)(sector + offset * 8 + 2));

    /* The parallel position table holds 32 pairs of long coordinates. */
    offset = position_index(registered_index());
    board = ax((unsigned long)current_eax() << 8);
    offset = dx(offset << 3);
    offset = dx(offset + board);
    frame.x = ax(*(long *)(level_sector_x + offset));
    record = ax(*(long *)(level_sector_y + offset));
    frame.wall_end = wall_cursor();
    frame.y = record;

    /* The four families share the same open and close sounds. Preserve
     * the separate case entries and common tails emitted by Watcom. */
    switch (kind) {
    case 6: case 61: case 62: case 63:
        board = current_board;
        offset = dx(board);
        index = ax((short)frame.index);
        if (level_sector_ids[offset][index].active == 0) {
            if (board <= 5) goto open_early;
open_late:
            set_sound(117);
            break;
        }
        if (board <= 5) goto close_early;
close_late:
        set_sound(118);
        break;
    case 7: case 71: case 72: case 73:
        board = current_board;
        offset = dx(board);
        index = ax((short)frame.index);
        if (level_sector_ids[offset][index].active == 0) {
open:
            if (board > 5) goto open_late;
open_early:
            set_sound(115);
            break;
        }
close:
        if (board > 5) goto close_late;
        set_sound(116);
        break;
    case 8: case 81: case 82: case 83:
        board = current_board;
        offset = dx(board);
        index = ax((short)frame.index);
        if (level_sector_ids[offset][index].active == 0) goto open;
        goto close;
    case 16: case 161: case 162: case 163:
        board = current_board;
        offset = dx(board);
        index = ax((short)frame.index);
        if (level_sector_ids[offset][index].active == 0) goto open;
        if (board > 5) goto close_late;
close_early:
        set_sound(116);
    }

    switch (kind) {
    case 6: case 7: case 8: case 16:
        if (ax((short)frame.tag) == 2) break;
play:
        play_sound(sound_number(), frame.x, frame.y, 2);
        break;
    case 61: case 71: case 81: case 161:
        if (left_icon) goto play;
        select_item(15);
        break;
    case 62: case 72: case 82: case 162:
        if (middle_icon) goto play;
        select_item(16);
        break;
    case 63: case 73: case 83: case 163:
        if (right_icon) goto play;
        select_item(ax(current_board) == 7 ? 24 : 17);
        break;
    }

    /* Ceiling doors include both halves of a split door. A missing
     * icon leaves the corresponding door unchanged. */
    if (!(kind == 6 || kind == 8 ||
        (kind == 61 && left_icon) || (kind == 62 && middle_icon) ||
        (kind == 63 && right_icon) || (kind == 81 && left_icon) ||
        (kind == 82 && middle_icon) || (kind == 83 && right_icon)))
        check_floor_activation();
    activate_ceiling(kind);
}
