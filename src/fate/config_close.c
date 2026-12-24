int close_configuration(Configuration *config)
{
    if (config->flags & 0x8000) {
        int file = dos_open(config->filename, 0x262, 0);
        if (file == -1) {
            free(config->buffer);
            return 0;
        }
        write(file, config->buffer, config->length);
        close(file);
    }
    free(config->buffer);
    return 1;
}
