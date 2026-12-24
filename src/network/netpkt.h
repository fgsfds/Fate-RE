#ifndef NETWORK_PACKET_H
#define NETWORK_PACKET_H

/* Shared serial ring and IPX history limits. */
#define MAXPLAYERS 16
#define NETBACKPACKETS 4
#define MAXIPXSIZ 546
#define COMBUFSIZ 16384
#define ESC1 0x83
#define ESC2 0x8f

extern long crctable[256];
extern void startcom(void);
#pragma aux startcom modify exact [eax];
extern long getcrc(char *, short);
#pragma aux getcrc modify exact [eax edx];

#endif
