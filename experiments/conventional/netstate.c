/* The first four bytes of the broadcast guard are the preceding cache
 * fileoffs pointer. WLINK aliases the guard's base to that public.
 * Reserve only the rest of this view here. check_netlink.py verifies
 * adjacency, the first normal row and the end of the final row. */
#include "netpkt.h"
#include "netdefs.c"

typedef struct {
    short guard_tail[NETBACKPACKETS - sizeof(long *) / sizeof(short)];
    short peer[MAXPLAYERS][NETBACKPACKETS];
} ConnectionHistory;

ConnectionHistory connection_history;
