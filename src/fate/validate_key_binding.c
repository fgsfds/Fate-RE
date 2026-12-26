#include "keydata.h"

int validate_key_binding(int scan, int slot)
{
    int binding;
    int status;
    if (scan == 1)
        return -1;
    if (!key_scan_names[scan][0])
        return -1;
    binding = 0;
    do {
        if (key_entries[binding]->detail.binding == scan && binding != slot)
            return -2;
    } while (++binding < KEY_ACTION_COUNT);
    status = 1;
    if (scan >= 2 && scan <= 11)
        status = -4;
    if (scan >= 59 && scan <= 68)
        status = -4;
    if (scan == 87 || scan == 88)
        status = -4;
    return status;
}
