/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern unsigned char video_backend;
extern long shutdown_art_handle;
extern unsigned char *translucency_table;
extern long art_tile_cache;
extern void *software_framebuffer;
extern void *horizon_reciprocals, *horizon_aspect;
extern char *palookup[];

extern void kfree(void *buffer);
#pragma aux kfree parm [eax] modify exact [eax];
extern void shutdown_video_backend(void);
#pragma aux shutdown_video_backend modify exact [eax];
extern void shutdown_close_art(long handle);
#pragma aux shutdown_close_art parm [eax] modify exact [eax];
#ifndef FATE_ENGINE_UNIT
extern void finish_video_shutdown(void);
#pragma aux finish_video_shutdown aborts modify exact [];
#endif

extern unsigned outp(unsigned, unsigned);
#pragma intrinsic(outp)

/* Watcom loads full-width values for PIT writes and the backend test.
 * Keep the promotion in EAX. This binding emits no instructions. */
extern unsigned full_value(unsigned);
#pragma aux full_value = "" parm [eax] value [eax] modify exact [];

void shutdown_video_engine(void)
{
    long i;

    /* Set PIT channel zero to mode 3 and load the low and high bytes. */
    outp(0x43, full_value(0x36));
    outp(0x40, full_value(0xff));
    outp(0x40, full_value(0xff));

    if (full_value(video_backend) == 1)
        shutdown_video_backend();
    if (shutdown_art_handle != -1)
        shutdown_close_art(shutdown_art_handle);

    if (translucency_table) {
        kfree(translucency_table);
        translucency_table = 0;
    }
    if (art_tile_cache) {
        kfree((void *)art_tile_cache);
        art_tile_cache = 0;
    }
    if (software_framebuffer) {
        kfree(software_framebuffer);
        software_framebuffer = 0;
    }
    if (horizon_reciprocals) {
        kfree(horizon_reciprocals);
        horizon_reciprocals = 0;
    }
    if (horizon_aspect) {
        kfree(horizon_aspect);
        horizon_aspect = 0;
    }

    for (i = 0; i < 256; ++i) {
        if (palookup[i]) {
            kfree(palookup[i]);
            palookup[i] = 0;
        }
    }
#ifndef FATE_ENGINE_UNIT
    /* The grouped build shares this return with transmaskvline. */
    finish_video_shutdown();
#endif
}
