/* Startup actor assignments in execution order. Each register binding is
 * a value identity. EBP supplies a live coordinate from the outer initializer. */
enum { ACTOR_SLOTS = 501, MODES = 9 };
typedef struct { long x, y, parameter_one, parameter_two; } Destination;
typedef struct { short first, next; } Waypoint;
extern Destination startup_actor_destinations[ACTOR_SLOTS];
extern Waypoint startup_actor_waypoints[ACTOR_SLOTS];
extern long startup_saved_actor_positions[ACTOR_SLOTS * 3];
extern short actor_tiles[ACTOR_SLOTS * MODES];
extern long actor_z_offset[ACTOR_SLOTS];
extern short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_board[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
extern unsigned char actor_profile[ACTOR_SLOTS], actor_projectile_type[ACTOR_SLOTS];
extern unsigned char actor_sequence_initial[ACTOR_SLOTS];

extern long from_ebp(void);
#pragma aux from_ebp = value [ebp] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [ax];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [edx];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = parm [bh] value [bh] modify exact [bh];
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = parm [bl] value [bl] modify exact [bl];
extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = parm [ch] value [ch] modify exact [ch];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [cl];
extern short in_bx(short);
#pragma aux in_bx = parm [bx] value [bx] modify exact [bx];
extern short in_cx(short);
#pragma aux in_cx = parm [cx] value [cx] modify exact [cx];
extern short in_si(short);
#pragma aux in_si = parm [si] value [si] modify exact [si];
extern short in_di(short);
#pragma aux in_di = parm [di] value [di] modify exact [di];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [ebx];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [ecx];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [esi];
extern long in_edi(long);
#pragma aux in_edi = parm [edi] value [edi] modify exact [edi];

#define FIELD(slot, field, value) do { \
    long index = in_edx((long)in_ax(slot)); \
    (field)[index] = (value); \
} while (0)
#define DEST(slot, field, value) do { \
    long index = in_edx(sizeof(Destination) * (long)in_ax(slot)); \
    ((Destination *)((char *)&startup_actor_destinations + index))->field = (value); \
} while (0)
#define POSITION(slot, axis, value) do { \
    long index = in_edx(3L * (slot)); \
    startup_saved_actor_positions[index + (axis)] = (value); \
} while (0)
#define TILE(slot, mode, value) do { \
    long index = in_edx(MODES * (long)(slot)); \
    actor_tiles[index + (mode)] = (value); \
} while (0)
#define WAYPOINT(slot, value) do { \
    long index = in_edx((long)in_ax(slot)); \
    startup_actor_waypoints[index].first = (value); \
} while (0)

/* The value is ready before the slot calculation at these sites. */
#define FIELD_READY(slot, field, value) \
    (field)[in_edx((long)in_ax(slot))] = (value)
#define DEST_READY(slot, field, value) \
    ((Destination *)((char *)&startup_actor_destinations + \
        in_edx(sizeof(Destination) * (long)in_ax(slot))))->field = (value)
#define WAYPOINT_READY(slot, value) \
    startup_actor_waypoints[in_edx((long)in_ax(slot))].first = (value)

