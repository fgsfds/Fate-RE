"""Verified x87 status-word merges in the original emulator frame."""
RAW_OFFSETS = (
    0x8d63a,
    0x8ea59,
)

CLEAR_TAG_OFFSETS = (
    0x8d611,
    0x8ea66,
)

SET_TAG_OFFSETS = (
    0x8d61e,
)

TOP_TABLE_OFFSETS = (
    0x8d62b,
    0x8ea4a,
)

CLEAR_TABLE_OFFSETS = (
    0x8d609,
    0x8ea5e,
)

EMPTY_TABLE_OFFSETS = (
    0x8d616,
)

# Status-word loads into DX, with a DS prefix.
STATUS_DX_OFFSETS = (0x8d645, 0x8f97d, 0x8d5f3)

TOP_INDEX_OFFSETS = (0x8d4bc, 0x8d54e)

STATUS_STORE_DX_OFFSETS = (0x8d604, 0x8d656, 0x8f989)
TAG_MERGE_AX_OFFSETS = (0x8f933, 0x8f94a, 0x8f974)
