/* Initial graphics world bounds and axis direction. */
#pragma pack(push, 1)
struct coordinate_defaults {
    double bounds[2];
    short reverse_second_axis;
    float first_min, second_min, first_max, second_max;
};
#pragma pack(pop)
#pragma data_seg("CONST", "DATA")
struct coordinate_defaults graphics_coordinate_defaults = {{0.0,0.0},1,0.0f,0.0f,1.0f,1.0f};
#pragma data_seg()
