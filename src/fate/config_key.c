int find_configuration_key(Configuration *config, const char *key)
{
    unsigned char *cursor = config->section_values;
    unsigned offset = config->section_offset;
    int found = 0;

    do {
        if (*cursor == (unsigned char)*key) {
            unsigned char *start = cursor;
            const char *name = key + 1;
            ++offset;
            ++cursor;
            while (*cursor == (unsigned char)*name && offset < config->length) {
                ++cursor;
                ++name;
                ++offset;
            }
            if (*name == 0) {
                while ((int)*cursor != '=' && (int)*cursor != '\r') {
                    ++cursor;
                    ++offset;
                }
                if ((int)*cursor == '=') {
                    ++cursor;
                    ++offset;
                    config->value_start = cursor;
                } else {
                    config->value_start = 0;
                }
                config->key_cursor = 0;
                found = 1;
                config->key_start = start;
            }
        }
        ++cursor;
        ++offset;
    } while (!found && offset < config->length && (int)*cursor != '[');
    return found;
}
