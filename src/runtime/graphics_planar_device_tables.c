/* Graphics device callbacks in their original slot order. */
#pragma data_seg("CONST", "DATA")
extern void gfx_cb_7037c(void);
extern void gfx_cb_704d5(void);
extern void gfx_cb_704d6(void);
extern void gfx_cb_704fb(void);
extern void gfx_cb_70508(void);
extern void gfx_cb_7052c(void);
extern void gfx_cb_70539(void);
extern void gfx_cb_7058e(void);
extern void gfx_cb_7059a(void);
extern void gfx_cb_705f7(void);
extern void gfx_cb_706a1(void);
extern void gfx_cb_706a2(void);
extern void gfx_cb_70708(void);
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
extern void gfx_cb_72220(void);
extern void gfx_cb_72225(void);
extern void gfx_cb_7222a(void);
extern void gfx_cb_7222f(void);
extern void gfx_cb_72234(void);
extern void gfx_cb_7223b(void);
extern void gfx_cb_72242(void);
extern void gfx_cb_72257(void);
extern void gfx_cb_7225f(void);
extern void gfx_cb_72271(void);
extern void gfx_cb_7229f(void);
extern void gfx_cb_72307(void);
extern void gfx_cb_7231e(void);
extern void gfx_cb_72422(void);
extern void gfx_cb_7245e(void);
extern void gfx_cb_72476(void);
extern void gfx_cb_724cd(void);
extern void gfx_cb_724d4(void);
extern void gfx_cb_7253e(void);
extern void gfx_cb_72547(void);
extern void gfx_cb_725f7(void);
extern void gfx_cb_72642(void);
extern void gfx_cb_72646(void);
extern void gfx_cb_72683(void);
extern void gfx_cb_726f5(void);
extern void gfx_cb_726f9(void);
extern void gfx_cb_72765(void);
extern void gfx_cb_7276a(void);
extern void gfx_cb_7276f(void);
extern void gfx_cb_72777(void);
extern void gfx_cb_7277f(void);
extern void gfx_cb_72782(void);
extern void gfx_cb_72784(void);
extern void gfx_cb_7279a(void);
extern void gfx_cb_727b8(void);
extern void gfx_cb_727fa(void);
extern void gfx_cb_72828(void);
extern void gfx_cb_72831(void);
extern void gfx_cb_72854(void);
void (*graphics_planar_devices[8][20])(void) = {
    {
        gfx_cb_7037c, gfx_cb_704d5, gfx_cb_704d6, gfx_cb_70508, gfx_cb_70539,
        gfx_cb_7222a, gfx_cb_72234, gfx_cb_7222f, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_7037c, gfx_cb_704d5, gfx_cb_704d6, gfx_cb_70508, gfx_cb_7058e,
        gfx_cb_72220, gfx_cb_72234, gfx_cb_72225, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_7037c, gfx_cb_704d5, gfx_cb_704d6, gfx_cb_70508, gfx_cb_7059a,
        gfx_cb_72220, gfx_cb_72234, gfx_cb_72225, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72257, gfx_cb_724cd,
        gfx_cb_7253e, gfx_cb_72307, gfx_cb_7245e, gfx_cb_72642, gfx_cb_726f5,
    },
    {
        gfx_cb_7037c, gfx_cb_704d5, gfx_cb_704d6, gfx_cb_70508, gfx_cb_7058e,
        gfx_cb_72220, gfx_cb_72234, gfx_cb_72225, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_704d5, gfx_cb_704d5, gfx_cb_704fb, gfx_cb_7052c, gfx_cb_7059a,
        gfx_cb_72220, gfx_cb_72234, gfx_cb_72225, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_7225f, gfx_cb_724cd,
        gfx_cb_7253e, gfx_cb_7229f, gfx_cb_72422, gfx_cb_725f7, gfx_cb_72683,
    },
    {
        gfx_cb_705f7, gfx_cb_706a1, gfx_cb_706a1, gfx_cb_706a1, gfx_cb_706a2,
        gfx_cb_72220, gfx_cb_71dff, gfx_cb_72225, gfx_cb_71ded, gfx_cb_71dd3,
        gfx_cb_71dc5, gfx_cb_71dca, gfx_cb_71ddf, gfx_cb_71e47, gfx_cb_71ebb,
        gfx_cb_71ecb, gfx_cb_71e67, gfx_cb_71e7f, gfx_cb_72059, gfx_cb_72085,
    },
    {
        gfx_cb_705f7, gfx_cb_706a1, gfx_cb_704d6, gfx_cb_70508, gfx_cb_7058e,
        gfx_cb_72220, gfx_cb_72234, gfx_cb_72225, gfx_cb_7223b, gfx_cb_72242,
        gfx_cb_72242, gfx_cb_72242, gfx_cb_72242, gfx_cb_72271, gfx_cb_724d4,
        gfx_cb_72547, gfx_cb_7231e, gfx_cb_72476, gfx_cb_72646, gfx_cb_726f9,
    },
    {
        gfx_cb_705f7, gfx_cb_706a1, gfx_cb_706a1, gfx_cb_706a1, gfx_cb_70708,
        gfx_cb_7276f, gfx_cb_7277f, gfx_cb_72777, gfx_cb_72782, gfx_cb_7276a,
        gfx_cb_71dc5, gfx_cb_72765, gfx_cb_71ddf, gfx_cb_72784, gfx_cb_7279a,
        gfx_cb_727b8, gfx_cb_727fa, gfx_cb_72828, gfx_cb_72831, gfx_cb_72854,
    },
};
#pragma data_seg()
