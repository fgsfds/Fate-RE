/* Ordinary C accumulation operations with historical register ABIs. */
#pragma code_seg("HGTACC")
unsigned long add_menu_height(unsigned long total, unsigned long increment);
#pragma aux add_menu_height parm [esi] [eax] value [esi] modify exact [esi];
unsigned long add_menu_height(unsigned long total, unsigned long increment)
{
    return total + increment;
}

#pragma code_seg("HGTFONT")
extern long menu_row_height[3];
unsigned long add_menu_font_height(unsigned long total, long font);
#pragma aux add_menu_font_height parm [esi] [eax] value [esi] modify exact [esi];
unsigned long add_menu_font_height(unsigned long total, long font)
{
    return total + (unsigned long)menu_row_height[font];
}
