// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* See docs/BUILD-SOURCE-REFERENCES.md for the VGA helpers. */
extern long qsetmode, ydim16, pageoffset, pow2long[];

extern void capture_out(unsigned, int);
#pragma aux capture_out = "out dx, al" parm [edx] [eax] modify exact [];
extern long readpixel(long);
#pragma aux readpixel = "mov al, byte ptr [edi]" parm nomemory [edi] value [eax] modify exact [eax];
#ifndef FATE_ENGINE_UNIT
extern long finish_planar_pixel(long);
#pragma aux finish_planar_pixel aborts parm [eax] modify exact [];
#endif

/* Read all four planes at the same aperture address. Each read
 * replaces AL. The one-bit mask ignores all higher bytes. */
long readpixel16(long p)
{
    long mask = pow2long[(p & 7) ^ 7];
    long color;

    /* The lower split screen starts back at the aperture base. */
    if (qsetmode == 480 && ydim16 <= 336 && p >= 640 * 336)
        p -= 640 * 336;
    else
        p += pageoffset;
    p >>= 3;

    capture_out(0x3ce, 4);
    capture_out(0x3cf, 0);
    color = (readpixel(p + 0xa0000) & mask) > 0;
    capture_out(0x3cf, 1);
    color += ((readpixel(p + 0xa0000) & mask) > 0) << 1;
    capture_out(0x3cf, 2);
    color += ((readpixel(p + 0xa0000) & mask) > 0) << 2;
    capture_out(0x3cf, 3);
    color += ((readpixel(p + 0xa0000) & mask) > 0) << 3;
#ifdef FATE_ENGINE_UNIT
    return color;
#else
    return finish_planar_pixel(color);
#endif
}

/* PCX capture, adapted from ENGINE.C. The active video mode stays fixed
 * during capture. The encoder reads one pixel ahead, even at the last
 * pixel. Both the framebuffer and the planar reader must allow that read. */
extern unsigned char pcx_header[], capture_buffer[], capture_palette16[];
extern long frameplace, chainplace;
extern char chainstat;
extern long presentation_width, presentation_height;
extern short capture_sequence;
extern int __cdecl open(const char *, int, ...);
extern int close(int);
extern int write(int, const void *, int);

/* Only AL from a port read is meaningful. Both writes consume AL and
 * the palette conversion truncates the shifted sample to one byte. */
extern unsigned read_port(unsigned);
#pragma aux read_port = "in al, dx" parm nomemory [edx] value [eax] modify exact [eax];
extern void write_word(unsigned, unsigned);
#pragma aux write_word = "out dx, ax" parm [edx] [eax] modify exact [];
/* The Build PRAGMAS.H multiplication helper for 640 = 5 << 7. */
extern long mul5(long);
#pragma aux mul5 = "lea eax,[eax+eax*4]" parm nomemory [eax] value [eax] modify exact nomemory [eax];

#define FLUSH_IF_FULL() do { \
    if (used == 4096) { \
        used = 0; \
        if (write(file, capture_buffer, 4096) < 4096) { \
            close(file); \
            result = -1; \
            goto done; \
        } \
    } \
} while (0)

#ifndef FATE_ENGINE_UNIT
/* The shared five-register epilogue expects the caller to discard its
 * local frame and deliver the result in EAX. */
extern void ceiling_sprite_restore_registers(int);
#pragma aux ceiling_sprite_restore_registers aborts parm [eax] modify exact [];
extern void release_capture_frame(void);
#pragma aux release_capture_frame = "add esp, 18h" modify exact [];
#endif

