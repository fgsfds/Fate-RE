/* Graphics device callbacks in their original slot order. */
#pragma data_seg("CONST", "DATA")
extern void gfx_cb_70064(void);
extern void gfx_cb_700df(void);
extern void gfx_cb_700e0(void);
extern void gfx_cb_7015e(void);
extern void gfx_cb_701cb(void);
extern void gfx_cb_71dc5(void);
extern void gfx_cb_71dca(void);
extern void gfx_cb_71dd3(void);
extern void gfx_cb_71ddf(void);
extern void gfx_cb_71de4(void);
extern void gfx_cb_71ded(void);
extern void gfx_cb_71df6(void);
extern void gfx_cb_71dff(void);
extern void gfx_cb_71e08(void);
extern void gfx_cb_71e28(void);
extern void gfx_cb_71e47(void);
extern void gfx_cb_71e56(void);
extern void gfx_cb_71e65(void);
extern void gfx_cb_71e67(void);
extern void gfx_cb_71e7d(void);
extern void gfx_cb_71e7f(void);
extern void gfx_cb_71ebb(void);
extern void gfx_cb_71ecb(void);
extern void gfx_cb_71f63(void);
extern void gfx_cb_71f7e(void);
extern void gfx_cb_72059(void);
extern void gfx_cb_72085(void);
extern void gfx_cb_720db(void);
void (*graphics_cga_devices[3][20])(void) = {
    {
        gfx_cb_70064, gfx_cb_700df, gfx_cb_700df, gfx_cb_700df, gfx_cb_7015e,
        gfx_cb_71e08, gfx_cb_71df6, gfx_cb_71e28, gfx_cb_71de4, gfx_cb_71dd3,
        gfx_cb_71dc5, gfx_cb_71dca, gfx_cb_71ddf, gfx_cb_71e56, gfx_cb_71f63,
        gfx_cb_71f7e, gfx_cb_71e65, gfx_cb_71e7d, gfx_cb_72059, gfx_cb_720db,
    },
    {
        gfx_cb_70064, gfx_cb_700df, gfx_cb_700df, gfx_cb_700df, gfx_cb_700e0,
        gfx_cb_71e08, gfx_cb_71dff, gfx_cb_71e28, gfx_cb_71ded, gfx_cb_71dd3,
        gfx_cb_71dc5, gfx_cb_71dca, gfx_cb_71ddf, gfx_cb_71e47, gfx_cb_71ebb,
        gfx_cb_71ecb, gfx_cb_71e67, gfx_cb_71e7f, gfx_cb_72059, gfx_cb_72085,
    },
    {
        gfx_cb_701cb, gfx_cb_700df, gfx_cb_700df, gfx_cb_700df, 0,
        0, 0, 0, 0, 0,
        0, 0, 0, 0, 0,
        0, 0, 0, 0, 0,
    },
};
#pragma data_seg()
