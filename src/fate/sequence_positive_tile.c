/* Select the positive initial tile from a 120-byte sequence row. */
extern short start_sequence_rows[][60];
short sequence_positive_tile(int);
#pragma aux sequence_positive_tile parm [edx] value [dx] modify exact [eax edx];
short sequence_positive_tile(int sequence)
{
    short tile = start_sequence_rows[sequence][0];
    if (tile > 0)
        return tile;
    return 0;
}
