/* Link-only storage. No original memory addresses or game data. */
#include "slpsqrt.h"

long numinterpolations, startofdynamicinterpolations, smoothratio;
long *curipos[1024], oldipos[1024], bakipos[1024];
long randomseed;
unsigned short sqrtable[2048];
sectortype sector[1024];
walltype wall[8192];