int screencapture(char *filename, unsigned char inverse)
{
    int result;
    unsigned char *ptr;
    long file, i, used, p, color, next, length, size, width;

    filename[4] = (capture_sequence / 1000) % 10 + '0';
    filename[5] = (capture_sequence / 100) % 10 + '0';
    filename[6] = (capture_sequence / 10) % 10 + '0';
    filename[7] = capture_sequence % 10 + '0';
    file = open(filename, 0x261, 0x80);
    if (file == -1) {
        result = -1;
        goto done;
    }

    if (qsetmode == 200) {
        pcx_header[8] = (presentation_width - 1) & 255;
        pcx_header[9] = ((presentation_width - 1) >> 8) & 255;
        pcx_header[10] = (presentation_height - 1) & 255;
        pcx_header[11] = ((presentation_height - 1) >> 8) & 255;
        pcx_header[12] = presentation_width & 255;
        pcx_header[13] = (presentation_width >> 8) & 255;
        pcx_header[14] = presentation_height & 255;
        pcx_header[15] = (presentation_height >> 8) & 255;
        pcx_header[66] = presentation_width & 255;
        pcx_header[67] = (presentation_width >> 8) & 255;
    } else {
        pcx_header[8] = (640 - 1) & 255;
        pcx_header[9] = ((640 - 1) >> 8) & 255;
        pcx_header[10] = (qsetmode - 1) & 255;
        pcx_header[11] = ((qsetmode - 1) >> 8) & 255;
        pcx_header[12] = 640 & 255;
        pcx_header[13] = (640 >> 8) & 255;
        pcx_header[14] = qsetmode & 255;
        pcx_header[15] = (qsetmode >> 8) & 255;
        pcx_header[66] = 640 & 255;
        pcx_header[67] = (640 >> 8) & 255;
    }
    write(file, pcx_header, 128);

    if (qsetmode == 200) {
        if (chainstat) ptr = (unsigned char *)chainplace;
        else ptr = (unsigned char *)frameplace;
        size = presentation_width * presentation_height;
        width = presentation_width;
    } else {
        size = mul5(qsetmode) << 7;
        width = 640;
    }

    used = 0;
    p = 0;
    /* In chained mode each group of four pixels shares one address.
     * Select its read plane before sampling a pixel. */
    while (p < size) {
        capture_out(0x61, read_port(0x61) | 3);
        if (qsetmode == 200) {
            if (chainstat) {
                write_word(0x3ce, 4 + ((p & 3) << 8));
                color = *ptr;
                p++;
                if (!(p & 3)) ptr++;
            } else {
                color = *ptr;
                p++;
                ptr++;
            }
        } else {
            color = readpixel16(p);
            p++;
            if ((unsigned)inverse == 1 && ((color & 7) == 0 || (color & 7) == 7)) color ^= 15;
        }
        length = 1;
        if (qsetmode == 200) {
            if (chainstat) {
                write_word(0x3ce, 4 + ((p & 3) << 8));
                next = *ptr;
            } else next = *ptr;
        } else {
            next = readpixel16(p);
            if ((unsigned)inverse == 1 && ((next & 7) == 0 || (next & 7) == 7)) next ^= 15;
        }
        /* PCX runs are at most 63 pixels and stop at scanline boundaries. */
        while (next == color && p < size && length < 63 && (p % width) != 0) {
            length++;
            if (qsetmode == 200) {
                if (chainstat) {
                    p++;
                    if (!(p & 3)) ptr++;
                    write_word(0x3ce, 4 + ((p & 3) << 8));
                    next = *ptr;
                } else {
                    p++;
                    ptr++;
                    next = *ptr;
                }
            } else {
                p++;
                next = readpixel16(p);
                if ((unsigned)inverse == 1 && ((next & 7) == 0 || (next & 7) == 7)) next ^= 15;
            }
        }
        capture_out(0x61, read_port(0x61) & 252);
        if (length > 1 || color >= 0xc0) {
            capture_buffer[used++] = length | 0xc0;
            FLUSH_IF_FULL();
        }
        capture_buffer[used++] = color;
        FLUSH_IF_FULL();
    }

    capture_buffer[used++] = 0x0c; /* PCX palette marker */
    FLUSH_IF_FULL();
    if (qsetmode == 200) {
        capture_out(0x3c7, 0);
        for (i = 0; i < 768; i++) {
            capture_buffer[used++] = read_port(0x3c9) << 2;
            FLUSH_IF_FULL();
        }
    } else {
        for (i = 0; i < 768; i++) {
            if (i < 48) capture_buffer[used++] = capture_palette16[i] << 2;
            else capture_buffer[used++] = 0;
            FLUSH_IF_FULL();
        }
    }

    if (used > 0 && write(file, capture_buffer, used) < used) {
        close(file);
        result = -1;
        goto done;
    }
    close(file);
    capture_sequence++;
    result = 0;
done:
#ifdef FATE_ENGINE_UNIT
    return result;
#else
    release_capture_frame();
    ceiling_sprite_restore_registers(result);
#endif
}
