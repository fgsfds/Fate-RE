/* Clip visible sprite columns to the upper and lower window boundaries. */
extern volatile long view_left, view_top;
extern const volatile short upper_window[], lower_window[];
extern volatile short upper_wall[], lower_wall_previous[];
extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long current_column(void);
#pragma aux current_column = "" value [ebp] modify exact [];
extern long current_base_y(void);
#pragma aux current_base_y = "" value [ebx] modify exact [];
extern short current_upper(void);
#pragma aux current_upper = "" value [cx] modify exact [];
extern short current_lower(void);
#pragma aux current_lower = "" value [si] modify exact [];
extern void clip_inputs(long, long);
#pragma aux clip_inputs = "" parm [edx] [eax] modify exact [];

void upper_sprite_column(void)
{
    long x = in_eax(view_left);
    long edge;
    x = in_eax((unsigned long)x + (unsigned long)current_column());
    edge = in_edx(upper_window[x]);
    edge = in_edx((unsigned long)edge - (unsigned long)view_top);
    clip_inputs(edge, current_upper());
}

void lower_sprite_clip(void)
{
    long x = in_eax(view_left);
    long edge, limit;
    x = in_eax((unsigned long)x + (unsigned long)current_column());
    edge = in_edx(lower_window[x]);
    limit = in_eax(current_lower());
    edge = in_edx((unsigned long)edge - (unsigned long)current_base_y());
    clip_inputs(edge, limit);
}

#pragma aux advance_column value [ebp];
long advance_column(void)
{
    return (unsigned long)current_column() + 1UL;
}

#pragma aux save_lower_bound parm [eax];
void save_lower_bound(long bound)
{
    lower_wall_previous[current_column()] = (short)bound;
}

#pragma aux keep_upper_bound parm [edx] [eax] value [eax];
long keep_upper_bound(long edge, long limit)
{
    if (edge > limit)
        limit = edge;
    return limit;
}

#pragma aux keep_lower_bound parm [edx] [eax] value [eax];
long keep_lower_bound(long edge, long limit)
{
    if (edge < limit)
        limit = edge;
    return limit;
}

#pragma aux save_upper_bound parm [eax];
void save_upper_bound(long bound)
{
    upper_wall[current_column()] = (short)bound;
}

#pragma aux more_columns parm [edi] value [eax];
int more_columns(long last)
{
    return current_column() <= last;
}
