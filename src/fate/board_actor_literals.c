/* Literal actor fields in startup order. The enclosing initializer supplies
 * the slot in AX or EBX. Each selected range computes EDX and stores one field. */
enum { ACTOR_SLOTS = 501 };
typedef struct { long x, y, parameter_one, parameter_two; } Destination;
typedef struct { short first, next; } Waypoint;
extern Destination startup_actor_destinations[ACTOR_SLOTS];
extern long startup_saved_actor_positions[3 * ACTOR_SLOTS];
extern Waypoint startup_actor_waypoints[ACTOR_SLOTS];

extern short slot_in_ax(short);
#pragma aux slot_in_ax = parm [ax] value [ax] modify exact [];
extern long slot_in_ebx(long);
#pragma aux slot_in_ebx = parm [ebx] value [ebx] modify exact [];
extern long slot_value(void);
#pragma aux slot_value = value [ebx] modify exact [];
extern long row_index(long);
#pragma aux row_index = parm [edx] value [edx] modify exact [];
/* A saved position occupies three consecutive longs. */
#define POSITION(slot, axis, value) do { \
    long index = row_index(slot_in_ebx(slot)); \
    index = row_index(index << 2); \
    index = row_index(index - slot_value()); \
    ((volatile long *)startup_saved_actor_positions)[index + (axis)] = (value); \
} while (0)
#define DESTINATION(slot, field, value) \
    ((volatile Destination *)((char *)&startup_actor_destinations + \
        row_index(sizeof(Destination) * (long)slot_in_ax(slot))))->field = (value)
#define WAYPOINT(slot, value) \
    ((volatile Waypoint *)startup_actor_waypoints)[row_index((long)slot_in_ax(slot))].first = (value)

void board_actor_literal_context(void)
{
    POSITION(104, 1, -17024);
    POSITION(105, 0, 8000);
    POSITION(105, 1, -16384);
    POSITION(106, 1, -16192);
    POSITION(107, 1, -12480);
    POSITION(108, 0, 8064);
    POSITION(108, 1, -13120);
    POSITION(109, 1, -13248);
    POSITION(110, 1, -25536);
    WAYPOINT(110, 89);
    POSITION(111, 0, 11392);
    POSITION(111, 1, -39808);
    WAYPOINT(111, 95);
    POSITION(112, 1, -19456);
    WAYPOINT(112, 100);
    POSITION(113, 1, 14080);
    POSITION(114, 0, -2048);
    POSITION(114, 1, 14080);
    POSITION(115, 1, 14080);
    POSITION(116, 1, -3072);
    DESTINATION(116, y, -3072);
    DESTINATION(116, parameter_two, -7680);
    POSITION(117, 0, 3328);
    POSITION(117, 1, -4608);
    WAYPOINT(117, 29);
    POSITION(118, 1, -9216);
    WAYPOINT(118, 33);
    POSITION(119, 1, 3840);
    DESTINATION(122, parameter_one, 17024);
    DESTINATION(122, parameter_two, 26752);
    DESTINATION(123, y, 15104);
    DESTINATION(124, y, -13312);
    DESTINATION(124, parameter_one, -896);
    DESTINATION(125, y, -2944);
    DESTINATION(125, parameter_one, 512);
    DESTINATION(125, parameter_two, -1108);
    DESTINATION(126, x, 8576);
    POSITION(127, 1, 6272);
    DESTINATION(127, y, 6272);
    DESTINATION(128, y, 1152);
    DESTINATION(128, parameter_one, 6656);
    DESTINATION(128, parameter_two, 5760);
    DESTINATION(129, x, 5888);
    DESTINATION(129, y, 896);
    DESTINATION(129, parameter_one, 2048);
    DESTINATION(129, parameter_two, 6272);
    DESTINATION(130, x, -8192);
    DESTINATION(130, parameter_one, -12288);
    DESTINATION(131, y, 17920);
    DESTINATION(131, parameter_one, 11776);
    DESTINATION(131, parameter_two, 27648);
    POSITION(146, 0, -7424);
    DESTINATION(146, x, -7424);
    DESTINATION(146, parameter_one, -3072);
    DESTINATION(147, parameter_one, -7424);
    DESTINATION(148, y, 49664);
    DESTINATION(148, parameter_one, 12544);
    DESTINATION(148, parameter_two, 47616);
    DESTINATION(149, x, 9344);
    DESTINATION(149, y, 37120);
    DESTINATION(150, x, 10112);
    DESTINATION(150, parameter_one, 1024);
    DESTINATION(151, y, 37504);
    DESTINATION(151, parameter_one, 4864);
    DESTINATION(151, parameter_two, 38784);
    DESTINATION(152, x, -15616);
    DESTINATION(152, y, 47360);
    DESTINATION(152, parameter_one, -17920);
    POSITION(153, 1, 54656);
    DESTINATION(153, x, -25088);
    DESTINATION(154, parameter_one, -23040);
    DESTINATION(154, parameter_two, 55168);
    DESTINATION(155, y, 57088);
    DESTINATION(155, parameter_one, -23296);
    DESTINATION(155, parameter_two, 54144);
    DESTINATION(159, x, -8704);
    DESTINATION(159, parameter_one, 1408);
    POSITION(160, 1, 29184);
    DESTINATION(160, x, -5504);
    DESTINATION(161, parameter_one, -9600);
    DESTINATION(161, parameter_two, 42240);
    DESTINATION(163, y, 41728);
    DESTINATION(163, parameter_one, 10112);
    DESTINATION(164, y, 44800);
    DESTINATION(164, parameter_two, 42112);
    POSITION(165, 0, -256);
    DESTINATION(209, parameter_one, -3072);
    DESTINATION(210, x, -1920);
    DESTINATION(210, parameter_one, -13056);
    POSITION(212, 1, 36096);
    DESTINATION(212, parameter_one, -1280);
    POSITION(177, 0, -27008);
    DESTINATION(177, y, 8064);
    DESTINATION(182, y, 2944);
    DESTINATION(182, parameter_two, -1664);
    POSITION(183, 0, -14464);
    DESTINATION(185, y, 6912);
    DESTINATION(185, parameter_two, -3072);
    DESTINATION(188, parameter_two, -6912);
    POSITION(189, 0, 18816);
    DESTINATION(189, y, 3072);
}
