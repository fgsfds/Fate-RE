/* Graphics device callbacks in their original slot order. */
#pragma data_seg("CONST", "DATA")
extern void gfx_cb_704d6(void);
extern void gfx_cb_70508(void);
extern void gfx_cb_70b1e(void);
extern void gfx_cb_70d0e(void);
extern void gfx_cb_70d0f(void);
extern void gfx_cb_70d14(void);
extern void gfx_cb_70d2b(void);
extern void gfx_cb_70d7d(void);
extern void gfx_cb_70ddd(void);
extern void gfx_cb_70e23(void);
extern void gfx_cb_70e2e(void);
extern void gfx_cb_71dc5(void);
extern void gfx_cb_71ddf(void);
extern void gfx_cb_72234(void);
extern void gfx_cb_7223b(void);
extern void gfx_cb_72242(void);
extern void gfx_cb_72271(void);
extern void gfx_cb_7231e(void);
extern void gfx_cb_72476(void);
extern void gfx_cb_724d4(void);
extern void gfx_cb_72547(void);
extern void gfx_cb_72646(void);
extern void gfx_cb_726f9(void);
extern void gfx_cb_72765(void);
extern void gfx_cb_7276a(void);
extern void gfx_cb_7277f(void);
extern void gfx_cb_72782(void);
extern void gfx_cb_72784(void);
extern void gfx_cb_7279a(void);
extern void gfx_cb_727b8(void);
extern void gfx_cb_727fa(void);
extern void gfx_cb_72828(void);
extern void gfx_cb_72831(void);
extern void gfx_cb_72854(void);
extern void gfx_cb_72a81(void);
extern void gfx_cb_72a86(void);
extern void gfx_cb_72a8b(void);
extern void gfx_cb_72aa4(void);
extern void gfx_cb_72abd(void);
extern void gfx_cb_72ad5(void);
extern void gfx_cb_72aed(void);
extern void gfx_cb_72b06(void);
extern void gfx_cb_72b1f(void);
extern void gfx_cb_72b38(void);
extern void gfx_cb_72b51(void);
extern void gfx_cb_72b6a(void);
extern void gfx_cb_72b82(void);
extern void gfx_cb_72bb3(void);
extern void gfx_cb_72beb(void);
extern void gfx_cb_72c23(void);
extern void gfx_cb_72c59(void);
extern void gfx_cb_72c87(void);
void (*graphics_banked_devices[5][20])(void) = {
    {
        gfx_cb_70b1e, gfx_cb_70d0e, gfx_cb_70d0e, gfx_cb_70d14, gfx_cb_70ddd,
        gfx_cb_72aed, gfx_cb_72abd, gfx_cb_72b06, gfx_cb_72ad5, gfx_cb_7276a,
        gfx_cb_71dc5, gfx_cb_72765, gfx_cb_71ddf, gfx_cb_72784, gfx_cb_72b82,
        gfx_cb_72bb3, gfx_cb_72beb, gfx_cb_72c23, gfx_cb_72c59, gfx_cb_72c87,
    },
    {
        gfx_cb_70b1e, gfx_cb_70d0e, gfx_cb_704d6, gfx_cb_70508, gfx_cb_70d2b,
        gfx_cb_72a81, gfx_cb_72234, gfx_cb_72a86, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_70b1e, gfx_cb_70d0e, gfx_cb_70d0e, gfx_cb_70d14, gfx_cb_70e23,
        gfx_cb_72b1f, gfx_cb_72abd, gfx_cb_72b38, gfx_cb_72ad5, gfx_cb_7276a,
        gfx_cb_71dc5, gfx_cb_72765, gfx_cb_71ddf, gfx_cb_72784, gfx_cb_72b82,
        gfx_cb_72bb3, gfx_cb_72beb, gfx_cb_72c23, gfx_cb_72c59, gfx_cb_72c87,
    },
    {
        gfx_cb_70b1e, gfx_cb_70d0e, gfx_cb_704d6, gfx_cb_70d0f, gfx_cb_70d7d,
        gfx_cb_72a8b, gfx_cb_72234, gfx_cb_72aa4, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_70b1e, gfx_cb_70d0e, gfx_cb_70d0e, gfx_cb_70d14, gfx_cb_70e2e,
        gfx_cb_72b51, gfx_cb_7277f, gfx_cb_72b6a, gfx_cb_72782, gfx_cb_7276a,
        gfx_cb_71dc5, gfx_cb_72765, gfx_cb_71ddf, gfx_cb_72784, gfx_cb_7279a,
        gfx_cb_727b8, gfx_cb_727fa, gfx_cb_72828, gfx_cb_72831, gfx_cb_72854,
    },
};
#pragma data_seg()
