#ifndef FATE_NAVTYPES_H
#define FATE_NAVTYPES_H

/* Board initializers return pointers into the packed navigation data.
 * The path selector takes the floor displacement before the ceiling one. */
#pragma pack(1)
typedef struct { long x, y; } Point;
typedef struct { unsigned char exit_index, dest_zone, dest_index; } Hop;
typedef struct { long x1, y1, x2, y2; } Bounds;
typedef struct {
    Point *points;
    short *sectors;
    unsigned char *next_hops;
    short width;
    long floor_delta, ceiling_delta;
} RouteRecord;
#pragma pack()

typedef char CheckRouteStride[sizeof(RouteRecord) == 22 ? 1 : -1];
typedef char CheckPointStride[sizeof(Point) == 8 ? 1 : -1];
typedef char CheckHopStride[sizeof(Hop) == 3 ? 1 : -1];
typedef char CheckBoundsStride[sizeof(Bounds) == 16 ? 1 : -1];
typedef void BoardInitializer(short *, Hop **, Bounds **, RouteRecord *);

#endif
