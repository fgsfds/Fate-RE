/* File configuration reader, editor and number conversions in CODE order. */
#include "cfgabi.h"
#include "dosio.h"

extern void free(void *);
#pragma aux free modify exact [eax];
extern unsigned strlen(const char *);
#pragma aux strlen modify exact [eax];
extern char *configuration_long_to_string(long, char *, int);
#pragma aux configuration_long_to_string "itoa_" parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void *configuration_memmove(void *, const void *, unsigned);
#pragma aux configuration_memmove "memmove_" parm [eax] [edx] [ebx] modify exact [eax edx ebx];

#ifdef FATE_DOS_SHORT_NAMES
#include "cfgopen.c"
#include "cfgclose.c"
#include "cfgsect.c"
#include "cfgkey.c"
#include "cfgparse.c"
#include "cfgcopy.c"
#include "cfgline.c"
#include "cfgnumb.c"
#include "cfgvalue.c"
#include "cfgread.c"
#include "cfgbool.c"
#include "cfgrem.c"
#include "cfgapnd.c"
#include "cfgapval.c"
#include "cfgins.c"
#include "hexparse.c"
#include "hexdigit.c"
#else
#include "config_open.c"
#include "config_close.c"
#include "config_section.c"
#include "config_key.c"
#include "parse_configuration_integer.c"
#include "config_value.c"
#include "read_configuration_line.c"
#include "replace_configuration_value.c"
#include "write_configuration_value.c"
#include "config_read.c"
#include "config_boolean_write.c"
#include "config_remove.c"
#include "append_configuration_section.c"
#include "append_configuration_value.c"
#include "append_configuration_integer.c"
#include "hex_parse.c"
#include "hex_digit.c"
#endif
