/* Matching C context: original owner inputs and bounds are verified at placement. */
typedef struct { unsigned char prefix[26]; short lotag; unsigned char suffix[4]; } BoardWall;
typedef union { unsigned long full; unsigned short low; } CountWord;
typedef struct { int reserved,index; } WallFrame;
typedef char WallLayout[sizeof(BoardWall)==32 && sizeof(CountWord)==4 && sizeof(WallFrame)==8 && sizeof(short)==2 && sizeof(int)==4 ? 1:-1];
extern const volatile BoardWall board_final_wall[8192];
extern const volatile short board_final_numwalls;
extern volatile short board_final_board_state_7decc,board_final_board_state_1ceec[64];
extern int in_eax(int);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];
int board_wall_scan_context(void);
#pragma aux board_wall_scan_context value [eax] modify exact [eax];
int board_wall_scan_context(void)
{
    volatile WallFrame frame;
    int index,count,tag,selected,old_slot;
    unsigned offset;
    CountWord total;
    frame_address((void *)&frame);
    frame.index=in_ebx(0);
    goto check;
scan:
    offset=(unsigned)in_eax(index);
    offset=(unsigned)in_eax((int)(offset<<5));
    tag=in_eax(((const volatile BoardWall *)((const volatile unsigned char *)&board_final_wall+offset))->lotag);
    if(tag!=1)goto advance;
    total.full=(unsigned)in_eax(tag);
    total.low=(unsigned short)board_final_board_state_7decc;
    selected=in_ebx(frame.index);
    old_slot=in_edx((short)total.low);
    total.full=(unsigned)in_eax((int)(total.full+1));
    board_final_board_state_1ceec[old_slot]=(short)selected;
    *(volatile unsigned short *)&board_final_board_state_7decc=total.low;
advance:
    ++frame.index;
check:
    index=in_edx(frame.index);
    count=in_eax(board_final_numwalls);
    if(count>index)goto scan;
    return count;
}
