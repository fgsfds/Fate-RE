"""Expected owner effects for the final continuation, without executing x86 or C."""

DATA_SIZE = 0x28A300
CURRENT_LEVEL = 0x7F87E
NUMWALLS = 0x289152
WALL = 0x2310A0
SPRITE = 0x2040A0
POSITIONS = 0x20A2C
HEIGHTS = 0x1F4020
WALL_COUNT = 0x7DECC
WALL_LIST = 0x1CEEC
ACTIVE_COUNT = 0x7DEF0
ACTIVE_INDEX = 0x7497C
ACTIVE_COUNTER = 0x7496C
HITAG_LOOKUP = 0x7494C
LOTAG_COUNT = 0x7DECA
LOTAG_LIST = 0x1CF6C
FIRST_PLAYER = 0x19028A
PLAYER_SECTOR = 0x5ACFC
INTERPOLATIONS = 0x3CF2
DYNAMIC_START = 0x3CF6
CLOCKS = (0x770B8, 0x3CEA, 0x3CEE)
INIT_CRUSH = 0x3FE1B
ACTIVATE_CRUSH = 0x40268
FINALIZE = 0x34211


def raw_write(image, address, size, value):
    image[address:address + size] = (value % (1 << (8 * size))).to_bytes(size, "little")


def expected_events(initial_data, callee_stubs=None):
    """Return a DATA copy, EAX and events in order; stubs model calls opaquely."""
    if len(initial_data) != DATA_SIZE:
        raise ValueError("Invalid mapped DATA view size")
    image = bytearray(initial_data)
    trace = []
    index = None

    def read(address, size, signed=False):
        raw = image[address:address + size]
        trace.append(("read", "data", address, size, int.from_bytes(raw, "little")))
        return int.from_bytes(raw, "little", signed=signed)

    def write(address, size, value):
        raw_write(image, address, size, value)
        trace.append(("write", "data", address, size, value % (1 << (size * 8))))

    def frame_read():
        assert index is not None
        trace.append(("read", "frame", 4, 4, index & 0xFFFFFFFF))
        return index

    def frame_write(value):
        nonlocal index
        index = value
        trace.append(("write", "frame", 4, 4, value & 0xFFFFFFFF))

    def call(address, eax):
        trace.append(("call", "code", address, 4, eax & 0xFFFFFFFF))
        if callee_stubs is not None and address in callee_stubs:
            callee_stubs[address](image, eax)

    call(INIT_CRUSH, read(CURRENT_LEVEL, 1, signed=True))
    call(ACTIVATE_CRUSH, read(CURRENT_LEVEL, 1, signed=True))
    write(WALL_COUNT, 2, 0)
    frame_write(0)
    while True:
        slot = frame_read()
        count = read(NUMWALLS, 2, signed=True)
        if count > 8192:
            raise ValueError("Native wall index may escape typed view")
        if slot >= count:
            break
        if read(WALL + slot * 32 + 26, 2) == 1:
            entry = read(WALL_COUNT, 2, signed=True)
            if not 0 <= entry < 64:
                raise ValueError("Native wall list crosses its saved array")
            write(WALL_LIST + entry * 2, 2, frame_read())
            write(WALL_COUNT, 2, entry + 1)
        frame_write(frame_read() + 1)

    frame_write(0)
    while True:
        slot = frame_read()
        if slot >= 4096:
            break
        sprite = SPRITE + slot * 44
        if read(sprite + 38, 2) & 0xFF == 100:
            tile = read(sprite + 14, 2, signed=True)
            if not 0 <= tile < 4096:
                raise ValueError("Native tile-height read may escape typed view")
            height = read(HEIGHTS + tile * 2, 2, signed=True)
            repeat = read(sprite + 21, 1)
            z = read(sprite + 8, 4)
            cstat = read(sprite + 12, 2)
            write(sprite + 8, 4, z - 2 * height * repeat)
            write(sprite + 12, 2, cstat | 0x181)
        frame_write(frame_read() + 1)

    write(ACTIVE_COUNT, 2, 0)
    write(LOTAG_COUNT, 2, 0)
    frame_write(0)
    while True:
        slot = frame_read()
        if slot >= 4096:
            break
        tile = read(SPRITE + slot * 44 + 14, 2, signed=True)
        if 0x3A6 <= tile <= 0x3A9:
            entry = read(ACTIVE_COUNT, 2, signed=True) + 1
            if not 1 <= entry <= 15:
                raise ValueError("Native activation writes cross saved arrays")
            write(ACTIVE_COUNT, 2, entry)
            write(ACTIVE_INDEX + entry * 2, 2, frame_read())
            write(ACTIVE_COUNTER + entry, 1, 0)
        hitag = read(SPRITE + frame_read() * 44 + 40, 2) & 0xFF
        if 1 <= hitag <= 15:
            write(HITAG_LOOKUP + hitag * 2, 2, frame_read())
        if read(SPRITE + frame_read() * 44 + 38, 2) & 0xFF == 3:
            entry = read(LOTAG_COUNT, 2, signed=True)
            if not 0 <= entry < 16:
                raise ValueError("Native lotag list crosses its saved array")
            write(LOTAG_LIST + entry * 2, 2, frame_read())
            write(LOTAG_COUNT, 2, entry + 1)
        frame_write(frame_read() + 1)

    frame_write(4095)
    while True:
        slot = frame_read()
        if slot < 0:
            break
        for offset in (0, 4, 8):
            value = read(SPRITE + slot * 44 + offset, 4)
            write(POSITIONS + slot * 12 + offset, 4, value)
        frame_write(slot - 1)

    player = read(FIRST_PLAYER, 2, signed=True)
    if not 0 <= player < 16:
        raise ValueError("Native player index may escape typed view")
    call(FINALIZE, read(PLAYER_SECTOR + player * 2, 2, signed=True))
    eax = read(INTERPOLATIONS, 4)
    for address in CLOCKS:
        write(address, 4, 0)
    write(DYNAMIC_START, 4, eax)
    assert index == -1
    return image, eax, trace


