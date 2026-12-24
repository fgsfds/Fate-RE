/* Link-only storage and format callback. Never execute this trial.
 * Capacity does not establish the final ordering or overlapping DS views. */
#include "netpkt.h"

typedef void (*ExitCallback)(void);
ExitCallback exit_callbacks[32], atexit_hook;
int exit_callback_count;
char stdout_stream[32];
int write_stream_format(void *stream, const char *format, char **args)
{
    return -1;
}

char ipx_missing_error[80], ipx_socket_error[80], ipx_allocation_error[80];
char conventional_memory_error[80];
char rmbuffer[384], rmnetbuffer[384], RMI[50];
long rmoffset32, rmsegment16;
unsigned short orig_pm_sel, orig_rm_seg, orig_rm_off;
unsigned long orig_pm_off;

long comnum, comspeed, comvect, comescape, comreset, comtemp, comi;
volatile unsigned char *comtype, *comresend, *comerror, *incnt, *inbuf, *outbuf;
volatile short *comport, *inbufplc, *inbufend, *outbufplc, *outbufend;
long crctable[256], outbufindex[128], outcnt, syncbufleng;
char syncbuf_backing[MAXIPXSIZ + 2];

long mypriority, myconnectnum, otherconnectnum, connectnum[MAXPLAYERS];
short connecthead, connectpoint2[MAXPLAYERS];
char mycompaddr[12], compaddr[MAXPLAYERS][12];
char *ecbget, *ecbput, *ipxin, *ipxout, *messin, *messout;
char *tempinbuf, *tempoutbuf, *rmnethandler;
volatile char *netinbuf;
volatile short *netinbufplc, *netinbufend;
char getmess[MAXIPXSIZ], netincnt[MAXPLAYERS], netoutcnt_backing[MAXPLAYERS + 1];
short omessnum_backing[MAXPLAYERS + 1];
short omessleng_backing[MAXPLAYERS + 1][NETBACKPACKETS];
char omessout_backing[MAXPLAYERS + 1][NETBACKPACKETS][MAXIPXSIZ];

extern char syncstate, hangup, multioption, comrateoption;
extern short numplayers, myconnectindex, socket;

int main(void)
{
    return syncstate || hangup != 1 || multioption || comrateoption ||
           numplayers || myconnectindex || socket != 0x4949;
}
