/* Graphics device callbacks in their original slot order. */
#pragma data_seg("CONST", "DATA")
extern void gfx_cb_70293(void);
extern void gfx_cb_702fb(void);
extern void gfx_cb_702fc(void);
extern void gfx_cb_71dc5(void);
extern void gfx_cb_71dca(void);
extern void gfx_cb_71dd3(void);
extern void gfx_cb_71ddf(void);
extern void gfx_cb_71ded(void);
extern void gfx_cb_71dff(void);
extern void gfx_cb_71e47(void);
extern void gfx_cb_71e67(void);
extern void gfx_cb_71e7f(void);
extern void gfx_cb_71ebb(void);
extern void gfx_cb_71ecb(void);
extern void gfx_cb_72059(void);
extern void gfx_cb_72085(void);
extern void gfx_cb_721f8(void);
extern void gfx_cb_7220a(void);
void (*graphics_hercules_device[1][20])(void) = {
    {
        gfx_cb_70293, gfx_cb_702fb, gfx_cb_702fb, gfx_cb_702fb, gfx_cb_702fc,
        gfx_cb_721f8, gfx_cb_71dff, gfx_cb_7220a, gfx_cb_71ded, gfx_cb_71dd3,
        gfx_cb_71dc5, gfx_cb_71dca, gfx_cb_71ddf, gfx_cb_71e47, gfx_cb_71ebb,
        gfx_cb_71ecb, gfx_cb_71e67, gfx_cb_71e7f, gfx_cb_72059, gfx_cb_72085,
    },
};
#pragma data_seg()
