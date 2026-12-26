/* The archive starts closed. One record holds the current text entry. */
int text_archive_open = 0;
int text_archive_handle = -1;
int text_archive_index = 0;
int text_archive_records = 0;
unsigned char text_archive_record[46] = { 0 };
