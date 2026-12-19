// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Project and shell-sort masked sprites before interleaving them with walls.
 * Watcom emits the full function. The shared exit restores the same stack
 * frame as the paired translucent column renderer.
 */
#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    char pal, clipdist, filler;
    unsigned char xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} spritetype;
#pragma pack()
extern spritetype tsprite[], tempsprite;
extern long vidoption, spritesortcnt, globalposx, globalposy, globalposz;
extern long cosglobalang, singlobalang, xdimen;
extern long spritesx[], spritesy[], xb1[], xb2[];
extern short maskwall[], maskwallcnt, thewall[];
extern long spritewallfront(spritetype *, long);
extern void drawsprite(long), drawmaskwall(short);
/* The normal Watcom clobber set also permits EAX here. */
extern void copybufbyte(const void *, void *, long);

#pragma aux dmulscale6 = \
    "imul ebx" "xchg esi, eax" "mov ebx, edx" "imul edi" \
    "add eax, esi" "adc edx, ebx" "shrd eax, edx, 6" \
    parm nomemory [eax][ebx][esi][edi] modify exact [eax ebx edx esi]
#pragma aux scale = "imul ebx" "idiv ecx" \
    parm nomemory [eax][ebx][ecx] modify exact [eax edx]
#pragma aux koutp = "out dx, al" parm [edx][eax] modify exact []
#pragma aux copybufbyte = \
    "test cl, 1" "jz skip1" "movsb" "skip1: shr ecx, 2" \
    "jnc skip2" "movsw" "skip2: rep movsd" \
    parm [esi][edi][ecx] modify [ecx esi edi]

/* The second sprite index reaches the address calculation in EAX.
 * This temporary constraint emits no instructions. */
extern long pair_index(long);
#pragma aux pair_index = "" parm nomemory [eax] value [eax] modify exact nomemory [];
/* WCC386 emits a conditional near branch to this external shared exit. */
extern void finish_mask_draw(void);
#pragma aux finish_mask_draw aborts modify exact [];

void drawmasks(void)
{
    long i, j, k, l, gap, xs, ys, zs, xp, yp;
    spritetype *s1, *s2, *st;

    if (vidoption > 0) koutp(0x3c4,2);
    for(i=spritesortcnt-1;i>=0;i--)
    {
        xs = tsprite[i].x-globalposx; ys = tsprite[i].y-globalposy;
        yp = dmulscale6(xs,cosglobalang,ys,singlobalang);
        if (yp > (4<<8))
        {
            xp = dmulscale6(ys,cosglobalang,-xs,singlobalang);
            spritesx[i] = scale(xp+yp,xdimen<<7,yp);
        }
        else if ((long)(tsprite[i].cstat&48) == 0)
        {
            spritesortcnt--;
            if (i != spritesortcnt)
            {
                copybufbyte(&tsprite[spritesortcnt],&tsprite[i],sizeof(spritetype));
                spritesx[i] = spritesx[spritesortcnt];
                spritesy[i] = spritesy[spritesortcnt];
            }
            continue;
        }
        spritesy[i] = yp;
    }

    st = &tempsprite;
    for(gap=spritesortcnt>>1;gap>0;gap>>=1)
        for(i=0;i<spritesortcnt-gap;i++)
            for(l=i;l>=0;l-=gap)
            {
                j = spritesy[l]-spritesy[l+gap];
                if (j < 0) break;
                s1 = &tsprite[l]; s2 = &tsprite[pair_index(l+gap)];
                if (j == 0)
                {
                    j = s1->statnum;
                    j -= s2->statnum;
                    if (j < 0) break;
                    if (j == 0)
                    {
                        if ((long)(s1->cstat&48) == 32)
                        {
                            j = s1->z-globalposz; k = s2->z-globalposz;
                            if ((long)(s2->cstat&48) != 32) k -= 256;
                            if ((j < 0) != (j < k)) break;
                        }
                        else if ((long)(s2->cstat&48) == 32)
                        {
                            j = s1->z-globalposz-256; k = s2->z-globalposz;
                            if ((k < 0) == (j > k)) break;
                        }
                    }
                }
                copybufbyte(s1,st,sizeof(spritetype));
                copybufbyte(s2,s1,sizeof(spritetype));
                copybufbyte(st,s2,sizeof(spritetype));
                zs = spritesx[l]; spritesx[l] = spritesx[l+gap]; spritesx[l+gap] = zs;
                zs = spritesy[l]; spritesy[l] = spritesy[l+gap]; spritesy[l+gap] = zs;
            }

    while ((spritesortcnt > 0) && (maskwallcnt > 0))
    {
        j = maskwall[maskwallcnt-1];
        if (spritewallfront(&tsprite[spritesortcnt-1],(long)thewall[j]) == 0)
            drawsprite(--spritesortcnt);
        else
        {
            k = -1;
            gap = 0;
            for(i=spritesortcnt-2;i>=0;i--)
                if ((xb1[j] <= (spritesx[i]>>8)) && ((spritesx[i]>>8) <= xb2[j]))
                    if (spritewallfront(&tsprite[i],(long)thewall[j]) == 0)
                    {
                        drawsprite(i);
                        tsprite[i].owner = -1;
                        k = i;
                        gap++;
                    }
            if (k >= 0)
            {
                for(i=k;i<spritesortcnt;i++)
                    if (tsprite[i].owner >= 0)
                    {
                        if (i > k)
                        {
                            copybufbyte(&tsprite[i],&tsprite[k],sizeof(spritetype));
                            spritesx[k] = spritesx[i];
                            spritesy[k] = spritesy[i];
                        }
                        k++;
                    }
                spritesortcnt -= gap;
            }
            drawmaskwall(--maskwallcnt);
        }
    }
    while (spritesortcnt > 0) drawsprite(--spritesortcnt);
    while (maskwallcnt > 0) drawmaskwall(--maskwallcnt);
    finish_mask_draw();
}
