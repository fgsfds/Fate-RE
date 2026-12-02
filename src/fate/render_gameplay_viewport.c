/* Prepare the geometry and clip bounds for one split-screen viewport. */
typedef union {
    unsigned long full;
    short word;
} RenderAngleHome;

/* The private return occupies unused F+4 in isolated replay. The real suffix starts at F+8. */
typedef struct {
    long interpolated_z, interpolated_horizon;
    long interpolated_y, interpolated_x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x, viewport_number;
    RenderAngleHome interpolated_angle;
} RenderViewportFrame;

typedef char render_view_frame_size[sizeof(RenderViewportFrame)==76 ? 1 : -1];

extern volatile short gameplay_viewport_players;
extern volatile long gameplay_viewport_width, gameplay_viewport_height;

extern void setview(long,long,long,long);
#pragma aux setview parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

extern long viewport_eax(long),viewport_ebx(long),viewport_ecx(long);
extern long viewport_edx(long),viewport_esi(long),viewport_edi(long);
#pragma aux viewport_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux viewport_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux viewport_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux viewport_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux viewport_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux viewport_edi = "" parm [edi] value [edi] modify exact [];

#define WRAP_SUB(left,right) ((long)((unsigned long)(left)-(unsigned long)(right)))

void render_gameplay_viewport(volatile RenderViewportFrame frame);
#pragma aux render_gameplay_viewport parm caller [] modify exact [eax ebx ecx edx esi edi];
void render_gameplay_viewport(volatile RenderViewportFrame frame)
{
    unsigned long case_offset;
    long count, width, max_bottom, half_x, half_y, quarter;
    long left, top, right, bottom;

    case_offset=(unsigned long)viewport_ecx(frame.viewport_number);
    count=viewport_edi(gameplay_viewport_players);
    width=viewport_eax(gameplay_viewport_width);
    max_bottom=viewport_ebx(gameplay_viewport_height);
    half_y=viewport_edx(gameplay_viewport_height);
    width=viewport_eax(WRAP_SUB(width,1));
    max_bottom=viewport_ebx(WRAP_SUB(max_bottom,1));
    half_y=viewport_edx(half_y>>1);
    case_offset=(unsigned long)viewport_ecx((long)(case_offset<<2));
    frame.viewport_right=width;
    half_x=viewport_eax(gameplay_viewport_width);
    frame.viewport_dispatch_offset=case_offset;
    half_x=viewport_eax(half_x>>1);
    bottom=viewport_ecx(WRAP_SUB(half_y,1));
    right=viewport_esi(WRAP_SUB(half_x,1));
    left=half_x;
    top=half_y;

    if (count<=4) {
        if ((unsigned long)frame.viewport_number>3)
            return;
        case_offset=(unsigned long)viewport_edi((long)frame.viewport_dispatch_offset);
        if (case_offset==0) {
            left=0;
            top=0;
        } else if (case_offset==4) {
            right=frame.viewport_right;
            top=0;
        } else if (case_offset==8) {
            bottom=max_bottom;
            left=0;
        } else {
            bottom=max_bottom;
            right=frame.viewport_right;
        }
    } else {
        if ((unsigned long)frame.viewport_number>15)
            return;
        quarter=viewport_edi(gameplay_viewport_width);
        quarter=viewport_edi(quarter>>2);
        frame.quarter_width=quarter;
        quarter=viewport_edi(gameplay_viewport_height);
        quarter=viewport_edi(quarter>>2);
        frame.quarter_height=quarter;
        quarter=viewport_edi(frame.quarter_width);
        quarter=viewport_edi(WRAP_SUB(quarter,1));
        frame.quarter_right=quarter;
        quarter=viewport_edi(frame.quarter_height);
        quarter=viewport_edi(WRAP_SUB(quarter,1));
        frame.quarter_bottom=quarter;
        quarter=viewport_edi(gameplay_viewport_width);
        quarter=viewport_edi(WRAP_SUB(quarter,frame.quarter_width));
        frame.fourth_column_left=quarter;
        quarter=viewport_edi(gameplay_viewport_height);
        quarter=viewport_edi(WRAP_SUB(quarter,frame.quarter_height));
        frame.fourth_row_top=quarter;
        quarter=viewport_edi(frame.fourth_column_left);
        quarter=viewport_edi(WRAP_SUB(quarter,1));
        frame.three_quarter_right=quarter;
        quarter=viewport_edi(frame.fourth_row_top);
        quarter=viewport_edi(WRAP_SUB(quarter,1));
        frame.three_quarter_bottom=quarter;

        case_offset=(unsigned long)viewport_edi((long)frame.viewport_dispatch_offset);
        if (case_offset==0) {
            bottom=frame.quarter_bottom;
            right=frame.quarter_right;
            left=0;
            top=0;
        }
        else if (case_offset==4) {
            bottom=frame.quarter_bottom;
            left=frame.quarter_width;
            top=0;
        }
        else if (case_offset==8) {
            bottom=frame.quarter_bottom;
            right=frame.three_quarter_right;
            top=0;
        }
        else if (case_offset==12) {
            bottom=frame.quarter_bottom;
            right=frame.viewport_right;
            left=frame.fourth_column_left;
            top=0;
        }
        else if (case_offset==16) {
            right=frame.quarter_right;
            top=frame.quarter_height;
            left=0;
        }
        else if (case_offset==20) {
            top=frame.quarter_height;
            left=frame.quarter_width;
        }
        else if (case_offset==24) {
            right=frame.three_quarter_right;
            top=frame.quarter_height;
        }
        else if (case_offset==28) {
            right=frame.viewport_right;
            top=frame.quarter_height;
            left=frame.fourth_column_left;
        }
        else if (case_offset==32) {
            bottom=frame.three_quarter_bottom;
            right=frame.quarter_right;
            left=0;
        }
        else if (case_offset==36) {
            bottom=frame.three_quarter_bottom;
            left=frame.quarter_width;
        }
        else if (case_offset==40) {
            bottom=frame.three_quarter_bottom;
            right=frame.three_quarter_right;
        }
        else if (case_offset==44) {
            bottom=frame.three_quarter_bottom;
            right=frame.viewport_right;
            left=frame.fourth_column_left;
        }
        else if (case_offset==48) {
            top=frame.fourth_row_top;
            bottom=max_bottom;
            left=0;
            right=frame.quarter_right;
        }
        else if (case_offset==52) {
            top=frame.fourth_row_top;
            left=frame.quarter_width;
            bottom=max_bottom;
        }
        else if (case_offset==56) {
            top=frame.fourth_row_top;
            bottom=max_bottom;
            right=frame.three_quarter_right;
        }
        else {
            top=frame.fourth_row_top;
            left=frame.fourth_column_left;
            bottom=max_bottom;
            right=frame.viewport_right;
        }
    }
    setview(left,top,right,bottom);
}
