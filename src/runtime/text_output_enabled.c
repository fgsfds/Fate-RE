/* Test the text writer output-enable flag in its incoming register. */
short current_output_enabled(void);
#pragma aux current_output_enabled = "" value [di] modify exact [];
short text_output_enabled(void) { return current_output_enabled() != 0; }

short current_text_length(void);
#pragma aux current_text_length = "" value [si] modify exact [];
short text_window_has_characters(void) { return current_text_length() > 0; }
