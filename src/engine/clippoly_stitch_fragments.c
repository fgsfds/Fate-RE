/* Preserve two isolated clipped-polygon successor accesses. */
typedef unsigned long Dword;

extern Dword from_edx(void), from_esi(void);
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];

extern volatile Dword clipped_polygon_successor[];

Dword clippoly_successor_load(void)
{
    return clipped_polygon_successor[from_edx()];
}

void clippoly_successor_store(void)
{
    clipped_polygon_successor[from_edx()] = from_esi();
}
