/* Draw one visible split-screen player's room and masked objects. */
typedef union {
    unsigned long full;
    short word;
} RenderAngleHome;

/* The owner's already decoded current player arrives in EDX. The real
   frame suffix starts at F+4 after the private return slot at F+0. */
typedef struct {
    long interpolated_scale, interpolated_z, interpolated_horizon;
    long interpolated_y, interpolated_x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x, viewport_number;
    RenderAngleHome interpolated_angle;
} RenderViewFrame;

typedef char render_view_frame_size[sizeof(RenderViewFrame)==80 ? 1 : -1];

extern volatile long render_view_x[16], render_view_y[16], render_view_z[16];
extern volatile long render_view_horizon[16];
extern volatile short render_view_sector[16], render_view_angle[16];

extern void drawrooms(long,long,long,short,long,short);
#pragma aux drawrooms parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void update_sprite_view(long,long);
#pragma aux update_sprite_view parm [eax] [edx] modify exact [eax edx];
extern void drawmasks(void);
#pragma aux drawmasks modify exact [eax];

/* EBP is the live view-player slot selected by the original draw loop. */
extern long render_view_slot(void);
#pragma aux render_view_slot = "" value [ebp] modify exact [];

extern long view_eax(long);
#pragma aux view_eax = "" parm [eax] value [eax] modify exact [];
extern long view_ebx(long);
#pragma aux view_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long view_ecx(long);
#pragma aux view_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long view_edx(long);
#pragma aux view_edx = "" parm [edx] value [edx] modify exact [];

#define VIEW_WORD(array,offset) (*(volatile short *)((volatile unsigned char *)&(array)+(offset)))

void render_gameplay_view(long current_player,volatile RenderViewFrame frame);
#pragma aux render_gameplay_view parm caller [edx] [] modify exact [eax ebx ecx edx];
void render_gameplay_view(long current_player,volatile RenderViewFrame frame)
{
    long slot=render_view_slot();
    unsigned long word_offset=(unsigned long)view_eax((long)((unsigned long)slot*2));
    long sector, angle, horizon, x, y, z;

    if (slot==current_player) {
        sector=view_eax(VIEW_WORD(render_view_sector,word_offset));
        horizon=view_ebx(frame.interpolated_horizon);
        angle=view_ecx(frame.interpolated_angle.word);
        y=view_edx(frame.interpolated_y);
        x=view_eax(frame.interpolated_x);
        z=view_ebx(frame.interpolated_z);
        drawrooms(x,y,z,(short)angle,horizon,(short)sector);
        y=view_edx(frame.interpolated_y);
        x=view_eax(frame.interpolated_x);
    } else {
        sector=view_edx(VIEW_WORD(render_view_sector,word_offset));
        angle=view_ecx(VIEW_WORD(render_view_angle,word_offset));
        horizon=view_edx(render_view_horizon[slot]);
        z=view_ebx(render_view_z[slot]);
        x=view_eax(render_view_x[slot]);
        y=view_edx(render_view_y[slot]);
        drawrooms(x,y,z,(short)angle,horizon,(short)sector);
        y=view_edx(render_view_y[slot]);
        x=view_eax(render_view_x[slot]);
    }
    update_sprite_view(x,y);
    drawmasks();
}
