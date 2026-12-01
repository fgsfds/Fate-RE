typedef unsigned long Dword;
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned short from_dx(void), from_si(void);
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
extern unsigned char from_dl(void), from_dh(void);
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];
extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux edi = parm [edi] modify exact [];
extern void dx(unsigned short), dl(unsigned char), dh(unsigned char);
#pragma aux dx = parm [dx] modify exact [];
#pragma aux dl = parm [dl] modify exact [];
#pragma aux dh = parm [dh] modify exact [];
extern const volatile short listener_index, preview_sprite[], preview_angle[], preview_previous_angle[], preview_sector[];
extern const volatile short weapon_tile, weapon_x_offset, weapon_y_offset;
extern const volatile Dword preview_x[], preview_y[], preview_z[], preview_horizon[], preview_phase[];
extern const volatile Dword preview_previous_x[], preview_previous_y[], preview_previous_z[], preview_previous_horizon[], preview_previous_phase[];
extern const volatile Dword preview_scale, preview_frames[];
extern volatile unsigned char preview_sprite_flags[];
extern const volatile unsigned char preview_input[];
extern const volatile signed char preview_input_a[], preview_input_b[], preview_input_c[], preview_sector_shade[];
extern void preview_to_tile(void), preview_to_screen(void), preview_overlay(void);
#pragma aux preview_to_tile "setviewtotile_" parm [] modify exact [eax ebx ecx edx];
#pragma aux preview_to_screen "setviewback_" parm [] modify exact [eax ebx ecx edx];
#pragma aux preview_overlay "draw_weapon_overlay_" parm [] modify exact [eax ebx ecx edx];
extern void push_word(Dword);
#pragma aux push_word = "" parm routine [] modify exact [];

Dword preview_begin_tile(void);
#pragma aux preview_begin_tile value [edi] modify exact [eax ebx ecx edx edi];
Dword preview_begin_tile(void)
{
    ebx(320);
    edx(200);
    eax(4094);
    preview_to_tile();
    return from_eax();
}

void preview_hide_player_sprite(void);
#pragma aux preview_hide_player_sprite modify exact [eax ecx edx edi];
void preview_hide_player_sprite(void)
{
    ecx(listener_index);
    eax(preview_sprite[from_ecx()]);
    eax(from_eax() * 44);
    dl(preview_sprite_flags[from_eax()]);
    dl(from_dl() | 128);
    edi(preview_previous_x[from_ecx()]);
    preview_sprite_flags[from_eax()] = from_dl();
}

void preview_prepare_x(void);
#pragma aux preview_prepare_x modify exact [eax ebx];
void preview_prepare_x(void)
{
    eax(preview_x[from_ecx()]);
    ebx(preview_scale);
    eax(from_eax() - from_edi());
}


void preview_prepare_y(void);
#pragma aux preview_prepare_y modify exact [eax ecx edx];
void preview_prepare_y(void)
{
    edx(preview_previous_x[from_ecx()]);
    ecx(listener_index);
    edx(from_edx() + from_eax());
    eax(preview_y[from_ecx()]);
}

Dword preview_read_previous_y(void);
#pragma aux preview_read_previous_y value [ebp] modify exact [];
Dword preview_read_previous_y(void)
{
    return preview_previous_y[from_ecx()];
}

typedef struct { Dword x, reserved; } PreviewX;
void preview_save_x(volatile PreviewX);
#pragma aux preview_save_x modify exact [eax ebx];
void preview_save_x(volatile PreviewX frame)
{
    ebx(preview_scale);
    eax(from_eax() - from_ebp());
    frame.x = from_edx();
}

void preview_read_listener(void);
#pragma aux preview_read_listener modify exact [ecx];
void preview_read_listener(void)
{
    ecx(listener_index);
}

Dword preview_finish_y(void);
#pragma aux preview_finish_y value [ebp] modify exact [];
Dword preview_finish_y(void)
{
    return from_ebp() + from_eax();
}

void preview_prepare_z(void);
#pragma aux preview_prepare_z modify exact [eax ebx edx];
void preview_prepare_z(void)
{
    eax(preview_z[from_ecx()]);
    edx(preview_previous_z[from_ecx()]);
    ebx(preview_scale);
    eax(from_eax() - from_edx());
}

#pragma code_seg("PVHORIZ")
void preview_prepare_horizon(void);
#pragma aux preview_prepare_horizon modify exact [eax ebx ecx edx edi];
void preview_prepare_horizon(void)
{
    edi(preview_previous_z[from_ecx()]);
    ecx(listener_index);
    edi(from_edi() + from_eax());
    eax(preview_horizon[from_ecx()]);
    edx(preview_previous_horizon[from_ecx()]);
    ebx(preview_scale);
    eax(from_eax() - from_edx());
}

