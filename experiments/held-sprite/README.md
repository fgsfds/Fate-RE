# Earlier held-sprite probes

These three C probes recovered the button masks, snapshot and range setup
before the entire routine could be built from a single source. The active
build now selects four ranges from three compilations of
[mouse_held_sprite.c](../../src/fate/mouse_held_sprite.c).
The old button and frame binding models live only in the tests directory
to exercise malformed-object rejection. No production unit uses them.
