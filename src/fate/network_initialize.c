extern unsigned char transport, comrateoption;
extern long mypriority, comnum, comspeed;
extern short connecthead, connectpoint2[], numplayers;
extern long connectnum[];
extern const char ipx_missing_error[], ipx_socket_error[];
extern void initcrc(void);
extern int initialize_serial_network(void);
#pragma aux initcrc modify exact [eax];
extern int initialize_ipx(void);
#pragma aux initialize_ipx modify exact [eax edi];
extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];
extern void exit(int);
#pragma aux exit modify exact [eax];

/* Register hints for Watcom. These declarations emit no instructions. */
extern int hold_int(int);
#pragma aux hold_int = parm [eax] value [eax] modify exact [];

extern void reserve_loop_eax(void);
#pragma aux reserve_loop_eax = modify exact [eax];

/* The nested Watcom serial and IPX calls leave GS and EDI volatile. */
void initialize_network(unsigned char, unsigned char, unsigned char);
#pragma aux initialize_network modify exact [eax ebx edx edi gs];
void initialize_network(unsigned char driver, unsigned char settings, unsigned char id)
{
    int index;
    int mode;

    comrateoption = settings;
    transport = driver;
    connecthead = 0;

    /* Walk the 16 peer records from the last slot back to the first. */
    index = 15;
    goto test_peer;
    do {
        --index;
        connectpoint2[index + 1] = -1;
        connectnum[index + 1] = 0x7fffffff;
        reserve_loop_eax();
    test_peer:
        ;
    } while (index >= 0);

    mypriority = (unsigned char)id;
    initcrc();
    mode = hold_int(transport);
    if (mode >= 1 && mode <= 4) {
        comnum = mode;
        switch ((unsigned char)settings & 15) {
        case 0: comspeed = 2400; break;
        case 1: comspeed = 4800; break;
        case 2: comspeed = 9600; break;
        case 3: comspeed = 14400; break;
        case 4: comspeed = 19200; break;
        case 5: comspeed = 28800; break;
        }
        initialize_serial_network();
    }
    if (hold_int(transport) >= 5) {
        int status = initialize_ipx();
        if (status) {
            if (status == -1)
                printf(ipx_missing_error);
            if (status == -2)
                printf(ipx_socket_error);
            exit(0);
        }
    }
    numplayers = 1;
}

/* Compile the four source files as one MULTI.C group. Watcom then
 * shares the shutdown RET and the IPX/serial register restore. */
#include "netstop.c"
#include "ipxctx.c"
#include "serialin.c"
