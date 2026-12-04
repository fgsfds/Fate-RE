extern short board_state_7deca, board_state_1cf6c[];
short append_numbered_tag(int);
#pragma aux append_numbered_tag parm [ecx] value [ax] modify exact [eax edx];
short append_numbered_tag(int sprite)
{
    short next = board_state_7deca;
    board_state_1cf6c[next++] = (short)sprite;
    board_state_7deca = next;
    return next;
}
