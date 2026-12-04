/* Separate objects retain each tile store; the flat word view folds mode
 * offsets into DATA addends without introducing address arithmetic. */
enum { ACTOR_SLOTS = 501, TILE_MODES = 9 };
extern short actor_tiles[ACTOR_SLOTS * TILE_MODES];
extern long tile_index_in_edx(long);
#pragma aux tile_index_in_edx = "" parm [edx] value [edx] modify exact [];

#define INITIALIZE_TILE(suffix, actor_slot, mode, value) \
    void board_actor_tile_immediate##suffix(void) \
    { \
        long row = tile_index_in_edx((long)(actor_slot) * TILE_MODES); \
        ((volatile short *)actor_tiles)[row + (mode)] = (value); \
    }
#define DEFINE_TILE(suffix, actor_slot, mode, value) \
    INITIALIZE_TILE(suffix, actor_slot, mode, value)
/* S/N/M/V are suffix, slot, mode and value; short names fit DOS command tails. */
DEFINE_TILE(S, N, M, V)
