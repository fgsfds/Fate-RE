/* Replay recorded input and render the session until the quit key is pressed. */
#include "syncin.h"

extern unsigned char session_key_bindings[19], timer_enabled;
extern long frame_recording_mode, input_clock;
extern unsigned long last_tick;
extern short viewed_player, playback_first_player, playback_next_player[];
extern long playback_actor_clock, playback_frame_count, totalclock;
extern unsigned char playback_keys[], playback_player_mode[];
extern char playback_board_name[];
extern Input frame_recorded_input[], current_input[];

/* Both offsets are byte counts into packed Input arrays. EDX is reused
 * for the button word after the last read of the recorded frame. */
#define RECORDED_INPUT (*(Input *)((unsigned char *)frame_recorded_input + edx_value()))
#define LIVE_INPUT (*(Input *)((unsigned char *)current_input + eax_value()))

extern void prepare_loaded_board(const char *);
#pragma aux prepare_loaded_board parm [eax] modify exact [eax];
extern void initialize_board_entry(int);
#pragma aux initialize_board_entry parm [eax] modify exact [eax];
extern void reset_playback_timer(void);
#pragma aux reset_playback_timer modify exact [eax];
extern void snapshot_playback_input(void);
#pragma aux snapshot_playback_input modify exact [eax];
extern void process_playback_frame(void);
#pragma aux process_playback_frame modify exact [eax];
extern void render_playback_frame(int, long);
#pragma aux render_playback_frame parm [eax] [edx] modify exact [eax edx];

extern void uninitmultiplayers(void), shutdown_step_b(void), shutdown_step_d(void);
extern void shutdown_step_e(void), shutdown_engine(void), uninitgroupfile(void);
extern void playback_exit(int);
#pragma aux playback_exit "exit_" parm [eax] modify exact [eax];

/* Watcom saves EBX through EDI. The clock reset below also needs
 * EBP, which is outside the compiler's declared clobber set. */
extern void begin_playback(void);
#pragma aux begin_playback = "push ebp" modify exact [ebx ecx edx esi edi];
extern void end_playback(void);
#pragma aux end_playback = "pop ebp" modify exact [];
extern void playback_text_mode(int);
#pragma aux playback_text_mode = "int 10h" parm [eax] modify exact [eax];
extern long zero_playback_clocks(void);
#pragma aux zero_playback_clocks = "xor ebp,ebp" value [ebp] modify exact [];

/* Keep the original Watcom register assignments without emitting instructions. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];
extern long eax_value(void);
#pragma aux eax_value = value [eax] modify exact [];
extern long ebx_value(void);
#pragma aux ebx_value = value [ebx] modify exact [];
extern long ecx_value(void);
#pragma aux ecx_value = value [ecx] modify exact [];
extern long edx_value(void);
#pragma aux edx_value = value [edx] modify exact [];
extern long esi_value(void);
#pragma aux esi_value = value [esi] modify exact [];
extern long edi_value(void);
#pragma aux edi_value = value [edi] modify exact [];
extern short bx_value(void);
#pragma aux bx_value = value [bx] modify exact [];
extern short dx_value(void);
#pragma aux dx_value = value [dx] modify exact [];

#pragma aux uninitmultiplayers modify exact [eax ebx ecx edx];
#pragma aux shutdown_step_b modify exact [eax ebx ecx edx];
#pragma aux shutdown_step_d modify exact [eax ebx ecx edx];
#pragma aux shutdown_step_e modify exact [eax ebx ecx edx];
#pragma aux shutdown_engine modify exact [eax ebx ecx edx];
#pragma aux uninitgroupfile modify exact [eax ebx ecx edx];
extern void keep_incoming_edx(long);
#pragma aux keep_incoming_edx = parm [edx] modify exact [];
extern void keep_incoming_ebx(long);
#pragma aux keep_incoming_ebx = parm [ebx] modify exact [];

void run_recorded_session(void);
#pragma aux run_recorded_session modify exact [eax];

void run_recorded_session(void)
{
    long clock;
    short next;
    unsigned char timer, field;

    begin_playback();
    in_ebx(playback_frame_count);
    timer = in_ah(0);
    keep_incoming_edx(edx_value());
    in_edx(0);
    timer_enabled = timer;
    frame_recording_mode = edx_value();

check_quit:
    if (playback_keys[1])  /* Escape */
        goto shutdown;
