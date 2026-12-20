// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Sector triggers, moving geometry and linked player sprites. */
#define TICSPERFRAME 3
#define EYEHEIGHT 8192

#pragma pack(1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning, visibility, filler;
    short lotag, hitag, extra;
} Sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} Wall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    short ang;
    short owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
#pragma pack()

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];

extern Sector sector[];
extern Wall wall[];
extern Sprite sprite[];
extern short connecthead, connectpoint2[], cursectnum[], ocursectnum[];
extern short ang[], playersprite[];
extern short headspritesect[], nextspritesect[], sintable[];
extern long posx[], posy[], posz[], lockclock;
extern signed char current_board;

extern char door_close_sound[];
extern short warpsectorlist[], warpsectorcnt, turnspritelist[], turnspritecnt;
extern short xpanningsectorlist[], xpanningsectorcnt, ypanningwalllist[], ypanningwallcnt;
extern short floorpanninglist[], floorpanningcnt;

extern short dragsectorlist[], dragxdir[], dragydir[], dragsectorcnt;
extern long dragx1[], dragy1[], dragx2[], dragy2[], dragfloorz[];

extern short swingcnt, swingwall[][5], swingsector[];
extern short swingangopen[], swingangclosed[], swingangopendir[];
extern short swingang[], swinganginc[];
extern long swingx[][8], swingy[][8];

extern short revolvesector[], revolveang[], revolvecnt;
extern long revolvex[][16], revolvey[][16], revolvepivotx[], revolvepivoty[];

extern short subwaytracksector[][128], subwaynumsectors[], subwaytrackcnt;
extern long subwaystop[][8], subwaystopcnt[];
extern long subwaytrackx1[], subwaytracky1[], subwaytrackx2[], subwaytracky2[];
extern long subwayx[], subwaygoalstop[], subwayvel[], subwaypausetime[];

extern void activatehitag(int tag);
extern int classify_sector_hit(int sector);
extern void handle_board_sector_event(int board, int sector);
extern void warpsprite(int sprite_index);
extern int testneighborsectors(int sector, int other_sector);
extern void stopinterpolation(long *coordinate);
extern unsigned long krand(void);
extern void wsayfollow(const char *, int, int, long *, long *, int);
extern int clipinsidebox(long x, long y, int wall_index, int radius);
extern void setsprite(int sprite_index, long x, long y, long z);
extern void dragpoint(int wall_index, long x, long y);
extern void rotatepoint(long, long, long, long, int, long *, long *);

extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns pos" "neg eax" "pos:" parm nomemory [eax];

