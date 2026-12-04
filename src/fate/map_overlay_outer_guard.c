extern long from_eax(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern void map_overlay_cont_outer_sector(void);
#pragma aux map_overlay_cont_outer_sector parm [] aborts modify exact [];
void overlay_outer_sector_nonempty(void);
#pragma aux overlay_outer_sector_nonempty parm [] modify exact [];
void overlay_outer_sector_nonempty(void)
{
    if (from_eax() > from_ebp())
        map_overlay_cont_outer_sector();
}
