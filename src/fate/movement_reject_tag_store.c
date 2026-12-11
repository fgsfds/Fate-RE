typedef struct {
    unsigned long reserved[6];
    unsigned long sector_word;
} MovementRejectFrame;

void movement_reject_tag_store(volatile MovementRejectFrame);
#pragma aux movement_reject_tag_store parm routine [] modify exact [];
void movement_reject_tag_store(volatile MovementRejectFrame frame)
{
    frame.sector_word = 0xffffffffUL;
}
