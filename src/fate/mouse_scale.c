extern float mouse_x_scale, mouse_y_scale;

void scale_mouse(short *x, short *y)
{
    *x *= mouse_x_scale;
    *y *= mouse_y_scale;
}