def fixture():
    initial = bytearray(DATA_SIZE)
    raw_write(initial, CURRENT_LEVEL, 1, 4)
    raw_write(initial, NUMWALLS, 2, 3)
    for slot, tag in enumerate((1, 0x0101, 1)):
        raw_write(initial, WALL + 32 * slot + 26, 2, tag)
    raw_write(initial, FIRST_PLAYER, 2, 2)
    raw_write(initial, PLAYER_SECTOR + 4, 2, 17)
    for address in CLOCKS:
        raw_write(initial, address, 4, 0xFEEDCAFE)
    raw_write(initial, HEIGHTS + 2 * 0x3A6, 2, -32768)
    raw_write(initial, HEIGHTS + 2, 2, 32767)
    for slot, tile, lotag, hitag, height_z in (
        (0, 0x3A6, 0x8A64, 0xCC01, 0x7FFFFFF0),
        (17, 0x3A9, 0xFA03, 0x0110, 0xFFFF0000),
        (1024, 1, 0xFF64, 0, 0x80000010),
        (4095, 0x3AA, 0x8003, 0xFC01, 0x12345678),
    ):
        sprite = SPRITE + 44 * slot
        for offset, width, value in (
            (0, 4, slot + 27), (4, 4, -slot - 26), (8, 4, height_z),
            (12, 2, 0x7E00), (14, 2, tile), (21, 1, 255), (38, 2, lotag), (40, 2, hitag),
        ):
            raw_write(initial, sprite + offset, width, value)

    def init_stub(image, level):
        assert level == 4
        raw_write(image, CURRENT_LEVEL, 1, 6)

    def finalize_stub(image, sector):
        assert sector == 17
        raw_write(image, INTERPOLATIONS, 4, 23)

    return initial, {INIT_CRUSH: init_stub, FINALIZE: finalize_stub}
