/* The horizontal owner keeps raw SI and retains the X vector in EBP. */
extern volatile short horizontal_lane_angle[16];

/* The owner supplies a genuine full X vector or product in EBP. */
extern long horizontal_lane_ebp(void);
#pragma aux horizontal_lane_ebp = "" value [ebp] modify exact [];

unsigned long horizontal_lane_input_index(unsigned long player,unsigned long quadrupled);
#pragma aux horizontal_lane_input_index parm [ebx] [edx] value [ecx] modify exact [ecx];
unsigned long horizontal_lane_input_index(unsigned long player,unsigned long quadrupled)
{
    return player+quadrupled;
}

unsigned long horizontal_lane_zero_x(void);
#pragma aux horizontal_lane_zero_x value [ebp];
unsigned long horizontal_lane_zero_x(void)
{
    return 0;
}

unsigned long horizontal_lane_cosine_product(unsigned long stride,unsigned long cosine);
#pragma aux horizontal_lane_cosine_product parm [ebx] [edi] value [ebp];
unsigned long horizontal_lane_cosine_product(unsigned long stride,unsigned long cosine)
{
    return stride*cosine;
}

/* The full EDX player slot is valid (0 through 15); the result is only DX. */
short horizontal_lane_angle_word(unsigned long player);
#pragma aux horizontal_lane_angle_word parm [edx] value [dx] modify exact [];
short horizontal_lane_angle_word(unsigned long player)
{
    return horizontal_lane_angle[player];
}

long horizontal_lane_project_x(void);
#pragma aux horizontal_lane_project_x value [ebp];
long horizontal_lane_project_x(void)
{
    return horizontal_lane_ebp()>>3;
}

unsigned long horizontal_lane_add_strafe(unsigned long sidestep);
#pragma aux horizontal_lane_add_strafe parm [ebx] value [ebp];
unsigned long horizontal_lane_add_strafe(unsigned long sidestep)
{
    return (unsigned long)horizontal_lane_ebp()+sidestep;
}

/* The clipmove ABI preserves the live X vector in EBP. */
long horizontal_lane_velocity_x(void);
#pragma aux horizontal_lane_velocity_x value [eax] modify exact [eax];
long horizontal_lane_velocity_x(void)
{
    return horizontal_lane_ebp()>>12;
}

long horizontal_lane_velocity_store_value(long velocity);
#pragma aux horizontal_lane_velocity_store_value parm [eax] value [edx] modify exact [edx];
long horizontal_lane_velocity_store_value(long velocity)
{
    return velocity;
}

long horizontal_lane_tagged_x(void);
#pragma aux horizontal_lane_tagged_x value [edx] modify exact [edx];
long horizontal_lane_tagged_x(void)
{
    return horizontal_lane_ebp();
}
