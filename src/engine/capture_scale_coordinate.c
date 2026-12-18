/* The legacy capture width is five times the pixel coordinate.
 * Only the arithmetic prefix is used in the original caller. */
unsigned capture_scale_coordinate(unsigned);
#pragma aux capture_scale_coordinate parm [eax] value [eax] modify exact [eax];
unsigned capture_scale_coordinate(unsigned coordinate)
{
    return coordinate * 5;
}
