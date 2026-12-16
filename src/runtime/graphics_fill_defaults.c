/* Active and reset fill patterns start solid. */
#pragma pack(push, 1)
struct fill_defaults {
    unsigned char active[8], reset[8], enabled;
    unsigned short transparent;
};
#pragma pack(pop)
#pragma data_seg("CONST", "DATA")
struct fill_defaults graphics_fill_defaults = {
    {255,255,255,255,255,255,255,255}, {255,255,255,255,255,255,255,255}, 0, 1
};
#pragma data_seg()