void board_actor_register_context(void)
{
    FIELD(104, actor_enabled, in_bh(0));
    FIELD(104, actor_board, in_cl(5));
    POSITION(104, 0, from_ebp() /* 6912 */);
    FIELD(104, actor_z_offset, in_ecx(0));
    FIELD(104, actor_projectile_type, in_bl(2));
    FIELD(104, actor_profile, in_bh(1));
    FIELD(104, actor_mode, in_cl(0));
    TILE(104, 0, in_si(2296));
    TILE(104, 1, in_di(2406));
    TILE(104, 2, in_si(2296));
    TILE(104, 3, in_si(2296));
    TILE(104, 4, in_si(2296));
    TILE(104, 5, in_di(2406));
    WAYPOINT(104, in_bx(0));

    FIELD(105, actor_enabled, in_ch(0));
    FIELD_READY(105, actor_z_offset, in_esi(0));
    FIELD(105, actor_mode, in_bl(0));
    TILE(105, 0, in_di(2296));
    WAYPOINT(105, in_cx(0));

    FIELD(106, actor_z_offset, from_ebp() /* 0 */);
    FIELD(106, actor_sequence_initial, in_ch(16));
    FIELD(106, actor_health, in_si(1000));
    FIELD(106, actor_projectile_type, in_bl(2));
    FIELD(106, saved_actor_lotag, in_di(5888));
    FIELD(106, actor_profile, in_bh(1));
    FIELD(106, actor_mode, in_cl(0));
    TILE(106, 1, in_cx(2406));
    TILE(106, 2, in_si(2296));
    TILE(106, 3, in_si(2296));
    TILE(106, 4, in_si(2296));
    TILE(106, 5, in_cx(2406));
    WAYPOINT(106, in_si(0));
    DEST(106, x, in_ebx(0));
    DEST(106, y, in_ecx(0));

    FIELD(107, actor_enabled, in_ch(0));
    POSITION(107, 0, from_ebp() /* 6848 */);
    FIELD(107, actor_z_offset, in_esi(0));
    FIELD(107, actor_mode, in_bl(0));
    WAYPOINT(107, in_di(0));
    DEST(107, x, in_esi(0));
    DEST_READY(107, y, in_esi(0));
    DEST_READY(107, parameter_one, in_esi(0));
    DEST(107, parameter_two, in_esi(0));

    FIELD(108, actor_enabled, in_bh(0));
    FIELD(108, actor_board, in_cl(5));
    FIELD_READY(108, actor_z_offset, in_esi(0));
    FIELD(108, actor_projectile_type, in_bl(2));
    FIELD(108, actor_profile, in_bh(1));
    FIELD(108, actor_mode, in_cl(0));
    WAYPOINT(108, in_bx(0));
    DEST(108, y, from_ebp() /* 0 */);
    DEST(108, parameter_one, in_edi(0));
    DEST(108, parameter_two, in_edi(0));

    FIELD(109, actor_enabled, in_ch(0));
    POSITION(109, 0, in_esi(9408));
    FIELD_READY(109, actor_z_offset, from_ebp() /* 0 */);
    FIELD(109, actor_mode, in_bl(0));
    WAYPOINT(109, in_cx(0));
    DEST_READY(109, x, from_ebp() /* 0 */);
    DEST_READY(109, y, from_ebp() /* 0 */);
    DEST(109, parameter_two, from_ebp() /* 0 */);

    FIELD(110, actor_enabled, in_bh(2));
    FIELD(110, actor_board, in_cl(5));
    POSITION(110, 0, from_ebp() /* 18176 */);
    FIELD(110, actor_z_offset, in_ecx(0));
    FIELD(110, actor_sequence_initial, in_ch(16));
    FIELD(110, actor_profile, in_bh(1));
    FIELD(110, actor_mode, in_cl(3));
    TILE(110, 1, in_cx(2672));
    TILE(110, 2, in_cx(2672));
    TILE(110, 3, in_cx(2672));
    TILE(110, 4, in_cx(2672));
    TILE(110, 5, in_cx(2672));
    TILE(110, 6, in_cx(2672));

    FIELD(111, actor_enabled, in_ch(0));
    FIELD_READY(111, actor_z_offset, in_esi(0));
    DEST(111, x, in_edi(0));
    DEST_READY(111, y, in_edi(0));
    DEST_READY(111, parameter_one, in_edi(0));
    DEST(111, parameter_two, in_edi(0));

    FIELD(112, actor_enabled, in_bh(2));
    FIELD(112, actor_board, in_cl(5));
    POSITION(112, 0, in_esi(28032));
    FIELD(112, actor_z_offset, from_ebp() /* 0 */);
    FIELD(112, actor_projectile_type, in_bl(0));
    FIELD(112, actor_profile, in_bh(1));
    FIELD(112, actor_mode, in_cl(3));
    DEST(112, x, in_ebx(0));

    POSITION(113, 0, from_ebp() /* -3072 */);
    FIELD(113, actor_z_offset, in_ecx(0));
    FIELD(113, actor_profile, in_ch(2));
    FIELD(113, actor_mode, in_ch(2));
    WAYPOINT(113, in_di(0));
    DEST_READY(113, y, in_esi(0));
    DEST_READY(113, parameter_one, in_esi(0));
    DEST(113, parameter_two, in_esi(0));

    FIELD(114, actor_enabled, in_bh(4));
    FIELD(114, actor_board, in_cl(6));
    FIELD_READY(114, actor_z_offset, in_esi(0));
    FIELD(114, actor_profile, in_bh(2));
    FIELD_READY(114, actor_mode, in_bh(2));
    WAYPOINT(114, in_bx(0));
    DEST(114, y, from_ebp() /* 0 */);
    DEST_READY(114, parameter_one, in_edi(0));
    DEST(114, parameter_two, in_edi(0));

    POSITION(115, 0, in_esi(-1280));
    FIELD_READY(115, actor_z_offset, from_ebp() /* 0 */);
    FIELD(115, actor_profile, in_ch(2));
    FIELD(115, actor_mode, in_ch(2));
    WAYPOINT(115, in_cx(0));
    DEST_READY(115, parameter_one, from_ebp() /* 0 */);
    DEST_READY(115, parameter_two, from_ebp() /* 0 */);

    FIELD(116, actor_enabled, in_bh(4));
    FIELD(116, actor_board, in_cl(6));
    POSITION(116, 0, from_ebp() /* -4096 */);
    FIELD(116, actor_z_offset, in_ecx(0));
    FIELD(116, actor_sequence_initial, in_ch(8));
    FIELD(116, actor_health, in_si(1000));
    FIELD(116, actor_projectile_type, in_bl(1));
    FIELD(116, actor_profile, in_bh(2));
    FIELD(116, actor_mode, in_cl(5));
    WAYPOINT(116, in_si(0));
    DEST_READY(116, x, from_ebp() /* -4096 */);
    DEST_READY(116, parameter_one, from_ebp() /* -4096 */);

    FIELD(117, actor_z_offset, in_esi(0));
    DEST_READY(117, x, in_esi(0));
    DEST_READY(117, y, in_esi(0));
    DEST_READY(117, parameter_one, in_esi(0));
    DEST(117, parameter_two, in_esi(0));

    FIELD(118, actor_enabled, in_bh(4));
    FIELD(118, actor_board, in_cl(6));
    POSITION(118, 0, in_esi(14080));
    FIELD(118, actor_z_offset, from_ebp() /* 0 */);
    FIELD(118, actor_projectile_type, in_bl(1));
    FIELD(118, actor_profile, in_bh(2));
    FIELD(118, actor_mode, in_cl(3));
    DEST_READY(118, parameter_one, from_ebp() /* 0 */);

    POSITION(119, 0, from_ebp() /* 10240 */);
    FIELD(119, actor_z_offset, in_ecx(0));
    DEST_READY(119, y, in_esi(0));
    DEST_READY(119, parameter_one, in_esi(0));
    DEST(119, parameter_two, in_esi(0));

    FIELD(120, actor_enabled, in_bh(4));
    FIELD(120, actor_board, in_cl(6));
    FIELD(120, actor_z_offset, in_esi(0));
    FIELD(120, actor_sequence_initial, in_ch(8));
    FIELD(120, actor_projectile_type, in_bl(1));
    FIELD(120, actor_profile, in_bh(2));
    FIELD(120, actor_mode, in_cl(3));
    DEST_READY(120, y, in_edi(0));
    DEST_READY(120, parameter_one, in_edi(0));
    DEST(120, parameter_two, in_edi(0));

    DEST(121, x, in_ebx(0));

    FIELD(122, actor_enabled, in_bh(4));
    FIELD(122, actor_board, in_cl(6));
    FIELD(122, actor_projectile_type, in_bl(1));
    FIELD(122, actor_profile, in_bh(2));
    FIELD(122, actor_mode, in_cl(5));
    WAYPOINT(122, in_bx(0));

    WAYPOINT(123, in_cx(0));
    DEST(123, parameter_one, in_edi(6400));
    DEST(123, parameter_two, in_ecx(-256));

    FIELD(124, actor_enabled, in_bh(4));
    FIELD(124, actor_board, in_cl(6));
    POSITION(124, 0, in_esi(9600));
    POSITION(124, 1, in_edi(-13312));
    FIELD(124, actor_z_offset, from_ebp() /* 0 */);
    FIELD(124, actor_sequence_initial, in_ch(8));
    FIELD(124, actor_projectile_type, in_bl(1));
    FIELD(124, actor_profile, in_bh(2));
    FIELD(124, actor_mode, in_cl(4));
    WAYPOINT(124, in_si(0));

    WAYPOINT(125, in_di(0));

    FIELD(126, actor_enabled, in_bh(4));
    FIELD(126, actor_board, in_cl(6));
    FIELD(126, actor_mode, in_cl(4));
    WAYPOINT(126, in_bx(0));
    DEST(126, y, from_ebp() /* -9088 */);

    FIELD_READY(127, actor_enabled, in_cl(4));
    POSITION(127, 0, in_esi(-6656));
    WAYPOINT(127, in_cx(0));
    DEST(127, parameter_one, in_esi(-5120));
    DEST(127, parameter_two, in_edi(-1280));

    FIELD(128, actor_enabled, in_bh(5));
    FIELD(128, actor_board, in_cl(6));
    FIELD(128, actor_projectile_type, in_bl(3));
    FIELD(128, actor_profile, in_bh(1));
    FIELD(128, actor_mode, in_cl(4));
    WAYPOINT(128, in_di(0));
    DEST_READY(128, x, from_ebp() /* 3072 */);

    WAYPOINT(129, in_cx(0));

    FIELD(130, actor_enabled, in_bh(5));
    FIELD(130, actor_board, in_cl(6));
    POSITION(130, 0, in_esi(-8192));
    POSITION(130, 1, in_edi(14848));
    FIELD(130, actor_z_offset, from_ebp() /* 0 */);
    FIELD(130, actor_sequence_initial, in_ch(16));
    FIELD(130, actor_projectile_type, in_bl(3));
    FIELD(130, actor_profile, in_bh(1));
    FIELD(130, actor_mode, in_cl(4));
    WAYPOINT(130, in_di(0));
    DEST(130, parameter_two, in_edi(-256));

    WAYPOINT(131, in_cx(0));
    DEST_READY(131, x, from_ebp() /* 4352 */);

    FIELD(146, actor_enabled, in_bh(0));
    FIELD(146, actor_board, in_cl(7));
    POSITION(146, 1, in_ecx(51968));
    FIELD(146, actor_z_offset, in_esi(0));
    FIELD(146, actor_sequence_initial, in_ch(16));
    FIELD(146, actor_projectile_type, in_bl(2));
    FIELD(146, actor_profile, in_bh(1));
    FIELD(146, actor_mode, in_cl(4));
    WAYPOINT(146, in_si(0));
    DEST(146, y, from_ebp() /* 51968 */);
    DEST(146, parameter_two, from_ebp() /* 51968 */);

    FIELD(147, actor_enabled, in_ch(0));
    POSITION(147, 0, in_esi(-3072));
    POSITION(147, 1, from_ebp() /* 51968 */);
    WAYPOINT(147, in_di(0));
    DEST_READY(147, x, in_esi(-3072));
    DEST(147, y, in_ecx(51968));
    DEST(147, parameter_two, in_ecx(51968));

    FIELD(148, actor_enabled, in_bh(4));
    FIELD(148, actor_board, in_cl(7));
    FIELD(148, actor_projectile_type, in_bl(1));
    FIELD(148, actor_profile, in_bh(2));
    FIELD(148, actor_mode, in_cl(4));
    WAYPOINT_READY(148, in_di(0));
    DEST_READY(148, x, from_ebp() /* 5248 */);

    FIELD_READY(149, actor_enabled, in_cl(4));
    WAYPOINT(149, in_cx(0));
    DEST(149, parameter_one, in_ebx(9856));
    DEST(149, parameter_two, in_ecx(50944));

    FIELD(150, actor_enabled, in_bh(4));
    FIELD(150, actor_board, in_cl(7));
    POSITION(150, 0, in_esi(10112));
    POSITION(150, 1, in_edi(44416));
    FIELD(150, actor_z_offset, from_ebp() /* 0 */);
    FIELD(150, actor_sequence_initial, in_ch(8));
    FIELD(150, actor_projectile_type, in_bl(1));
    FIELD(150, actor_profile, in_bh(2));
    FIELD(150, actor_mode, in_cl(4));
    WAYPOINT(150, in_si(0));
    DEST(150, parameter_two, in_edi(43392));

    WAYPOINT(151, in_di(0));
    DEST_READY(151, x, from_ebp() /* 14464 */);

    FIELD(152, actor_enabled, in_bh(4));
    FIELD(152, actor_board, in_cl(7));
    FIELD(152, actor_mode, in_cl(4));
    WAYPOINT(152, in_bx(0));
    DEST(152, parameter_two, in_ecx(49408));

    POSITION(153, 0, in_esi(-25088));
    WAYPOINT(153, in_cx(0));
    DEST(153, parameter_one, in_esi(-20096));
    DEST(153, parameter_two, in_edi(58240));

    FIELD(154, actor_enabled, in_bh(5));
    FIELD(154, actor_board, in_cl(7));
    FIELD(154, actor_projectile_type, in_bl(3));
    FIELD(154, actor_profile, in_bh(1));
    FIELD(154, actor_mode, in_cl(4));
    WAYPOINT(154, in_di(0));

    WAYPOINT(155, in_cx(0));

    FIELD(157, actor_enabled, in_bh(0));
    FIELD(157, actor_board, in_cl(7));
    POSITION(157, 0, in_esi(-20224));
    POSITION(157, 1, in_edi(29952));
    FIELD(157, actor_z_offset, from_ebp() /* 0 */);
    FIELD(157, actor_sequence_initial, in_ch(16));
    FIELD(157, actor_projectile_type, in_bl(2));
    FIELD(157, actor_profile, in_bh(1));
    FIELD(157, actor_mode, in_cl(3));
    DEST_READY(157, parameter_one, from_ebp() /* 0 */);

    FIELD(158, actor_enabled, in_ch(0));
    FIELD(158, actor_z_offset, in_ecx(0));
    DEST(158, parameter_two, in_esi(0));

    FIELD(159, actor_enabled, in_bh(0));
    FIELD(159, actor_board, in_cl(7));
    FIELD(159, actor_projectile_type, in_bl(2));
    FIELD(159, actor_profile, in_bh(1));
    FIELD(159, actor_mode, in_cl(4));
    WAYPOINT(159, in_bx(0));
    DEST(159, y, from_ebp() /* 36224 */);
    DEST(159, parameter_two, from_ebp() /* 36224 */);

    POSITION(160, 0, in_esi(-5504));
    WAYPOINT(160, in_si(0));
    DEST(160, parameter_one, in_esi(-5376));
    DEST(160, parameter_two, in_edi(41216));

    FIELD(161, actor_enabled, in_bh(5));
    FIELD(161, actor_board, in_cl(7));
    FIELD(161, actor_profile, in_bh(1));
    FIELD(161, actor_mode, in_cl(4));
    WAYPOINT(161, in_bx(0));

    WAYPOINT(162, in_si(0));
    DEST(162, parameter_one, in_ebx(10112));
    DEST(162, parameter_two, in_ecx(42752));

    FIELD(163, actor_enabled, in_bh(5));
    FIELD(163, actor_board, in_cl(7));
    FIELD(163, actor_profile, in_bh(1));
    FIELD(163, actor_mode, in_cl(4));
    WAYPOINT(163, in_bx(0));
    DEST(163, parameter_two, in_edi(44288));

    FIELD(164, actor_enabled, in_ch(0));
    WAYPOINT(164, in_cx(0));
    DEST_READY(164, x, from_ebp() /* -128 */);
    DEST_READY(164, parameter_one, from_ebp() /* -128 */);

    FIELD(165, actor_enabled, in_bh(0));
    FIELD(165, actor_board, in_cl(7));
    POSITION(165, 1, in_ecx(47488));
    FIELD(165, actor_z_offset, in_esi(0));
    FIELD(165, actor_projectile_type, in_bl(2));
    FIELD_READY(165, actor_mode, in_bl(2));
    WAYPOINT(165, in_si(0));
    DEST(165, x, in_edi(0));
    DEST(165, y, from_ebp() /* 0 */);
    DEST(165, parameter_one, in_ebx(0));
    DEST(165, parameter_two, in_ecx(0));

    FIELD(166, actor_enabled, in_ch(0));
    FIELD(166, actor_projectile_type, in_cl(2));
    FIELD(166, actor_mode, in_cl(2));
    WAYPOINT(166, in_di(0));
    DEST(166, x, in_ebx(0));
    DEST(166, y, in_ecx(0));
    DEST(166, parameter_one, in_esi(0));

    FIELD(209, actor_enabled, in_bh(0));
    FIELD(209, actor_board, in_cl(10));
    FIELD(209, actor_z_offset, in_ecx(0));
    FIELD(209, actor_projectile_type, in_bl(2));
    FIELD(209, saved_actor_lotag, in_cx(1381));
    FIELD(209, actor_profile, in_bh(1));
    FIELD(209, actor_mode, in_cl(4));
    WAYPOINT_READY(209, in_di(0));
    DEST_READY(209, x, from_ebp() /* -7424 */);
    DEST(209, y, in_edi(51968));
    DEST(209, parameter_two, in_edi(51968));

    FIELD(210, actor_z_offset, in_esi(0));
    FIELD(210, actor_projectile_type, in_cl(0));
    TILE(210, 0, in_di(2672));
    TILE(210, 1, in_di(2672));
    TILE(210, 2, in_di(2672));
    TILE(210, 3, in_di(2672));
    TILE(210, 4, in_di(2672));
    TILE(210, 5, in_di(2672));
    TILE(210, 6, in_di(2672));
    WAYPOINT(210, in_si(0));
    DEST(210, y, from_ebp() /* 44032 */);
    DEST_READY(210, parameter_two, from_ebp() /* 44032 */);

    FIELD(211, actor_enabled, in_bh(4));
    FIELD(211, actor_board, in_cl(10));
    FIELD(211, actor_profile, in_bh(2));
    FIELD(211, actor_mode, in_cl(4));
    WAYPOINT(211, in_di(0));
    DEST_READY(211, x, in_esi(-16512));
    DEST(211, parameter_two, in_edi(40192));

    POSITION(212, 0, from_ebp() /* -9344 */);
    WAYPOINT(212, in_cx(0));
    DEST(212, parameter_two, in_edi(36096));

    FIELD(177, actor_enabled, in_bh(0));
    FIELD(177, actor_board, in_cl(24));
    POSITION(177, 1, in_ecx(8064));
    FIELD(177, actor_z_offset, in_esi(0));
    FIELD(177, actor_sequence_initial, in_ch(16));
    FIELD(177, actor_projectile_type, in_bl(2));
    FIELD(177, actor_profile, in_bh(1));
    FIELD(177, actor_mode, in_cl(5));
    WAYPOINT(177, in_di(0));
    DEST(177, x, in_edi(-27008));
    DEST_READY(177, parameter_one, in_edi(-27008));
    DEST(177, parameter_two, in_ecx(-5632));

    FIELD(178, actor_enabled, in_ch(0));
    POSITION(178, 0, in_esi(-24448));
    POSITION(178, 1, in_edi(-6144));
    WAYPOINT(178, in_cx(0));
    DEST(178, x, in_ebx(-24448));
    DEST_READY(178, y, in_edi(-6144));
    DEST(178, parameter_one, in_ebx(-24448));
    DEST(178, parameter_two, in_edi(8448));

    FIELD(179, actor_enabled, in_bh(0));
    FIELD(179, actor_board, in_cl(24));
    FIELD(179, actor_sequence_initial, in_ch(16));
    FIELD(179, actor_projectile_type, in_bl(2));
    FIELD(179, actor_profile, in_bh(1));
    FIELD(179, actor_mode, in_cl(3));

    FIELD(180, actor_enabled, in_ch(0));
    FIELD(180, actor_profile, in_ch(1));
    FIELD(180, actor_mode, in_ch(1));
    WAYPOINT(180, in_cx(0));
    DEST(180, x, in_edi(0));
    DEST(180, y, from_ebp() /* 0 */);
    DEST(180, parameter_one, in_ebx(0));
    DEST(180, parameter_two, in_ebx(0));

    FIELD(181, actor_enabled, in_bh(0));
    FIELD(181, actor_board, in_cl(24));
    FIELD(181, actor_projectile_type, in_bl(2));
    FIELD_READY(181, actor_mode, in_bl(2));
    WAYPOINT(181, in_di(0));
    DEST(181, x, in_ebx(0));
    DEST(181, y, in_ecx(0));
    DEST(181, parameter_one, in_esi(0));

    FIELD(182, actor_projectile_type, in_cl(0));
    WAYPOINT(182, in_cx(0));
    DEST_READY(182, x, from_ebp() /* -20352 */);

    FIELD(183, actor_enabled, in_bh(2));
    FIELD(183, actor_board, in_cl(24));
    POSITION(183, 1, in_ecx(1024));
    FIELD(183, actor_z_offset, in_esi(0));
    FIELD(183, actor_sequence_initial, in_ch(16));
    FIELD(183, actor_projectile_type, in_bl(0));
    FIELD(183, actor_profile, in_bh(1));
    FIELD(183, actor_mode, in_cl(2));
    TILE(183, 1, in_cx(0));
    WAYPOINT_READY(183, in_cx(0));
    DEST(183, x, in_edi(0));
    DEST(183, y, from_ebp() /* 0 */);
    DEST(183, parameter_one, in_ebx(0));
    DEST_READY(183, parameter_two, in_ebx(0));

    FIELD_READY(184, actor_z_offset, from_ebp() /* 0 */);
    FIELD(184, actor_projectile_type, in_cl(0));
    DEST(184, x, in_ebx(0));
    DEST(184, y, in_ecx(0));
    DEST(184, parameter_one, in_esi(0));

    FIELD(185, actor_enabled, in_bh(5));
    FIELD(185, actor_board, in_cl(24));
    FIELD(185, actor_z_offset, in_esi(0));
    FIELD(185, actor_sequence_initial, in_ch(16));
    FIELD(185, actor_projectile_type, in_bl(3));
    FIELD(185, actor_profile, in_bh(1));
    FIELD(185, actor_mode, in_cl(4));
    TILE(185, 1, in_cx(0));
    WAYPOINT_READY(185, in_cx(0));
    DEST_READY(185, x, from_ebp() /* -640 */);

    WAYPOINT_READY(186, in_di(0));
    DEST_READY(186, parameter_one, in_edi(0));
    DEST(186, parameter_two, in_edi(0));

    FIELD(187, actor_enabled, in_bh(5));
    FIELD(187, actor_board, in_cl(24));
    FIELD(187, actor_z_offset, from_ebp() /* 0 */);
    FIELD(187, actor_projectile_type, in_bl(3));
    FIELD_READY(187, actor_mode, in_bl(3));
    TILE(187, 1, in_cx(0));
    DEST(187, x, in_ebx(0));

    FIELD(188, actor_z_offset, in_esi(0));
    WAYPOINT(188, in_bx(0));

    FIELD(189, actor_enabled, in_bh(4));
    FIELD(189, actor_board, in_cl(24));
    POSITION(189, 1, in_ecx(3072));
    FIELD(189, actor_z_offset, in_esi(0));
    FIELD(189, actor_health, in_cx(1000));
    FIELD(189, actor_projectile_type, in_bl(1));
    FIELD(189, actor_profile, in_bh(2));
    FIELD(189, actor_mode, in_cl(4));
    WAYPOINT(189, in_cx(0));
    DEST_READY(189, parameter_one, in_edi(18816));
    DEST(189, parameter_two, in_ecx(-1280));

    DEST_READY(190, x, from_ebp() /* 0 */);
    DEST_READY(190, y, from_ebp() /* 0 */);
    DEST_READY(190, parameter_one, from_ebp() /* 0 */);
    DEST(190, parameter_two, from_ebp() /* 0 */);

    FIELD(191, actor_enabled, in_bh(4));
    FIELD(191, actor_board, in_cl(24));
    FIELD(191, actor_profile, in_bh(2));
    FIELD(191, actor_mode, in_cl(1));
    WAYPOINT(191, in_di(0));
    DEST_READY(191, y, in_esi(0));
    DEST_READY(191, parameter_one, in_esi(0));
    DEST(191, parameter_two, in_esi(0));

    WAYPOINT(192, in_bx(0));
    DEST(192, y, from_ebp() /* 0 */);
    DEST_READY(192, parameter_one, in_edi(0));
    DEST_READY(192, parameter_two, in_edi(0));
}
