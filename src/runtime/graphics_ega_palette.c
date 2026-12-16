/* EGA component bits and legacy colors in RGB order. */
#pragma data_seg("CONST", "DATA")
unsigned char ega_component_bits[] = {0,8,1,9};
unsigned char legacy_rgb_palette[][4] = {
    {0,0,0,0}, {0,0,42,0}, {0,42,0,0}, {0,42,42,0},
    {42,0,0,0}, {42,0,42,0}, {42,21,0,0}, {42,42,42,0},
    {21,21,21,0}, {21,21,63,0}, {21,63,21,0}, {21,63,63,0},
    {63,21,21,0}, {63,21,63,0}, {63,63,21,0}, {63,63,63,0}
};
#pragma data_seg()