void tagcode(void)
{
    long i, j, k, l, s, dax, day, cnt, good;
    short startwall, endwall, dasector, p, oldang;

    /* Only the low byte of the sector hitag fires or clears. The callback can
     * change cursectnum, so read it again before clearing the trigger. */
    for(p=connecthead;p>=0;p=connectpoint2[p])
    {
        if ((long)sector[cursectnum[p]].lotag == 1)
        {
            activatehitag((short)(sector[cursectnum[p]].hitag&255));
            sector[cursectnum[p]].lotag = 0;
            *(unsigned char *)&sector[cursectnum[p]].hitag = 0;
        }
        if (((long)sector[cursectnum[p]].lotag == 2) && (cursectnum[p] != ocursectnum[p]))
            activatehitag((short)(sector[cursectnum[p]].hitag&255));
        if ((cursectnum[p] != ocursectnum[p]) && (classify_sector_hit(cursectnum[p]) == 1))
            handle_board_sector_event(current_board,cursectnum[p]);
    }

    /* Pulse both planes and the surrounding walls on a triangular shade cycle. */
    for(i=0;i<warpsectorcnt;i++)
    {
        dasector = warpsectorlist[i];
        j = (lockclock&127)>>2;
        if (j >= 16) j = 31-j;
        sector[dasector].ceilingshade = j;
        sector[dasector].floorshade = j;
        startwall = sector[dasector].wallptr;
        endwall = startwall+sector[dasector].wallnum;
        for(s=startwall;s<endwall;s++)
            wall[s].shade = j;
    }

    for(p=connecthead;p>=0;p=connectpoint2[p])
        if ((long)sector[cursectnum[p]].lotag == 10)
        {
            if (cursectnum[p] != ocursectnum[p])
            {
                warpsprite(playersprite[p]);
                posx[p] = sprite[playersprite[p]].x;
                posy[p] = sprite[playersprite[p]].y;
                posz[p] = sprite[playersprite[p]].z;
                ang[p] = sprite[playersprite[p]].ang;
                cursectnum[p] = sprite[playersprite[p]].sectnum;

                sprite[playersprite[p]].z += EYEHEIGHT;
            }
        }

    for(i=0;i<xpanningsectorcnt;i++)
    {
        dasector = xpanningsectorlist[i];

        startwall = sector[dasector].wallptr;
        endwall = startwall+sector[dasector].wallnum;
        for(s=startwall;s<endwall;s++)
            wall[s].xpanning = ((lockclock>>2)&255);
    }

    for(i=0;i<ypanningwallcnt;i++)
        wall[ypanningwalllist[i]].ypanning = ~(lockclock&255);

    for(i=0;i<turnspritecnt;i++)
    {
        sprite[turnspritelist[i]].ang += (TICSPERFRAME<<2);
        sprite[turnspritelist[i]].ang &= 2047;
    }

    for(i=0;i<floorpanningcnt;i++)
    {
        sector[floorpanninglist[i]].floorxpanning = ((lockclock>>2)&255);
        sector[floorpanninglist[i]].floorypanning = ((lockclock>>2)&255);
    }

    /* Move each platform and carry its players in the horizontal plane. */
    for(i=0;i<dragsectorcnt;i++)
    {
        dasector = dragsectorlist[i];

        startwall = sector[dasector].wallptr;
        endwall = startwall+sector[dasector].wallnum;

        if (wall[startwall].x+dragxdir[i] < dragx1[i]) dragxdir[i] = 16;
        if (wall[startwall].y+dragydir[i] < dragy1[i]) dragydir[i] = 16;
        if (wall[startwall].x+dragxdir[i] > dragx2[i]) dragxdir[i] = -16;
        if (wall[startwall].y+dragydir[i] > dragy2[i]) dragydir[i] = -16;

        for(j=startwall;j<endwall;j++)
            dragpoint(j,wall[j].x+dragxdir[i],wall[j].y+dragydir[i]);
        /* Reading the old height here preserves Watcom's register allocation.
         * The player follows the platform in x and y only. */
        j = sector[dasector].floorz;
        sector[dasector].floorz = dragfloorz[i]+(sintable[(lockclock<<4)&2047]>>3);

        for(p=connecthead;p>=0;p=connectpoint2[p])
            if (cursectnum[p] == dasector)
            {
                posx[p] += dragxdir[i];
                posy[p] += dragydir[i];

                setsprite(playersprite[p],posx[p],posy[p],posz[p]+EYEHEIGHT);
                sprite[playersprite[p]].ang = ang[p];
            }
    }

    /* Back off a swinging door on contact. The first collision reverses it. */
    for(i=0;i<swingcnt;i++)
    {
        if (swinganginc[i] != 0)
        {
            oldang = swingang[i];
            for(j=0;j<(TICSPERFRAME<<2);j++)
            {
                swingang[i] = ((swingang[i]+swinganginc[i])&2047);
                if (swingang[i] == swingangclosed[i])
                {
                    wsayfollow(door_close_sound,4096L+(krand()&511)-256,256L,
                               &swingx[i][0],&swingy[i][0],0);
                    swinganginc[i] = 0;
                }
                if (swingang[i] == swingangopen[i]) swinganginc[i] = 0;
            }
            for(k=1;k<=3;k++)
                rotatepoint(swingx[i][0],swingy[i][0],swingx[i][k],swingy[i][k],swingang[i],
                            &wall[swingwall[i][k]].x,&wall[swingwall[i][k]].y);

            if (swinganginc[i] != 0)
            {
                for(p=connecthead;p>=0;p=connectpoint2[p])
                    if ((cursectnum[p] == swingsector[i]) ||
                        (testneighborsectors(cursectnum[p],swingsector[i]) == 1))
                    {
                        cnt = 256;
                        do
                        {
                            good = 1;
                            l = (swingangopendir[i] > 0);
                            for(k=l+3;k>=l;k--)
                                if (clipinsidebox(posx[p],posy[p],swingwall[i][k],128L) != 0)
                                {
                                    good = 0;
                                    break;
                                }
                            if (good == 0)
                            {
                                if (cnt == 256)
                                {
                                    swinganginc[i] = -swinganginc[i];
                                    swingang[i] = oldang;
                                }
                                else
                                {
                                    swingang[i] = ((swingang[i]-swinganginc[i])&2047);
                                }
                                for(k=1;k<=3;k++)
                                    rotatepoint(swingx[i][0],swingy[i][0],swingx[i][k],swingy[i][k],swingang[i],
                                                &wall[swingwall[i][k]].x,&wall[swingwall[i][k]].y);
                                if (swingang[i] == swingangclosed[i])
                                {
                                    wsayfollow(door_close_sound,4096L+(krand()&511)-256,256L,
                                               &swingx[i][0],&swingy[i][0],0);
                                    swinganginc[i] = 0;
                                    break;
                                }
                                if (swingang[i] == swingangopen[i])
                                {
                                    swinganginc[i] = 0;
                                    break;
                                }
                                cnt--;
                            }
                        } while ((good == 0) && (cnt > 0));
                    }
            }
        }
        if (swinganginc[i] == 0)
            for(j=1;j<=3;j++)
            {
                stopinterpolation(&wall[swingwall[i][j]].x);
                stopinterpolation(&wall[swingwall[i][j]].y);
            }
    }

    /* Rotate the original points, keeping the pivot fixed. */
    for(i=0;i<revolvecnt;i++)
    {
        startwall = sector[revolvesector[i]].wallptr;
        endwall = startwall + sector[revolvesector[i]].wallnum;

        revolveang[i] = ((revolveang[i]-(TICSPERFRAME<<2))&2047);
        for(k=startwall;k<endwall;k++)
        {
            rotatepoint(revolvepivotx[i],revolvepivoty[i],
                        revolvex[i][k-startwall],revolvey[i][k-startwall],revolveang[i],&dax,&day);
            dragpoint(k,dax,day);
        }
    }

    /* Move the train, then approach the next stop and time the doors. */
    for(i=0;i<subwaytrackcnt;i++)
    {
        if ((subwayvel[i] < -2) || (subwayvel[i] > 2))
        {
            dasector = subwaytracksector[i][0];
            startwall = sector[dasector].wallptr;
            endwall = startwall+sector[dasector].wallnum;
            for(k=startwall;k<endwall;k++)
                if (wall[k].x > subwaytrackx1[i])
                    if (wall[k].y > subwaytracky1[i])
                        if (wall[k].x < subwaytrackx2[i])
                            if (wall[k].y < subwaytracky2[i])
                                wall[k].x += subwayvel[i];

            for(j=1;j<subwaynumsectors[i];j++)
            {
                dasector = subwaytracksector[i][j];

                startwall = sector[dasector].wallptr;
                endwall = startwall+sector[dasector].wallnum;
                for(k=startwall;k<endwall;k++)
                    wall[k].x += subwayvel[i];

                for(s=headspritesect[dasector];s>=0;s=nextspritesect[s])
                    sprite[s].x += subwayvel[i];
            }

            for(p=connecthead;p>=0;p=connectpoint2[p])
                if (cursectnum[p] != subwaytracksector[i][0])
                    if (sector[cursectnum[p]].floorz != sector[subwaytracksector[i][0]].floorz)
                        if (posx[p] > subwaytrackx1[i])
                            if (posy[p] > subwaytracky1[i])
                                if (posx[p] < subwaytrackx2[i])
                                    if (posy[p] < subwaytracky2[i])
                                    {
                                        posx[p] += subwayvel[i];

                                        setsprite(playersprite[p],posx[p],posy[p],posz[p]+EYEHEIGHT);
                                        sprite[playersprite[p]].ang = ang[p];
                                    }

            subwayx[i] += subwayvel[i];
        }

        j = subwayvel[i];
        k = subwaystop[i][subwaygoalstop[i]] - subwayx[i];
        if (k > 0)
        {
            if (k > 4096)
            {
                if (subwayvel[i] < 256) subwayvel[i]++;
            }
            else
                subwayvel[i] = (k>>4)+1;
        }
        else if (k < 0)
        {
            if (k < -4096)
            {
                if (subwayvel[i] > -256) subwayvel[i]--;
            }
            else
                subwayvel[i] = (k>>4)-1;
        }
        if ((j < 0) && (subwayvel[i] >= 0)) subwayvel[i] = -1;
        if ((j > 0) && (subwayvel[i] <= 0)) subwayvel[i] = 1;

        if ((subwayvel[i] <= 2) && (subwayvel[i] >= -2) && (klabs(k) < 2048))
        {
            if ((subwaypausetime[i] == 720) ||
                ((subwaypausetime[i] >= 120) && (subwaypausetime[i]-TICSPERFRAME < 120)))
                activatehitag((short)(sector[subwaytracksector[i][0]].hitag&255));

            subwaypausetime[i] -= TICSPERFRAME;
            if (subwaypausetime[i] < 0)
            {
                subwaypausetime[i] = 720;
                if (subwayvel[i] < 0)
                {
                    subwaygoalstop[i]--;
                    if (subwaygoalstop[i] < 0)
                    {
                        subwaygoalstop[i] = 1;
                        subwayvel[i] = 1;
                    }
                }
                else if (subwayvel[i] > 0)
                {
                    subwaygoalstop[i]++;
                    if (subwaygoalstop[i] >= subwaystopcnt[i])
                    {
                        subwaygoalstop[i] = subwaystopcnt[i]-2;
                        subwayvel[i] = -1;
                    }
                }
            }
        }
    }
}
