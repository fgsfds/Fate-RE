typedef unsigned long U32;

extern volatile U32 new_frame_flag;
extern volatile U32 save_state_287e74;
extern U32 one_in_ecx(U32);
#pragma aux one_in_ecx = "" parm [ecx] value [ecx] modify exact [];

U32 nextpage_frame_tail(void);
#pragma aux nextpage_frame_tail value [esi] modify exact [ecx esi];

U32 nextpage_frame_tail(void)
{
    U32 one = one_in_ecx(1);
    U32 old_state = save_state_287e74;
    U32 next_state = old_state + one;
    new_frame_flag = one;
    save_state_287e74 = next_state;
    return next_state;
}