#pragma code_seg("_TEXT")
void preview_finish_horizon(void);
#pragma aux preview_finish_horizon modify exact [eax edx];
void preview_finish_horizon(void)
{
    edx(preview_previous_horizon[from_ecx()]);
    edx(from_edx() + from_eax());
    eax(listener_index);
}

#pragma code_seg("PVPHASE")
void preview_prepare_phase(void);
#pragma aux preview_prepare_phase modify exact [eax ebx ecx edx];
void preview_prepare_phase(void)
{
    ecx(preview_phase[from_eax()]);
    edx(preview_previous_phase[from_eax()]);
    eax(from_ecx());
    ebx(preview_scale);
    eax(from_eax() - from_edx());
}

#pragma code_seg("_TEXT")
void preview_prepare_angle(void);
#pragma aux preview_prepare_angle modify exact [eax ebx ecx edx];
void preview_prepare_angle(void)
{
    ecx(listener_index);
    eax(preview_angle[from_ecx()]);
    edx(preview_previous_angle[from_ecx()]);
    eax(from_eax() + 1024);
    eax(from_eax() - from_edx());
    eax(from_eax() & 2047);
    ebx(preview_scale);
    eax(from_eax() - 1024);
}

void preview_finish_angle(void);
#pragma aux preview_finish_angle modify exact [eax edx];
void preview_finish_angle(void)
{
    dx(preview_previous_angle[from_ecx()]);
    edx(from_edx() + from_eax());
    eax(listener_index);
    eax(preview_sector[from_eax()]);
}

void preview_push_weapon_y(void);
#pragma aux preview_push_weapon_y modify exact [eax];
void preview_push_weapon_y(void)
{
    eax(weapon_y_offset);
    push_word(from_eax());
}

void preview_push_weapon_x(void);
#pragma aux preview_push_weapon_x modify exact [eax ebx];
void preview_push_weapon_x(void)
{
    eax(weapon_x_offset);
    ebx(listener_index);
    push_word(from_eax());
}

Dword preview_draw_weapon(void);
#pragma aux preview_draw_weapon value [edi] modify exact [eax ebx ecx edx edi];
Dword preview_draw_weapon(void)
{
    eax(from_ebx());
    eax(from_eax() << 2);
    eax(from_eax() + from_ebx());
    dx(*(const volatile unsigned short *)(preview_input + from_eax()));
    dl(0);
    dh(from_dh() & 1);
    edi(preview_input_a[from_eax()]);
    ecx((short)from_dx());
    edx(preview_input_c[from_eax()]);
    eax(preview_input_b[from_eax()]);
    edi(from_edi() | from_edx());
    ebx(preview_sector[from_ebx()]);
    edi(from_edi() | from_eax());
    eax(from_ebx());
    eax(from_eax() << 2);
    eax(from_eax() + from_ebx());
    ebx(from_edi());
    edx(preview_sector_shade[from_eax() * 8]);
    eax(weapon_tile);
    preview_overlay();
    return from_eax();
}

void preview_finish(void);
#pragma aux preview_finish modify exact [eax ebx ecx edx];
void preview_finish(void)
{
    eax(listener_index);
    eax(preview_sprite[from_eax()]);
    eax(from_eax() * 44);
    preview_sprite_flags[from_eax()] &= 127;
    preview_to_screen();
    eax((short)from_si());
    edx(preview_frames[from_eax()]);
    *(volatile Dword *)(from_edx() + 7) = 4094;
    eax(preview_frames[from_eax()]);
    *(volatile Dword *)(from_eax() + 11) = 24576;
}

void preview_horizon_slot(void);
#pragma aux preview_horizon_slot modify exact [ebx];
void preview_horizon_slot(void)
{
    volatile Dword horizon = from_edx();
    ebx(horizon);
}

void preview_push_room_arguments(void);
#pragma aux preview_push_room_arguments modify exact [ecx edx];
void preview_push_room_arguments(void)
{
    push_word(from_eax());
    ecx((short)from_dx());
    edx(from_ebp());
    push_word(from_ebx());
}

extern void preview_rooms(void), preview_masks(void);
#pragma aux preview_rooms "drawrooms_" parm [] modify exact [eax ebx ecx edx];
#pragma aux preview_masks "drawmasks_" parm [] modify exact [eax ebx ecx edx];
typedef struct { Dword outgoing[2], x; } PreviewRoomStack;
Dword preview_draw_rooms(volatile PreviewRoomStack);
#pragma aux preview_draw_rooms value [edi] modify exact [eax ebx ecx edx edi];
Dword preview_draw_rooms(volatile PreviewRoomStack frame)
{
    eax(frame.x);
    ebx(from_edi());
    preview_rooms();
    preview_masks();
    return from_eax();
}