check_clock:
    /* Replay one input frame per three elapsed simulation ticks. */
    if (in_eax(playback_actor_clock + 3) > totalclock)
        goto draw_frame;
    if (ebx_value() < playback_frame_count)
        goto start_inputs;
    prepare_loaded_board(playback_board_name);
    in_ebx(playback_first_player);
    goto check_player;
initialize_player:
    initialize_board_entry(in_eax(bx_value()));
    in_ebx(playback_next_player[ebx_value()]);
check_player:
    if (ebx_value() >= 0)
        goto initialize_player;
    reset_playback_timer();
    clock = zero_playback_clocks();
    keep_incoming_ebx(ebx_value());
    in_ebx(0);
    last_tick = clock;
    input_clock = clock;
start_inputs:
    in_esi(playback_first_player);
    in_edi(0);
    goto check_input;
copy_input:
    /* Records are five bytes per player. Each recorded frame reserves two records. */
    in_ecx(ebx_value());
    in_eax(edi_value());
    in_ecx(ecx_value() * 4);
    in_eax(eax_value() * 4);
    in_ecx(ecx_value() + ebx_value());
    in_eax(eax_value() + edi_value());
    in_ecx(ecx_value() * 2);
    in_edx(ecx_value() + eax_value());
    in_eax(in_eax(esi_value()) * sizeof(Input));
    field = in_cl(RECORDED_INPUT.forward);
    LIVE_INPUT.forward = field;
    field = in_cl(RECORDED_INPUT.strafe);
    in_edi(edi_value() + 1);
    LIVE_INPUT.strafe = field;
    field = in_cl(RECORDED_INPUT.turn);
    next = in_dx(RECORDED_INPUT.buttons);
    LIVE_INPUT.turn = field;
    in_esi(playback_next_player[esi_value()]);
    LIVE_INPUT.buttons = dx_value();
check_input:
    if (esi_value() >= 0)
        goto copy_input;
    snapshot_playback_input();
    process_playback_frame();
    in_ebx(ebx_value() + 1);
    goto check_clock;
draw_frame:
    /* 5 * 17 * 257 scales each tick to one third of a 16-bit interpolation step. */
    in_edx(totalclock);
    in_esi(playback_actor_clock);
    in_edx(edx_value() - esi_value());
    in_eax(in_eax(edx_value()) * 4 + edx_value());
    in_edx(eax_value());
    in_eax(eax_value() * 16 + edx_value());
    in_edx(eax_value());
    in_eax(eax_value() * 256);
    in_edx(edx_value() + eax_value());
    render_playback_frame(in_eax(viewed_player), edx_value());

    in_eax(0);
    in_al(session_key_bindings[15]);
    if (playback_keys[eax_value()] > 0) {
        field = in_cl(0);
        playback_keys[eax_value()] = field;
        next = in_ax(playback_next_player[in_eax(viewed_player)]);
        viewed_player = next;
        if (next < 0)
            viewed_player = in_ax(playback_first_player);
    }
    in_eax(0);
    in_al(session_key_bindings[14]);
    if (playback_keys[eax_value()] <= 0)
        goto check_quit;
    field = in_dl(0);
    playback_keys[eax_value()] = field;
    in_eax(viewed_player);
    ++playback_player_mode[eax_value()];
    keep_incoming_edx(edx_value());
    in_edx(0);
    in_dl(playback_player_mode[eax_value()]);
    if (edx_value() <= 3)
        goto check_quit;
    playback_player_mode[eax_value()] = 1;
    goto check_quit;
shutdown:
    uninitmultiplayers();
    shutdown_step_b();
    shutdown_step_d();
    shutdown_step_e();
    shutdown_engine();
    uninitgroupfile();
    playback_text_mode(3);
    playback_exit(0);
    end_playback();
}
