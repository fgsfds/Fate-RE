/* Test the text writer output-enable flag in its incoming register. */
short current_output_enabled(void);
#pragma aux current_output_enabled = "" value [di] modify exact [];
short text_output_enabled(void) { return current_output_enabled() != 0; }
