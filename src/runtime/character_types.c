/* Watcom indexes the table with one plus the byte, reserving slot 0 for EOF.
 * Only the ASCII range has class bits in the default DOS locale. */
#include "rtctype.h"

#define C RT_CONTROL
#define W (RT_CONTROL | RT_SPACE)
#define B (RT_PRINT | RT_SPACE)
#define P (RT_PRINT | RT_PUNCT)
#define D (RT_PRINT | RT_DIGIT | RT_HEX)
#define U (RT_PRINT | RT_UPPER)
#define L (RT_PRINT | RT_LOWER)
#define X (RT_PRINT | RT_UPPER | RT_HEX)
#define H (RT_PRINT | RT_LOWER | RT_HEX)

#define NONE 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

const unsigned char _IsTable[257] = {
    0,
    C,C,C,C,C,C,C,C,C,W,W,W,W,W,C,C,  /* 00 */
    C,C,C,C,C,C,C,C,C,C,C,C,C,C,C,C,  /* 10 */
    B,P,P,P,P,P,P,P,P,P,P,P,P,P,P,P,  /* 20 */
    D,D,D,D,D,D,D,D,D,D,P,P,P,P,P,P,  /* 30 */
    P,X,X,X,X,X,X,U,U,U,U,U,U,U,U,U,  /* 40 */
    U,U,U,U,U,U,U,U,U,U,U,P,P,P,P,P,  /* 50 */
    P,H,H,H,H,H,H,L,L,L,L,L,L,L,L,L,  /* 60 */
    L,L,L,L,L,L,L,L,L,L,L,P,P,P,P,C,  /* 70 */
    NONE,NONE,NONE,NONE,NONE,NONE,NONE,NONE
};
