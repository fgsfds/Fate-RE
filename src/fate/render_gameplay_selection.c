/* Select which connected player views enter the original split renderer. */
typedef union {
    unsigned long full;
    short low;
} RenderPlayerHome;

typedef struct {
    RenderPlayerHome player;
    long zoom, z, horizon, y, x;
    unsigned char viewport_homes[0x28];
    long winner, focus_y, focus_x, viewport_number;
    unsigned long interpolated_angle;
} RenderSelectionFrame;

typedef char selection_frame_size[sizeof(RenderSelectionFrame) == 0x54 ? 1 : -1];

extern volatile short player_count, first_player, next_player[16];
extern volatile unsigned char network_enabled, video_backend, player_in_split_view[16];
extern volatile long player_x[16], player_y[16], player_z[16], player_horizon[16];
extern volatile long previous_x[16], previous_y[16], previous_z[16], previous_horizon[16];
extern volatile short player_angle[16], previous_angle[16];
extern volatile long viewport_age[16];

extern long selection_eax(long), selection_ecx(long), selection_edx(long);
extern long selection_esi(long), selection_edi(long);
#pragma aux selection_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux selection_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux selection_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux selection_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux selection_edi = "" parm [edi] value [edi] modify exact [];
extern short selection_bx(short);
#pragma aux selection_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned char selection_bl(unsigned char), selection_cl(unsigned char), selection_dl(unsigned char);
#pragma aux selection_bl = "" parm [bl] value [bl] modify exact [];
#pragma aux selection_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux selection_dl = "" parm [dl] value [dl] modify exact [];

/* The private replay supplies the exact retained owner arithmetic here.
   It returns the signed dword consisting of bits 12..43 of dx²+dy². */
extern long selection_squared_distance12(long dx, long dy);
#pragma aux selection_squared_distance12 parm [eax] [esi] value [eax] modify exact [eax ebx edx esi edi];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define WRAP_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define WRAP_MUL(a, b) ((long)((unsigned long)(a) * (unsigned long)(b)))
#define SLOT_DWORD(array, offset) (*(volatile long *)((volatile unsigned char *)&(array) + (offset)))
#define MAP_ONLY (-32769L)
#define SINGLE_VIEW (-32770L)

/* Other returns carry the signed first-player link to the split loop. */
long render_gameplay_selection(long, volatile RenderSelectionFrame);
#pragma aux render_gameplay_selection parm caller [eax] [] value [eax] modify exact [eax ebx ecx edx esi edi];
long render_gameplay_selection(long mode, volatile RenderSelectionFrame frame)
{
    long count, slot, focus_x, focus_y, x, y, distance, divisor, offset;
    long result, score, best, increase, weight, remaining, zero;
    short angle;
    unsigned char selected;

    if (mode == 2)
        return MAP_ONLY;
    count = selection_eax(player_count);
    if (count <= 1)
        return SINGLE_VIEW;
    if (network_enabled != 0)
        return SINGLE_VIEW;
    if (video_backend != 2)
        goto select_all;

    slot = first_player;
    goto clear_check;
clear_view:
    player_in_split_view[slot] = selection_bl(0);
    slot = next_player[slot];
clear_check:
    if (slot >= 0)
        goto clear_view;

    slot = selection_eax(frame.player.low);
    player_in_split_view[selection_eax(slot)] = 1;
    focus_x = selection_edx(player_x[selection_eax(slot)]);
    focus_y = selection_eax(player_y[selection_eax(slot)]);
    frame.focus_y = focus_y;
    count = selection_eax(player_count);
    remaining = selection_eax((count >> 2) + 1);
    frame.focus_x = focus_x;
    frame.viewport_number = remaining;
    goto round_check;

score_round:
    best = selection_ecx((-2147483647L - 1L));
    slot = first_player;
    goto candidate_check;
score_candidate:
    if (player_in_split_view[slot] != 0)
        goto next_candidate;
    focus_x = selection_edi(frame.focus_x);
    focus_y = selection_edx(frame.focus_y);
    y = selection_esi(player_y[slot]);
    x = selection_eax(player_x[slot]);
    y = selection_esi(WRAP_SUB(y, focus_y));
    x = selection_eax(WRAP_SUB(x, focus_x));
    distance = selection_eax(selection_squared_distance12(x, y));
    divisor = selection_esi(distance);
    if (distance < 64)
        score = selection_edx(16384);
    else if (distance > 16384)
        score = selection_edx(64);
    else
        score = selection_edx(1048576L / divisor);

    offset = selection_eax((long)((unsigned long)slot << 2));
    score = selection_edx(WRAP_MUL(score, SLOT_DWORD(viewport_age, offset)));
    result = selection_esi(SLOT_DWORD(player_x, offset));
    if (result != SLOT_DWORD(previous_x, offset))
        goto moved;
    result = selection_esi(SLOT_DWORD(player_y, offset));
    if (result != SLOT_DWORD(previous_y, offset))
        goto moved;
    result = selection_esi(SLOT_DWORD(player_z, offset));
    if (result != SLOT_DWORD(previous_z, offset))
        goto moved;
    angle = selection_bx(player_angle[slot]);
    if (angle != previous_angle[slot])
        goto moved;
    result = selection_esi(SLOT_DWORD(player_horizon, offset));
    if (result == SLOT_DWORD(previous_horizon, offset))
        goto compare_score;
moved:
    score = selection_edx(WRAP_ADD(score, score));
compare_score:
    if (score > best) {
        best = selection_ecx(score);
        frame.winner = slot;
    }
next_candidate:
    slot = next_player[slot];
candidate_check:
    if (slot >= 0)
        goto score_candidate;

    slot = first_player;
    goto aging_check;
age_player:
    increase = selection_edx(viewport_age[slot] >> 3);
    weight = selection_edi(viewport_age[slot]);
    increase = selection_edx(increase + 1);
    viewport_age[slot] = selection_edi(WRAP_ADD(weight, increase));
    slot = next_player[slot];
aging_check:
    if (slot >= 0)
        goto age_player;

    slot = selection_eax(frame.winner);
    remaining = selection_esi(frame.viewport_number);
    zero = selection_ecx(0);
    remaining = selection_esi(WRAP_SUB(remaining, 1));
    viewport_age[selection_eax(slot)] = zero;
    selected = selection_cl(1);
    frame.viewport_number = remaining;
    player_in_split_view[selection_eax(slot)] = selected;
round_check:
    if (frame.viewport_number > 0)
        goto score_round;
    goto start_split;

select_all:
    selected = selection_dl(1);
    slot = first_player;
    goto select_check;
select_player:
    player_in_split_view[slot] = selected;
    slot = next_player[slot];
select_check:
    if (slot >= 0)
        goto select_player;

start_split:
    zero = selection_eax(0);
    slot = first_player;
    frame.viewport_number = zero;
    return slot;
}

/* Owner branch 0x2ca37 enters the original guard with EBP. */
extern long selection_live_ebp(void);
#pragma aux selection_live_ebp = "" value [ebp] modify exact [];
int render_gameplay_selection_visible(void);
#pragma aux render_gameplay_selection_visible value [eax] modify exact [eax];
int render_gameplay_selection_visible(void)
{
    return player_in_split_view[selection_live_ebp()] != 0;
}
