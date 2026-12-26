/* Initial descriptor mode table and its pointer. */
#include "dosmode.h"

#pragma data_seg("_DATA", "DATA")
DescriptorDefaults descriptor_defaults = {
    20, { {1}, {2}, {2}, {3}, {2} }, descriptor_defaults.modes
};
#pragma data_seg()
