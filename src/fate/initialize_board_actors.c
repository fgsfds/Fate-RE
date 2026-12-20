/* Startup settings for the numbered boards. Every assignment addresses
 * the current slot. Fields omitted in a row keep their prior contents.
 * Keep the slot local and signed. Watcom folds the early indices into
 * the data references and keeps the later indices in AX. */
enum { ACTOR_SLOTS = 501, ACTOR_DISABLED = -1 };

typedef struct {
    long x, y, parameter_one, parameter_two;
} ActorDestination;

typedef struct {
    long x, y, z;
} SavedActorPosition;

typedef struct {
    short first, next;
} ActorWaypoints;

typedef struct {
    short base, mode_one, mode_two, mode_three, mode_four;
    short mode_five, mode_six, reserved_seven, reserved_eight;
} ActorTiles;

typedef char actor_destination_stride[(sizeof(ActorDestination) == 16) ? 1 : -1];
typedef char saved_actor_position_stride[(sizeof(SavedActorPosition) == 12) ? 1 : -1];
typedef char startup_actor_waypoints_stride[(sizeof(ActorWaypoints) == 4) ? 1 : -1];
typedef char startup_actor_tile_rows_stride[(sizeof(ActorTiles) == 18) ? 1 : -1];

extern ActorDestination startup_actor_destinations[ACTOR_SLOTS];
extern SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];
extern ActorWaypoints startup_actor_waypoints[ACTOR_SLOTS];
extern ActorTiles startup_actor_tile_rows[ACTOR_SLOTS];
extern long actor_z_offset[ACTOR_SLOTS];
extern short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_board[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
extern unsigned char actor_profile[ACTOR_SLOTS], actor_sequence_initial[ACTOR_SLOTS];
extern unsigned char actor_projectile_type[ACTOR_SLOTS];

#define PLACE(number, kind, map, px, py) \
    slot = (number); \
    actor_enabled[slot] = (kind); \
    actor_board[slot] = (map); \
    startup_saved_actor_positions[slot].x = (px); \
    startup_saved_actor_positions[slot].y = (py)

#define BEHAVIOR(height, sequence, hp, shot, tag, profile, mode) \
    actor_z_offset[slot] = (height); \
    actor_sequence_initial[slot] = (sequence); \
    actor_health[slot] = (hp); \
    actor_projectile_type[slot] = (shot); \
    saved_actor_lotag[slot] = (tag); \
    actor_profile[slot] = (profile); \
    actor_mode[slot] = (mode)

#define TILES(base_tile, one, two, three, four, five) \
    startup_actor_tile_rows[slot].base = (base_tile); \
    startup_actor_tile_rows[slot].mode_one = (one); \
    startup_actor_tile_rows[slot].mode_two = (two); \
    startup_actor_tile_rows[slot].mode_three = (three); \
    startup_actor_tile_rows[slot].mode_four = (four); \
    startup_actor_tile_rows[slot].mode_five = (five)

#define ROUTE(waypoint, px, py, a, b) \
    startup_actor_waypoints[slot].first = (waypoint); \
    startup_actor_destinations[slot].x = (px); \
    startup_actor_destinations[slot].y = (py); \
    startup_actor_destinations[slot].parameter_one = (a); \
    startup_actor_destinations[slot].parameter_two = (b)

void initialize_board_actors(void)
{
    short slot;

    for (slot = 0; (long)slot <= ACTOR_SLOTS - 1; ++slot)
        actor_enabled[slot] = ACTOR_DISABLED;

    /* Board 1 */
    PLACE(1, 5, 1, -0x3c00L, -0x1600L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 2);
    TILES(2562, 0, 2562, 2562, 2562, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(2, 2, 1, -0x2600L, -0x1700L);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 2);
    TILES(2672, 0, 2672, 2672, 2672, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(3, 2, 1, 0x300L, 0x6a00L);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 2);
    TILES(2672, 0, 2672, 2672, 2672, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(4, 0, 1, -0x4100L, 0x200L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(5, 0, 1, -0x1e00L, -0x100L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    /* Board 2 */
    PLACE(21, 0, 2, 0x100L, 0x5600L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 1);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    /* Board 3 */
    PLACE(41, 4, 3, 0x6c5aL, 0x92a0L);
    BEHAVIOR(0, 8, 1000, 1, 0x765, 2, 5);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x6c5aL, 0x92a0L, 0x91a5L, 0x92a0L);

    PLACE(42, 4, 3, 0x9400L, 0x7a00L);
    BEHAVIOR(0, 5, 1000, 1, 0x865, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(43, 4, 3, 0x6de8L, 0x7a00L);
    BEHAVIOR(0, 5, 1000, 1, 0x965, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    /* Board 4 */
    PLACE(61, 0, 4, -0x2600L, -0x900L);
    startup_saved_actor_positions[slot].z = 0x1c48L;
    BEHAVIOR(0, 16, 1000, 2, 0x1165, 1, 5);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x2600L, -0x900L, -0x5e80L, -0x880L);

    PLACE(62, 0, 4, 0x1400L, 0x1200L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 6);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(63, 0, 4, 0x23c0L, 0x13c0L);
    BEHAVIOR(0, 16, 1000, 2, 0x1365, 1, 0);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(5, 0x23c0L, 0x13c0L, 0x3980L, 0x1cc0L);

    PLACE(64, 0, 4, -0x2c00L, 0x100L);
    startup_saved_actor_positions[slot].z = 0x1c00L;
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(13, 0, 0, 0, 0);

    PLACE(65, 0, 4, -0x1900L, 0);
    startup_saved_actor_positions[slot].z = 0x1c00L;
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(18, 0, 0, 0, 0);

    PLACE(66, 0, 4, -0x2200L, 0x1280L);
    startup_saved_actor_positions[slot].z = 0x1c00L;
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(23, 0, 0, 0, 0);

    PLACE(67, 0, 4, -0x4e00L, 0x1980L);
    BEHAVIOR(0, 16, 1000, 2, 0x1465, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x4e00L, 0x1980L, -0x3580L, 0xe80L);

    PLACE(68, 0, 4, 0x200L, 0x1d80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0x200L, 0x1d80L, -0x780L, 0x1000L);

    PLACE(69, 0, 4, -0x1200L, 0x2200L);
    startup_saved_actor_positions[slot].z = 0x1c00L;
    BEHAVIOR(0, 16, 1000, 2, 0x1265, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(26, 0, 0, 0, 0);

    PLACE(70, 0, 4, 0x2e80L, 0x2800L);
    startup_saved_actor_positions[slot].z = -0x1800L;
    BEHAVIOR(0, 16, 1000, 2, 0x1865, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(71, 0, 4, 0x2e80L, 0x2a00L);
    startup_saved_actor_positions[slot].z = -0x1800L;
    BEHAVIOR(0, 16, 1000, 2, 0x1665, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(72, 0, 4, 0x2e80L, 0x600L);
    startup_saved_actor_positions[slot].z = -0x1000L;
    BEHAVIOR(0, 16, 1000, 2, 0x1765, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(73, 0, 4, 0x2e80L, 0x800L);
    startup_saved_actor_positions[slot].z = -0x1000L;
    BEHAVIOR(0, 16, 1000, 2, 0x1765, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(74, 0, 4, -0x2000L, -0x900L);
    startup_saved_actor_positions[slot].z = 0x1c48L;
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 5);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x2000L, -0x900L, 0x1380L, -0x900L);

    PLACE(75, 0, 4, -0x1b80L, -0x2200L);
    startup_saved_actor_positions[slot].z = 0x2c00L;
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(8, 0, 0, 0, 0);

    /* Board 5 */
    PLACE(81, 0, 5, -0xb000L, 0xb80L);
    BEHAVIOR(0, 16, 1000, 2, 0x500, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(82, 0, 5, -0xb300L, 0x1100L);
    BEHAVIOR(0, 16, 1000, 2, 0x1700, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(83, 0, 5, -0xb280L, 0x1700L);
    BEHAVIOR(0, 16, 1000, 2, 0x500, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(84, 0, 5, -0xb000L, 0x1d00L);
    BEHAVIOR(0, 16, 1000, 2, 0x1700, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(85, 0, 5, -0x7f00L, 0x2100L);
    BEHAVIOR(0, 16, 1000, 2, 0x1765, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x7f00L, 0x2100L, -0x7f00L, 0x680L);

    PLACE(86, 0, 5, -0x7000L, 0x2e00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(62, 0, 0, 0, 0);

    PLACE(87, 0, 5, -0x6100L, 0x2280L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(67, 0, 0, 0, 0);

    PLACE(88, 0, 5, -0x6480L, 0x3400L);
    BEHAVIOR(0, 16, 1000, 2, 0x1765, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(70, 0, 0, 0, 0);

    PLACE(89, 0, 5, -0x5380L, 0x2b00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x5380L, 0x2b00L, -0x6a80L, 0x2b00L);

    PLACE(90, 0, 5, -0x3980L, 0x4a80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1665, 1, 5);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x3980L, 0x4a80L, -0x5000L, 0x2980L);

    PLACE(91, 2, 5, -0x3300L, 0x2880L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 4);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(0, -0x3300L, 0x2880L, -0x5080L, 0x2b00L);

    PLACE(92, 2, 5, -0x1f80L, 0x2780L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 4);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(0, -0x1f80L, 0x2780L, -0x2e80L, 0x4000L);

    PLACE(93, 0, 5, -0x1b00L, 0x3380L);
    BEHAVIOR(0, 16, 1000, 2, 0x1665, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x1830L, 0x3380L, -0x4b00L, 0x3380L);

    PLACE(94, 0, 5, -0x4800L, 0x800L);
    BEHAVIOR(0, 16, 1000, 2, 0x1865, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x4800L, 0x800L, 0x980L, 0x800L);

    PLACE(95, 0, 5, -0x3580L, 0x800L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(73, 0, 0, 0, 0);

    PLACE(96, 2, 5, -0x500L, 0x800L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 4);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(0, -0x500L, 0x800L, -0x5200L, 0x800L);

    PLACE(97, 0, 5, -0x2680L, -0x1980L);
    BEHAVIOR(0, 16, 1000, 2, 0x1665, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(76, 0, 0, 0, 0);

    PLACE(98, 0, 5, -0x1500L, -0x1980L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(80, 0, 0, 0, 0);

    PLACE(99, 0, 5, -0x3600L, -0x1b80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x3600L, -0x1b80L, -0x4b00L, -0x3280L);

    PLACE(100, 0, 5, -0x3600L, -0x2c80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1865, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x3600L, -0x2c80L, -0x4f00L, -0x1580L);

    PLACE(101, 0, 5, -0x1600L, -0x3400L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x1600L, -0x3400L, -0x2b80L, -0x3400L);

    PLACE(102, 0, 5, -0x1600L, -0x3d80L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x1600L, -0x3d80L, -0x2a80L, -0x3d80L);

    PLACE(103, 2, 5, 0x980L, -0x5380L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 3);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(84, 0, 0, 0, 0);

    PLACE(104, 0, 5, 0x1b00L, -0x4280L);
    BEHAVIOR(0, 16, 1000, 2, 0x1700, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(105, 0, 5, 0x1f40L, -0x4000L);
    BEHAVIOR(0, 16, 1000, 2, 0x500, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(106, 0, 5, 0x24c0L, -0x3f40L);
    BEHAVIOR(0, 16, 1000, 2, 0x1700, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(107, 0, 5, 0x1ac0L, -0x30c0L);
    BEHAVIOR(0, 16, 1000, 2, 0x500, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(108, 0, 5, 0x1f80L, -0x3340L);
    BEHAVIOR(0, 16, 1000, 2, 0x500, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(109, 0, 5, 0x24c0L, -0x33c0L);
    BEHAVIOR(0, 16, 1000, 2, 0x1700, 1, 0);
    TILES(2296, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(110, 2, 5, 0x4700L, -0x63c0L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 3);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(89, 0, 0, 0, 0);

    PLACE(111, 0, 5, 0x2c80L, -0x9b80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1265, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(95, 0, 0, 0, 0);

    PLACE(112, 2, 5, 0x6d80L, -0x4c00L);
    BEHAVIOR(0, 16, 4000, 0, 0x1a65, 1, 3);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(100, 0, 0, 0, 0);

    /* Board 6 */
    PLACE(113, 4, 6, -0xc00L, 0x3700L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(114, 4, 6, -0x800L, 0x3700L);
    BEHAVIOR(0, 8, 1000, 1, 0x865, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(115, 4, 6, -0x500L, 0x3700L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(116, 4, 6, -0x1000L, -0xc00L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 5);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0x1000L, -0xc00L, -0x1000L, -0x1e00L);

    PLACE(117, 4, 6, 0xd00L, -0x1200L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(29, 0, 0, 0, 0);

    PLACE(118, 4, 6, 0x3700L, -0x2400L);
    BEHAVIOR(0, 8, 1000, 1, 0x765, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(33, 0, 0, 0, 0);

    PLACE(119, 4, 6, 0x2800L, 0xf00L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(36, 0, 0, 0, 0);

    PLACE(120, 4, 6, 0x1c80L, 0x3600L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(39, 0, 0, 0, 0);

    PLACE(121, 4, 6, -0x1080L, 0x4d00L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(43, 0, 0, 0, 0);

    PLACE(122, 4, 6, 0x2980L, 0x6a00L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 5);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x2980L, 0x6a00L, 0x4280L, 0x6880L);

    PLACE(123, 4, 6, 0x1900L, 0x3b00L);
    BEHAVIOR(0, 8, 1000, 1, 0x965, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x1900L, 0x3b00L, 0x1900L, -0x100L);

    PLACE(124, 4, 6, 0x2580L, -0x3400L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x2580L, -0x3400L, -0x380L, 0x1a80L);

    PLACE(125, 4, 6, -0xf00L, -0xb80L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 5);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0xf00L, -0xb80L, 0x200L, -0x454L);

    PLACE(126, 4, 6, 0x2180L, -0x2380L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x2180L, -0x2380L, 0xf00L, -0x2380L);

    PLACE(127, 4, 6, -0x1a00L, 0x1880L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0x1a00L, 0x1880L, -0x1400L, -0x500L);

    PLACE(128, 5, 6, 0xc00L, 0x480L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, 0xc00L, 0x480L, 0x1a00L, 0x1680L);

    PLACE(129, 5, 6, 0x1700L, 0x380L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, 0x1700L, 0x380L, 0x800L, 0x1880L);

    PLACE(130, 5, 6, -0x2000L, 0x3a00L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x2000L, 0x3a00L, -0x3000L, -0x100L);

    PLACE(131, 5, 6, 0x1100L, 0x4600L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, 0x1100L, 0x4600L, 0x2e00L, 0x6c00L);

    /* Board 7 */
    PLACE(146, 0, 7, -0x1d00L, 0xcb00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x1d00L, 0xcb00L, -0xc00L, 0xcb00L);

    PLACE(147, 0, 7, -0xc00L, 0xcb00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0xc00L, 0xcb00L, -0x1d00L, 0xcb00L);

    PLACE(148, 4, 7, 0x1480L, 0xc200L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x1480L, 0xc200L, 0x3100L, 0xba00L);

    PLACE(149, 4, 7, 0x2480L, 0x9100L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x2480L, 0x9100L, 0x2680L, 0xc700L);

    PLACE(150, 4, 7, 0x2780L, 0xad80L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x2780L, 0xad80L, 0x400L, 0xa980L);

    PLACE(151, 4, 7, 0x3880L, 0x9280L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x3880L, 0x9280L, 0x1300L, 0x9780L);

    PLACE(152, 4, 7, -0x3d00L, 0xb900L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0x3d00L, 0xb900L, -0x4600L, 0xc100L);

    PLACE(153, 4, 7, -0x6200L, 0xd580L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0x6200L, 0xd580L, -0x4e80L, 0xe380L);

    PLACE(154, 5, 7, -0x7300L, 0xdc80L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x7300L, 0xdc80L, -0x5a00L, 0xd780L);

    PLACE(155, 5, 7, -0x6c80L, 0xdf00L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 2);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x6c80L, 0xdf00L, -0x5b00L, 0xd380L);

    PLACE(157, 0, 7, -0x4f00L, 0x7500L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(56, 0, 0, 0, 0);

    PLACE(158, 0, 7, -0x380L, 0x6580L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(59, 0, 0, 0, 0);

    PLACE(159, 0, 7, -0x2200L, 0x8d80L);
    BEHAVIOR(0, 16, 1000, 2, 0x1865, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x2200L, 0x8d80L, 0x580L, 0x8d80L);

    PLACE(160, 5, 7, -0x1580L, 0x7200L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x1580L, 0x7200L, -0x1500L, 0xa100L);

    PLACE(161, 5, 7, -0x180L, 0x8400L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x180L, 0x8400L, -0x2580L, 0xa500L);

    PLACE(162, 5, 7, 0x3480L, 0xb100L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, 0x3480L, 0xb100L, 0x2780L, 0xa700L);

    PLACE(163, 5, 7, 0x3480L, 0xa300L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, 0x3480L, 0xa300L, 0x2780L, 0xad00L);

    PLACE(164, 0, 7, -128, 0xaf00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -128, 0xaf00L, -128, 0xa480L);

    PLACE(165, 0, 7, -0x100L, 0xb980L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(166, 0, 7, -0x100L, 0xc680L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, 0, 0, 0, 0);

    /* Board 10 */
    PLACE(209, 0, 10, -0x1d00L, 0xcb00L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    ROUTE(0, -0x1d00L, 0xcb00L, -0xc00L, 0xcb00L);

    PLACE(210, 2, 10, -0x780L, 0xad0eL);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 4);
    TILES(2672, 2672, 2672, 2672, 2672, 2672);
    startup_actor_tile_rows[slot].mode_six = 2672;
    ROUTE(0, -0x780L, 0xac00L, -0x3300L, 0xac00L);

    PLACE(211, 4, 10, -0x4080L, 0xb000L);
    BEHAVIOR(0, 8, 1000, 1, 0x4665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, -0x4080L, 0xb000L, -0x4080L, 0x9d00L);

    PLACE(212, 5, 10, -0x2480L, 0x8d00L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 2562, 2562, 2562, 2562, 2562);
    startup_actor_tile_rows[slot].mode_six = 2562;
    ROUTE(0, -0x2480L, 0x8d00L, -0x500L, 0x8d00L);

    /* Board 24 */
    PLACE(177, 0, 24, -0x6980L, 0x1f80L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 5);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, -0x6980L, 0x1f80L, -0x6980L, -0x1600L);

    PLACE(178, 0, 24, -0x5f80L, -0x1800L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 4);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, -0x5f80L, -0x1800L, -0x5f80L, 0x2100L);

    PLACE(179, 0, 24, -0x6400L, 0x2200L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 3);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(105, 0, 0, 0, 0);

    PLACE(180, 0, 24, -0x6400L, 0x1000L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 1);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(181, 0, 24, -0x6400L, -0x900L);
    BEHAVIOR(0, 16, 1000, 2, 0x565, 1, 2);
    TILES(2406, 2406, 2296, 2296, 2296, 2406);
    startup_actor_tile_rows[slot].mode_six = 2406;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(182, 2, 24, -0x4f80L, 0xb80L);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 4);
    TILES(2672, 0, 2672, 2672, 2672, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, -0x4f80L, 0xb80L, -0x4f80L, -0x680L);

    PLACE(183, 2, 24, -0x3880L, 0x400L);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 2);
    TILES(2672, 0, 2672, 2672, 2672, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(184, 2, 24, -0x3400L, -0x200L);
    BEHAVIOR(0, 16, 1000, 0, 0x1a65, 1, 3);
    TILES(2672, 0, 2672, 2672, 2672, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(108, 0, 0, 0, 0);

    PLACE(185, 5, 24, -0x280L, 0x1830L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 4);
    TILES(2562, 0, 2562, 2562, 2562, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, -0x280L, 0x1b00L, -0x280L, -0xc00L);

    PLACE(186, 5, 24, 0x380L, 0x4700L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 2);
    TILES(2562, 0, 2562, 2562, 2562, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(0, 0, 0, 0, 0);

    PLACE(187, 5, 24, -0x1680L, 0x6a00L);
    BEHAVIOR(0, 16, 1000, 3, 0x2e65, 1, 3);
    TILES(2562, 0, 2562, 2562, 2562, 0);
    startup_actor_tile_rows[slot].mode_six = 0;
    ROUTE(111, 0, 0, 0, 0);

    PLACE(188, 4, 24, 0x3100L, 0x900L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 5);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x3100L, 0x900L, 0x3100L, -0x1b00L);

    PLACE(189, 4, 24, 0x4980L, 0xc00L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 4);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0x4980L, 0xc00L, 0x4980L, -0x500L);

    PLACE(190, 4, 24, 0x6980L, -0x1880L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 3);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(114, 0, 0, 0, 0);

    PLACE(191, 4, 24, 0x6780L, 0x3500L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 1);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);

    PLACE(192, 4, 24, 0x6080L, 0x3a80L);
    BEHAVIOR(0, 8, 1000, 1, 0x3665, 2, 2);
    TILES(2488, 2488, 2488, 2488, 2488, 2488);
    ROUTE(0, 0, 0, 0, 0);
}
