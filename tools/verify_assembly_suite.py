"""Verify source-assembled bodies and reject overlap with accepted C spans."""
import argparse
import hashlib
import json
from pathlib import Path
from verify_c_leaf import ACTOR_COMMON_REUSED_SPANS
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups, pointer_range
from verification_diagnostics import code_mismatch, relocation_mismatch

CLIPMOVE_PARTS = (
    ('clipmove_asm_5291f', 0x5291f, 6),
    ('clipmove_asm_5293d', 0x5293d, 6),
    ('clipmove_asm_52970', 0x52970, 46),
    ('clipmove_asm_529d9', 0x529d9, 6),
    ('clipmove_asm_52a0e', 0x52a0e, 2),
    ('clipmove_asm_52a35', 0x52a35, 2),
    ('clipmove_asm_52a3b', 0x52a3b, 6),
    ('clipmove_asm_52a4d', 0x52a4d, 6),
    ('clipmove_asm_52a78', 0x52a78, 2),
    ('clipmove_asm_52aba', 0x52aba, 12),
    ('clipmove_asm_52aff', 0x52aff, 2),
    ('clipmove_asm_52b3e', 0x52b3e, 2),
    ('clipmove_asm_52b46', 0x52b46, 2),
    ('clipmove_asm_52b4b', 0x52b4b, 6),
    ('clipmove_asm_52b53', 0x52b53, 2),
    ('clipmove_asm_52b6f', 0x52b6f, 2),
    ('clipmove_asm_52b7f', 0x52b7f, 5),
    ('clipmove_asm_52b8e', 0x52b8e, 2),
    ('clipmove_asm_52ba5', 0x52ba5, 5),
    ('clipmove_asm_52bbf', 0x52bbf, 6),
    ('clipmove_asm_52be0', 0x52be0, 2),
    ('clipmove_asm_52bfb', 0x52bfb, 2),
    ('clipmove_asm_52c0b', 0x52c0b, 2),
    ('clipmove_asm_52c0f', 0x52c0f, 4),
    ('clipmove_asm_52c2e', 0x52c2e, 2),
    ('clipmove_asm_52c48', 0x52c48, 2),
    ('clipmove_asm_52c5a', 0x52c5a, 2),
    ('clipmove_asm_52c63', 0x52c63, 2),
    ('clipmove_asm_52c67', 0x52c67, 2),
    ('clipmove_asm_52c75', 0x52c75, 6),
    ('clipmove_asm_52c7f', 0x52c7f, 9),
)
CLIPMOVE_POINTERS = {
    196: 0x210360, 203: 0x210b60, 210: 0x216b50, 217: 0x217350,
    351: 0x211748, 358: 0x210360, 365: 0x210b60, 382: 0x217350,
    389: 0x216b50, 486: 0x216750, 507: 0x211748, 578: 0x215f50,
    601: 0x215f50, 617: 0x30912e, 637: 0x309154, 691: 0x2fc3ac,
    736: 0x2fc3a4, 769: 0x2fc3ae, 817: 0x2fc3a8}
INPUT_COLLECTOR_POINTERS = {
    0x008: 0x83d03, 0x016: 0x93650, 0x01c: 0xe793c, 0x027: 0xe793c,
    0x02d: 0x82265, 0x034: 0xe793e, 0x03f: 0xe793e, 0x047: 0xf70c8,
    0x04d: 0xe793f, 0x057: 0xe793f, 0x05e: 0x82269, 0x068: 0xf70c8,
    0x06e: 0xe7940, 0x079: 0xe7940, 0x080: 0x8226b, 0x08c: 0x8227b,
    0x096: 0x8228b, 0x09f: 0xf70c8, 0x0a9: 0xe7941, 0x0b4: 0xe7941,
    0x0bb: 0x8226d, 0x0c7: 0x8227d, 0x0d0: 0xf70c8, 0x0da: 0xe7942,
    0x0e5: 0xe7942, 0x0ec: 0x8226f, 0x0f8: 0x8227f, 0x101: 0xf70c8,
    0x10b: 0xe7943, 0x115: 0xe7943, 0x11c: 0x82271, 0x128: 0x82281,
    0x131: 0xf70c8, 0x13b: 0xe7944, 0x146: 0xe7944, 0x14d: 0x82273,
    0x159: 0x82283, 0x162: 0xf70c8, 0x16c: 0xe7945, 0x177: 0xe7945,
    0x17e: 0x82275, 0x18a: 0x82285, 0x193: 0xf70c8, 0x19e: 0x93642,
    0x1a4: 0xe793c, 0x1ae: 0x9363f, 0x1b4: 0xe793c, 0x1bc: 0xf70ec,
    0x1ce: 0xf70ec, 0x1d5: 0x93640, 0x1db: 0xe793c, 0x1e7: 0xf70ec,
    0x1f9: 0xf70ec, 0x205: 0x9363f, 0x20b: 0xe793c, 0x214: 0x93ba3,
    0x221: 0xf70e4, 0x227: 0x93b9f, 0x234: 0xf70e4, 0x23b: 0x93640,
    0x241: 0xe793c, 0x24a: 0x93ba3, 0x257: 0xf70e4, 0x261: 0x93b9f,
    0x26e: 0xf70e4, 0x275: 0x93653, 0x27d: 0xe793c, 0x28a: 0xe793c,
    0x291: 0x8203e, 0x298: 0x93649, 0x2a0: 0xe793c, 0x2ad: 0xe793c,
    0x2b3: 0xe2f8c, 0x2bc: 0xfdee2, 0x2c1: 0xfdedc, 0x2c8: 0xfdeda,
    0x2cf: 0xfdee2, 0x2d9: 0xfdedc, 0x2de: 0xfdeda, 0x2ea: 0x9363d,
    0x2f0: 0xe793c, 0x2f9: 0x105290, 0x307: 0xf70e8, 0x319: 0xf70e8,
    0x320: 0x9363e, 0x326: 0xe793c, 0x32e: 0xf70e8, 0x340: 0xf70e8,
    0x347: 0x9364a, 0x34d: 0xe793c, 0x356: 0x93ba3, 0x361: 0xf70e4,
    0x369: 0x93b9f, 0x376: 0xf70e4, 0x37d: 0x9364b, 0x383: 0xe793c,
    0x38c: 0x93ba3, 0x399: 0xf70e4, 0x3a3: 0x93b9f, 0x3b0: 0xf70e4,
    0x3b5: 0xf70ec, 0x3c7: 0xf70ec, 0x3cd: 0xf70ec, 0x3df: 0xf70ec,
    0x3e5: 0xf70e4, 0x3f7: 0xf70e4, 0x3fd: 0xf70e4, 0x40f: 0xf70e4,
    0x415: 0xf70e8, 0x427: 0xf70e8, 0x42d: 0xf70e8, 0x43f: 0xf70e8,
    0x445: 0xf70e8, 0x45d: 0xf70e8, 0x474: 0xf70e4, 0x479: 0xfdef9,
    0x492: 0xf70e4, 0x4ad: 0xf70ec, 0x4b2: 0xfdefa, 0x4cb: 0xf70ec,
    0x4e6: 0x83be5, 0x4eb: 0xfdefb, 0x4f6: 0x82bfa, 0x504: 0x82bfa,
    0x50f: 0x105290, 0x51f: 0xfdeda, 0x526: 0x10528e, 0x52d: 0x10528c,
    0x536: 0xfdedc, 0x53d: 0x10528e, 0x549: 0x10528c, 0x565: 0x10528e,
    0x580: 0x10528e, 0x587: 0x10528c, 0x5a3: 0x10528c, 0x5be: 0x10528c,
    0x5c5: 0x10528e, 0x5cf: 0x82bf0, 0x5d6: 0x10528c, 0x5e0: 0x82bf2,
    0x5e7: 0xfdee2, 0x5ff: 0x83be5, 0x60b: 0xfdee2, 0x622: 0xfdeda,
    0x629: 0x82bf0, 0x630: 0x82bf2, 0x639: 0xfdedc, 0x640: 0x82bf0,
    0x64a: 0x82bf2, 0x666: 0x82bf2, 0x681: 0x82bf2, 0x695: 0x82bf0,
    0x6ab: 0x82bf0, 0x6ba: 0x82bf0, 0x6c6: 0xfdedc, 0x6cd: 0x82bf4,
    0x6d9: 0x82bf4, 0x6f5: 0x82bf4, 0x710: 0x82bf4, 0x719: 0x82bfc,
    0x723: 0xfdeda, 0x72a: 0xfdee2, 0x730: 0xfdedc, 0x73f: 0x105290,
    0x747: 0x93655, 0x74d: 0xe793c, 0x75e: 0x92c34, 0x769: 0x92c34,
    0x77b: 0x92c34, 0x781: 0xe2f8c, 0x789: 0x93642, 0x78f: 0xe793c,
    0x79d: 0x92c35, 0x7a8: 0x92c35, 0x7b6: 0x92c35, 0x7bd: 0x92c35,
    0x7c5: 0x105292, 0x7cc: 0x105294, 0x7d3: 0x105292, 0x7dc: 0x105296,
    0x7e5: 0x105298, 0x7f0: 0x92c34, 0x7f7: 0xfdef2, 0x806: 0xe2f8c,
    0x80f: 0xe2f8c, 0x821: 0xe2f8c, 0x836: 0xe2f8c, 0x83f: 0xe2f8c,
    0x84f: 0xe2f8c, 0x85e: 0xfdef9, 0x87c: 0xfdef9, 0x897: 0xfdef9,
    0x8a3: 0xfdefb, 0x8b1: 0xfdef2, 0x8ca: 0xfdefb, 0x8e7: 0xfdefa,
    0x8ee: 0xfdefa, 0x8f4: 0xf70c8, 0x8fd: 0xfdefc, 0x903: 0x83d03,
    0x90d: 0x9364c, 0x913: 0xe793c, 0x927: 0xfdefc, 0x933: 0xfdefc,
    0x93a: 0x93645, 0x940: 0xe793c, 0x947: 0xfdefc, 0x952: 0x93646,
    0x959: 0xfdefc, 0x95f: 0xe793c, 0x96e: 0x9364d, 0x975: 0xfdefc,
    0x97b: 0xe793c, 0x98b: 0x9364e, 0x992: 0xfdefc, 0x998: 0xe793c,
    0x9a8: 0x93641, 0x9af: 0xfdefc, 0x9b5: 0xe793c, 0x9c5: 0x93647,
    0x9cc: 0xfdefc, 0x9d2: 0xe793c, 0x9e2: 0x93648, 0x9e9: 0xfdefc,
    0x9ef: 0xe793c, 0x9ff: 0x93644, 0xa06: 0xfdefc, 0xa0c: 0xe793c,
    0xa27: 0x93643, 0xa2e: 0xfdefc, 0xa34: 0xe793c, 0xa4e: 0x105290,
    0xa59: 0xfdefc, 0xa62: 0x83cfc, 0xa75: 0xfdefc, 0xa80: 0x105290,
    0xa8c: 0xfdefc, 0xa9b: 0x82bf6, 0xaab: 0xdac8f, 0xab9: 0x92c3b,
    0xac0: 0x92c37, 0xace: 0x92c39, 0xadc: 0x92c3b, 0xae6: 0x93643,
    0xaec: 0xe793c, 0xaf9: 0x92c37, 0xb00: 0x92c3b, 0xb09: 0x9364f,
    0xb0f: 0xe793c, 0xb1e: 0x92c39, 0xb24: 0x92c3b, 0xb2d: 0x92c37,
    0xb3b: 0x93643, 0xb44: 0x92c37, 0xb4a: 0xe793c, 0xb51: 0x92c39,
    0xb5e: 0x92c39, 0xb65: 0x9364f, 0xb6d: 0xe793c, 0xb73: 0x105290,
    0xb79: 0x83cfc, 0xb7f: 0xfdefc, 0xb8f: 0xf70c8, 0xb98: 0x83cfc,
    0xb9f: 0xe7993, 0xba9: 0xe7993, 0xbb0: 0x83cfe, 0xbbb: 0x83cfe,
    0xbc9: 0x83cfe, 0xbce: 0x2fc0a0, 0xbd5: 0x83cfe, 0xbe0: 0x83d03,
    0xbe8: 0xff87b, 0xbee: 0xff878, 0xbf7: 0xff87b, 0xbfe: 0xff87b,
    0xc03: 0xff87b, 0xc0c: 0xff87b,
}
GETCLIPLINES_PARTS = (
    ('getcliplines_asm_52c88', 0x52c88, 9),
    ('getcliplines_asm_52ca4', 0x52ca4, 6),
    ('getcliplines_asm_52cf0', 0x52cf0, 2),
    ('getcliplines_asm_52cf4', 0x52cf4, 3),
    ('getcliplines_asm_52cfa', 0x52cfa, 12),
    ('getcliplines_asm_52d0e', 0x52d0e, 10),
    ('getcliplines_asm_52d83', 0x52d83, 6),
    ('getcliplines_asm_52dbc', 0x52dbc, 5),
    ('getcliplines_asm_52df1', 0x52df1, 2),
    ('getcliplines_asm_52df5', 0x52df5, 6),
    ('getcliplines_asm_52e05', 0x52e05, 2),
    ('getcliplines_asm_52e0b', 0x52e0b, 6),
    ('getcliplines_asm_52e1b', 0x52e1b, 2),
    ('getcliplines_asm_52e21', 0x52e21, 6),
    ('getcliplines_asm_52e31', 0x52e31, 2),
    ('getcliplines_asm_52e37', 0x52e37, 6),
    ('getcliplines_asm_52e6d', 0x52e6d, 6),
    ('getcliplines_asm_52e75', 0x52e75, 2),
    ('getcliplines_asm_52e81', 0x52e81, 2),
    ('getcliplines_asm_52e9c', 0x52e9c, 2),
    ('getcliplines_asm_52eaa', 0x52eaa, 2),
    ('getcliplines_asm_52ec7', 0x52ec7, 6),
    ('getcliplines_asm_52eda', 0x52eda, 2),
    ('getcliplines_asm_52ee9', 0x52ee9, 2),
    ('getcliplines_asm_52ef6', 0x52ef6, 2),
    ('getcliplines_asm_52f09', 0x52f09, 2),
    ('getcliplines_asm_52f16', 0x52f16, 2),
    ('getcliplines_asm_52f3a', 0x52f3a, 6),
    ('getcliplines_asm_52f85', 0x52f85, 2),
    ('getcliplines_asm_52fd1', 0x52fd1, 2),
    ('getcliplines_asm_52fe1', 0x52fe1, 2),
    ('getcliplines_asm_52ff2', 0x52ff2, 2),
    ('getcliplines_asm_52ffe', 0x52ffe, 2),
    ('getcliplines_asm_5303a', 0x5303a, 2),
    ('getcliplines_asm_5304a', 0x5304a, 2),
    ('getcliplines_asm_5305b', 0x5305b, 2),
    ('getcliplines_asm_53067', 0x53067, 6),
    ('getcliplines_asm_5307a', 0x5307a, 2),
    ('getcliplines_asm_530d1', 0x530d1, 2),
    ('getcliplines_asm_5312c', 0x5312c, 2),
    ('getcliplines_asm_53143', 0x53143, 2),
    ('getcliplines_asm_53181', 0x53181, 2),
    ('getcliplines_asm_5318f', 0x5318f, 2),
    ('getcliplines_asm_5319d', 0x5319d, 2),
    ('getcliplines_asm_531ac', 0x531ac, 2),
    ('getcliplines_asm_531b3', 0x531b3, 2),
    ('getcliplines_asm_531e7', 0x531e7, 6),
    ('getcliplines_asm_531f1', 0x531f1, 5),
    ('getcliplines_asm_531fc', 0x531fc, 5),
    ('getcliplines_asm_53211', 0x53211, 5),
    ('getcliplines_asm_5322f', 0x5322f, 2),
    ('getcliplines_asm_53236', 0x53236, 2),
    ('getcliplines_asm_53244', 0x53244, 6),
    ('getcliplines_asm_5324f', 0x5324f, 6),
    ('getcliplines_asm_5326d', 0x5326d, 8),
    ('getcliplines_asm_53278', 0x53278, 11),
    ('getcliplines_asm_53285', 0x53285, 6),
    ('getcliplines_asm_53293', 0x53293, 6),
    ('getcliplines_asm_5329d', 0x5329d, 6),
    ('getcliplines_asm_532ab', 0x532ab, 6),
    ('getcliplines_asm_532b5', 0x532b5, 6),
    ('getcliplines_asm_532db', 0x532db, 2),
    ('getcliplines_asm_532ea', 0x532ea, 2),
    ('getcliplines_asm_53301', 0x53301, 2),
    ('getcliplines_asm_5334c', 0x5334c, 6),
    ('getcliplines_asm_53354', 0x53354, 6),
    ('getcliplines_asm_53370', 0x53370, 2),
    ('getcliplines_asm_533af', 0x533af, 2),
    ('getcliplines_asm_533d2', 0x533d2, 5),
    ('getcliplines_asm_533f4', 0x533f4, 2),
    ('getcliplines_asm_53403', 0x53403, 2),
    ('getcliplines_asm_5341a', 0x5341a, 2),
    ('getcliplines_asm_53467', 0x53467, 6),
    ('getcliplines_asm_5346f', 0x5346f, 6),
    ('getcliplines_asm_5349a', 0x5349a, 2),
    ('getcliplines_asm_534ec', 0x534ec, 6),
    ('getcliplines_asm_53502', 0x53502, 6),
    ('getcliplines_asm_53518', 0x53518, 6),
    ('getcliplines_asm_53536', 0x53536, 6),
    ('getcliplines_asm_53560', 0x53560, 6),
    ('getcliplines_asm_53584', 0x53584, 6),
    ('getcliplines_asm_535ad', 0x535ad, 6),
    ('getcliplines_asm_535db', 0x535db, 2),
    ('getcliplines_asm_53605', 0x53605, 2),
    ('getcliplines_asm_5360c', 0x5360c, 6),
    ('getcliplines_asm_5366d', 0x5366d, 2),
    ('getcliplines_asm_53696', 0x53696, 5),
    ('getcliplines_asm_536c7', 0x536c7, 6),
    ('getcliplines_asm_536f2', 0x536f2, 5),
    ('getcliplines_asm_5371c', 0x5371c, 6),
    ('getcliplines_asm_53724', 0x53724, 6),
    ('getcliplines_asm_53731', 0x53731, 2),
    ('getcliplines_asm_5374a', 0x5374a, 6),
    ('getcliplines_asm_5378e', 0x5378e, 2),
    ('getcliplines_asm_5379b', 0x5379b, 2),
    ('getcliplines_asm_53819', 0x53819, 15),
    ('getcliplines_asm_53846', 0x53846, 15),
    ('getcliplines_asm_5386c', 0x5386c, 6),
    ('getcliplines_asm_53888', 0x53888, 6),
    ('getcliplines_asm_538a6', 0x538a6, 6),
    ('getcliplines_asm_538cd', 0x538cd, 6),
    ('getcliplines_asm_5390e', 0x5390e, 6),
    ('getcliplines_asm_53933', 0x53933, 6),
    ('getcliplines_asm_53967', 0x53967, 2),
    ('getcliplines_asm_53996', 0x53996, 6),
    ('getcliplines_asm_539d2', 0x539d2, 5),
    ('getcliplines_asm_53a01', 0x53a01, 2),
    ('getcliplines_asm_53a31', 0x53a31, 2),
    ('getcliplines_asm_53aa8', 0x53aa8, 2),
    ('getcliplines_asm_53ad7', 0x53ad7, 6),
    ('getcliplines_asm_53b13', 0x53b13, 5),
    ('getcliplines_asm_53b3e', 0x53b3e, 2),
    ('getcliplines_asm_53b6e', 0x53b6e, 2),
    ('getcliplines_asm_53bc5', 0x53bc5, 6),
    ('getcliplines_asm_53bdc', 0x53bdc, 17),
)
GETCLIPLINES_POINTERS = {
    0x015: 0x309136, 0x078: 0x25fa60, 0x08a: 0x25fa60, 0x0e4: 0x30912e,
    0x0ea: 0x215f50, 0x0f5: 0x30912e, 0x105: 0x215f50, 0x114: 0x2fc3a0,
    0x123: 0x2b10a0, 0x14a: 0x2b10a0, 0x2a1: 0x2fc3a0, 0x2ad: 0x94185,
    0x31f: 0x215f50, 0x388: 0x215f50, 0x4fe: 0x30912e, 0x511: 0x215f50,
    0x530: 0x30912e, 0x53b: 0x30912e, 0x547: 0x215f50, 0x57d: 0x215f50,
    0x585: 0x30891e, 0x593: 0x2840a0, 0x63b: 0x274020, 0x674: 0x26d3a2,
    0x67d: 0x26d3a0, 0x759: 0x274020, 0x78d: 0x26d3a2, 0x796: 0x26d3a0,
    0x7f4: 0x26d3a0, 0x82a: 0x2b00a0, 0x845: 0x2b00a0, 0x850: 0x272020,
    0x8f0: 0x2b00a0, 0x918: 0x2b00a0, 0xacf: 0x26d3a0, 0xae7: 0x26d3a0,
    0xb25: 0x2b00a0, 0xb31: 0x272020, 0xb39: 0x274020, 0xb7b: 0x2b00a0,
    0xbba: 0x2190b0, 0xbe0: 0x219110, 0xbec: 0x2190b0, 0xbfc: 0x2190b4,
    0xc0f: 0x219110, 0xc16: 0x219114, 0xc27: 0x2190b4, 0xc30: 0x2190b8,
    0xc35: 0x2190b0, 0xc41: 0x2190bc, 0xc4e: 0x219114, 0xc57: 0x219118,
    0xc5c: 0x219110, 0xc64: 0x21911c, 0xc7a: 0x2b00a0, 0xca2: 0x2b00a0,
    0xcb7: 0x219114, 0xcc0: 0x2190b0, 0xccc: 0x2190b4, 0xcd4: 0x219110,
    0xce7: 0x219110, 0xced: 0x2190b0, 0xcf4: 0x219114, 0xcfa: 0x2190b4,
    0xd27: 0x219110, 0xd2d: 0x219114, 0xd3c: 0x2190b0, 0xd42: 0x2190b4,
    0xd55: 0x2190b8, 0xd5a: 0x21911c, 0xd67: 0x2190bc, 0xd6c: 0x219118,
    0xd82: 0x219118, 0xd8d: 0x2190b8, 0xd98: 0x21911c, 0xd9e: 0x2190bc,
    0xdbe: 0x219118, 0xdc4: 0x2190b8, 0xdd6: 0x21911c, 0xddd: 0x2190bc,
    0xdf0: 0x2190b4, 0xdfb: 0x219118, 0xe0e: 0x2190b8, 0xe13: 0x219114,
    0xe28: 0x219114, 0xe2e: 0x2190b4, 0xe35: 0x219118, 0xe3b: 0x2190b8,
    0xe68: 0x219114, 0xe6e: 0x219118, 0xe7d: 0x2190b4, 0xe83: 0x2190b8,
    0xe92: 0x2190bc, 0xe97: 0x219110, 0xea4: 0x2190b0, 0xea9: 0x21911c,
    0xebf: 0x21911c, 0xeca: 0x2190bc, 0xed5: 0x219110, 0xedb: 0x2190b0,
    0xefb: 0x21911c, 0xf01: 0x2190bc, 0xf13: 0x219110, 0xf1a: 0x2190b0,
    0xf2f: 0x279ca0, 0xf4e: 0x30912e,
}
GETZRANGE_PARTS = (
    ('getzrange_asm_562f9', 0x562f9, 9),
    ('getzrange_asm_56307', 0x56307, 2),
    ('getzrange_asm_5633d', 0x5633d, 5),
    ('getzrange_asm_56409', 0x56409, 5),
    ('getzrange_asm_56418', 0x56418, 6),
    ('getzrange_asm_5643b', 0x5643b, 2),
    ('getzrange_asm_5643f', 0x5643f, 6),
    ('getzrange_asm_5644f', 0x5644f, 2),
    ('getzrange_asm_56453', 0x56453, 6),
    ('getzrange_asm_56465', 0x56465, 2),
    ('getzrange_asm_56469', 0x56469, 6),
    ('getzrange_asm_56475', 0x56475, 2),
    ('getzrange_asm_56479', 0x56479, 6),
    ('getzrange_asm_564a7', 0x564a7, 6),
    ('getzrange_asm_564af', 0x564af, 2),
    ('getzrange_asm_564b5', 0x564b5, 2),
    ('getzrange_asm_564cb', 0x564cb, 2),
    ('getzrange_asm_564d1', 0x564d1, 2),
    ('getzrange_asm_564ee', 0x564ee, 6),
    ('getzrange_asm_564fc', 0x564fc, 2),
    ('getzrange_asm_56509', 0x56509, 6),
    ('getzrange_asm_5651b', 0x5651b, 2),
    ('getzrange_asm_56528', 0x56528, 6),
    ('getzrange_asm_56551', 0x56551, 2),
    ('getzrange_asm_56561', 0x56561, 2),
    ('getzrange_asm_56577', 0x56577, 6),
    ('getzrange_asm_5658b', 0x5658b, 2),
    ('getzrange_asm_5659a', 0x5659a, 6),
    ('getzrange_asm_565b0', 0x565b0, 2),
    ('getzrange_asm_565bc', 0x565bc, 2),
    ('getzrange_asm_565c8', 0x565c8, 2),
    ('getzrange_asm_565cf', 0x565cf, 2),
    ('getzrange_asm_56608', 0x56608, 2),
    ('getzrange_asm_5660c', 0x5660c, 6),
    ('getzrange_asm_56621', 0x56621, 2),
    ('getzrange_asm_56625', 0x56625, 6),
    ('getzrange_asm_56636', 0x56636, 2),
    ('getzrange_asm_5663a', 0x5663a, 6),
    ('getzrange_asm_5664b', 0x5664b, 2),
    ('getzrange_asm_5664f', 0x5664f, 6),
    ('getzrange_asm_5665c', 0x5665c, 2),
    ('getzrange_asm_56662', 0x56662, 2),
    ('getzrange_asm_56675', 0x56675, 2),
    ('getzrange_asm_5667b', 0x5667b, 2),
    ('getzrange_asm_56689', 0x56689, 2),
    ('getzrange_asm_566d6', 0x566d6, 2),
    ('getzrange_asm_56700', 0x56700, 6),
    ('getzrange_asm_56718', 0x56718, 6),
    ('getzrange_asm_56724', 0x56724, 5),
    ('getzrange_asm_56739', 0x56739, 5),
    ('getzrange_asm_56758', 0x56758, 2),
    ('getzrange_asm_56761', 0x56761, 2),
    ('getzrange_asm_5676f', 0x5676f, 6),
    ('getzrange_asm_56781', 0x56781, 6),
    ('getzrange_asm_567a7', 0x567a7, 23),
    ('getzrange_asm_567c1', 0x567c1, 6),
    ('getzrange_asm_567ed', 0x567ed, 2),
    ('getzrange_asm_567f3', 0x567f3, 6),
    ('getzrange_asm_56803', 0x56803, 2),
    ('getzrange_asm_56809', 0x56809, 6),
    ('getzrange_asm_5683b', 0x5683b, 2),
    ('getzrange_asm_56853', 0x56853, 2),
    ('getzrange_asm_56893', 0x56893, 5),
    ('getzrange_asm_56931', 0x56931, 6),
    ('getzrange_asm_56945', 0x56945, 6),
    ('getzrange_asm_56953', 0x56953, 6),
    ('getzrange_asm_56965', 0x56965, 6),
    ('getzrange_asm_5698c', 0x5698c, 6),
    ('getzrange_asm_569be', 0x569be, 2),
    ('getzrange_asm_569d6', 0x569d6, 2),
    ('getzrange_asm_56a17', 0x56a17, 5),
    ('getzrange_asm_56a32', 0x56a32, 2),
    ('getzrange_asm_56a5d', 0x56a5d, 6),
    ('getzrange_asm_56b4f', 0x56b4f, 15),
    ('getzrange_asm_56b80', 0x56b80, 15),
    ('getzrange_asm_56bae', 0x56bae, 6),
    ('getzrange_asm_56bba', 0x56bba, 6),
    ('getzrange_asm_56bd8', 0x56bd8, 6),
    ('getzrange_asm_56c03', 0x56c03, 6),
    ('getzrange_asm_56c4c', 0x56c4c, 6),
    ('getzrange_asm_56c71', 0x56c71, 6),
    ('getzrange_asm_56cb5', 0x56cb5, 2),
    ('getzrange_asm_56cbf', 0x56cbf, 2),
    ('getzrange_asm_56ceb', 0x56ceb, 2),
    ('getzrange_asm_56cf2', 0x56cf2, 2),
    ('getzrange_asm_56d04', 0x56d04, 2),
    ('getzrange_asm_56d0e', 0x56d0e, 2),
    ('getzrange_asm_56d33', 0x56d33, 2),
    ('getzrange_asm_56d37', 0x56d37, 2),
    ('getzrange_asm_56d4d', 0x56d4d, 2),
    ('getzrange_asm_56d5b', 0x56d5b, 2),
    ('getzrange_asm_56d8b', 0x56d8b, 2),
    ('getzrange_asm_56d92', 0x56d92, 2),
    ('getzrange_asm_56da4', 0x56da4, 2),
    ('getzrange_asm_56db2', 0x56db2, 2),
    ('getzrange_asm_56de2', 0x56de2, 2),
    ('getzrange_asm_56de9', 0x56de9, 2),
    ('getzrange_asm_56dfb', 0x56dfb, 2),
    ('getzrange_asm_56e06', 0x56e06, 2),
    ('getzrange_asm_56e11', 0x56e11, 2),
    ('getzrange_asm_56e30', 0x56e30, 2),
    ('getzrange_asm_56e3b', 0x56e3b, 2),
    ('getzrange_asm_56e67', 0x56e67, 6),
    ('getzrange_asm_56e7e', 0x56e7e, 17),
)
GETZRANGE_POINTERS = {
    0x0ca: 0x215f50, 0x0d5: 0x30912e, 0x0e1: 0x215f50, 0x0f0: 0x2fc3a0,
    0x0ff: 0x2b10a0, 0x12a: 0x2b10a0, 0x24c: 0x94185, 0x251: 0x2fc3a0,
    0x2aa: 0x30912e, 0x2bd: 0x215f50, 0x2da: 0x30912e, 0x2ee: 0x215f50,
    0x2fc: 0x30912e, 0x415: 0x30912e, 0x434: 0x215f50, 0x43c: 0x30891e,
    0x44a: 0x2840a0, 0x525: 0x274020, 0x555: 0x26d3a2, 0x55e: 0x26d3a0,
    0x5a6: 0x26d3a0, 0x5f0: 0x2b00a0, 0x613: 0x2b00a0, 0x61e: 0x272020,
    0x6a8: 0x274020, 0x6d8: 0x26d3a2, 0x6e1: 0x26d3a0, 0x771: 0x26d3a0,
    0x77b: 0x26d3a0, 0x7e7: 0x2b00a0, 0x7f7: 0x2b00a0, 0x803: 0x272020,
    0x80b: 0x274020, 0x94a: 0x2b00a0, 0x96f: 0x2b00a0, 0xb60: 0x279ca0,
    0xb7f: 0x30912e,
}
NEARTAG_PARTS = (
    ('neartag_asm_51fc1', 0x51fc1, 6),
    ('neartag_asm_52002', 0x52002, 6),
    ('neartag_asm_52014', 0x52014, 6),
    ('neartag_asm_5201d', 0x5201d, 6),
    ('neartag_asm_5203e', 0x5203e, 6),
    ('neartag_asm_52066', 0x52066, 6),
    ('neartag_asm_520e0', 0x520e0, 5),
    ('neartag_asm_52116', 0x52116, 2),
    ('neartag_asm_52126', 0x52126, 2),
    ('neartag_asm_5213d', 0x5213d, 2),
    ('neartag_asm_52154', 0x52154, 2),
    ('neartag_asm_5216b', 0x5216b, 2),
    ('neartag_asm_52180', 0x52180, 2),
    ('neartag_asm_52187', 0x52187, 2),
    ('neartag_asm_5219c', 0x5219c, 2),
    ('neartag_asm_521a3', 0x521a3, 2),
    ('neartag_asm_521b0', 0x521b0, 2),
    ('neartag_asm_521b8', 0x521b8, 6),
    ('neartag_asm_521ea', 0x521ea, 6),
    ('neartag_asm_5222b', 0x5222b, 6),
    ('neartag_asm_52238', 0x52238, 6),
    ('neartag_asm_52247', 0x52247, 2),
    ('neartag_asm_5225f', 0x5225f, 2),
    ('neartag_asm_522b1', 0x522b1, 15),
    ('neartag_asm_522e3', 0x522e3, 2),
    ('neartag_asm_522ee', 0x522ee, 2),
    ('neartag_asm_522f8', 0x522f8, 2),
    ('neartag_asm_522fd', 0x522fd, 2),
    ('neartag_asm_52301', 0x52301, 2),
    ('neartag_asm_52332', 0x52332, 6),
    ('neartag_asm_52345', 0x52345, 5),
    ('neartag_asm_52368', 0x52368, 2),
    ('neartag_asm_5236f', 0x5236f, 2),
    ('neartag_asm_52386', 0x52386, 2),
    ('neartag_asm_5238d', 0x5238d, 2),
    ('neartag_asm_5239a', 0x5239a, 6),
    ('neartag_asm_523db', 0x523db, 6),
    ('neartag_asm_523ef', 0x523ef, 6),
    ('neartag_asm_523fd', 0x523fd, 4),
    ('neartag_asm_5242c', 0x5242c, 2),
    ('neartag_asm_52442', 0x52442, 15),
    ('neartag_asm_5247b', 0x5247b, 6),
    ('neartag_asm_5248d', 0x5248d, 6),
    ('neartag_asm_524bd', 0x524bd, 4),
    ('neartag_asm_524c9', 0x524c9, 4),
    ('neartag_asm_524f5', 0x524f5, 6),
    ('neartag_asm_52501', 0x52501, 4),
    ('neartag_asm_52513', 0x52513, 4),
    ('neartag_asm_52531', 0x52531, 2),
    ('neartag_asm_5253f', 0x5253f, 2),
    ('neartag_asm_5254e', 0x5254e, 2),
    ('neartag_asm_5255c', 0x5255c, 2),
    ('neartag_asm_52564', 0x52564, 2),
    ('neartag_asm_525b4', 0x525b4, 15),
    ('neartag_asm_525f6', 0x525f6, 6),
    ('neartag_asm_5260c', 0x5260c, 6),
    ('neartag_asm_52614', 0x52614, 9),
)
NEARTAG_POINTERS = {
    0x076: 0x2b00a0, 0x09c: 0x2b00a0, 0x0b6: 0x215f50, 0x0e4: 0x215f50,
    0x0fa: 0x2fc3a0, 0x102: 0x2fc3a2, 0x11b: 0x2b10a0, 0x135: 0x2b10a0,
    0x177: 0x2fc3c2, 0x1a5: 0x2fc3c4, 0x2cb: 0x2b00a0, 0x2e3: 0x2b00a0,
    0x333: 0x215f50, 0x354: 0x215f50, 0x380: 0x30891e, 0x39e: 0x2840a0,
    0x451: 0x274020, 0x483: 0x26d3a2, 0x48c: 0x26d3a0, 0x520: 0x272020,
    0x5cc: 0x2b00a0, 0x5e4: 0x2b00a0, 0x627: 0x279ca0,
}
ROTATED_SPRITE_PARTS = (
    ('rotated_sprite_asm_573ac', 0x573ac, 9),
    ('rotated_sprite_asm_573f7', 0x573f7, 2),
    ('rotated_sprite_asm_57401', 0x57401, 2),
    ('rotated_sprite_asm_5744f', 0x5744f, 2),
    ('rotated_sprite_asm_5749a', 0x5749a, 11),
    ('rotated_sprite_asm_574d3', 0x574d3, 2),
    ('rotated_sprite_asm_574da', 0x574da, 6),
    ('rotated_sprite_asm_574e6', 0x574e6, 2),
    ('rotated_sprite_asm_574f8', 0x574f8, 4),
    ('rotated_sprite_asm_57502', 0x57502, 2),
    ('rotated_sprite_asm_5750a', 0x5750a, 4),
    ('rotated_sprite_asm_57531', 0x57531, 6),
    ('rotated_sprite_asm_57541', 0x57541, 6),
    ('rotated_sprite_asm_57553', 0x57553, 6),
    ('rotated_sprite_asm_57566', 0x57566, 6),
    ('rotated_sprite_asm_57583', 0x57583, 2),
    ('rotated_sprite_asm_57593', 0x57593, 2),
    ('rotated_sprite_asm_575a2', 0x575a2, 6),
    ('rotated_sprite_asm_575b9', 0x575b9, 6),
    ('rotated_sprite_asm_575c3', 0x575c3, 2),
    ('rotated_sprite_asm_57645', 0x57645, 4),
    ('rotated_sprite_asm_57656', 0x57656, 2),
    ('rotated_sprite_asm_5765e', 0x5765e, 2),
    ('rotated_sprite_asm_57662', 0x57662, 2),
    ('rotated_sprite_asm_5766a', 0x5766a, 6),
    ('rotated_sprite_asm_5767e', 0x5767e, 4),
    ('rotated_sprite_asm_57688', 0x57688, 2),
    ('rotated_sprite_asm_57690', 0x57690, 2),
    ('rotated_sprite_asm_57698', 0x57698, 2),
    ('rotated_sprite_asm_576a0', 0x576a0, 6),
    ('rotated_sprite_asm_576fc', 0x576fc, 4),
    ('rotated_sprite_asm_57702', 0x57702, 4),
    ('rotated_sprite_asm_5770e', 0x5770e, 2),
    ('rotated_sprite_asm_57716', 0x57716, 2),
    ('rotated_sprite_asm_5771a', 0x5771a, 2),
    ('rotated_sprite_asm_57722', 0x57722, 6),
    ('rotated_sprite_asm_57740', 0x57740, 2),
    ('rotated_sprite_asm_57748', 0x57748, 2),
    ('rotated_sprite_asm_57750', 0x57750, 2),
    ('rotated_sprite_asm_57758', 0x57758, 6),
    ('rotated_sprite_asm_5779f', 0x5779f, 11),
    ('rotated_sprite_asm_577af', 0x577af, 1),
    ('rotated_sprite_asm_577ba', 0x577ba, 5),
    ('rotated_sprite_asm_577e6', 0x577e6, 2),
    ('rotated_sprite_asm_577fd', 0x577fd, 2),
    ('rotated_sprite_asm_57805', 0x57805, 6),
    ('rotated_sprite_asm_57838', 0x57838, 2),
    ('rotated_sprite_asm_5783e', 0x5783e, 2),
    ('rotated_sprite_asm_57852', 0x57852, 6),
    ('rotated_sprite_asm_57868', 0x57868, 2),
    ('rotated_sprite_asm_5787c', 0x5787c, 6),
    ('rotated_sprite_asm_57897', 0x57897, 8),
    ('rotated_sprite_asm_578ad', 0x578ad, 7),
    ('rotated_sprite_asm_578bd', 0x578bd, 6),
    ('rotated_sprite_asm_578cf', 0x578cf, 7),
    ('rotated_sprite_asm_578de', 0x578de, 11),
    ('rotated_sprite_asm_578f9', 0x578f9, 2),
    ('rotated_sprite_asm_57913', 0x57913, 2),
    ('rotated_sprite_asm_5795e', 0x5795e, 2),
    ('rotated_sprite_asm_57962', 0x57962, 4),
    ('rotated_sprite_asm_57978', 0x57978, 2),
    ('rotated_sprite_asm_5797c', 0x5797c, 4),
    ('rotated_sprite_asm_579b3', 0x579b3, 33),
    ('rotated_sprite_asm_579eb', 0x579eb, 2),
    ('rotated_sprite_asm_579fb', 0x579fb, 2),
    ('rotated_sprite_asm_57a0c', 0x57a0c, 6),
    ('rotated_sprite_asm_57a23', 0x57a23, 6),
    ('rotated_sprite_asm_57a2d', 0x57a2d, 2),
    ('rotated_sprite_asm_57a64', 0x57a64, 4),
    ('rotated_sprite_asm_57a6b', 0x57a6b, 3),
    ('rotated_sprite_asm_57a72', 0x57a72, 1),
    ('rotated_sprite_asm_57a77', 0x57a77, 2),
    ('rotated_sprite_asm_57a86', 0x57a86, 15),
    ('rotated_sprite_asm_57aab', 0x57aab, 15),
    ('rotated_sprite_asm_57ace', 0x57ace, 2),
    ('rotated_sprite_asm_57b00', 0x57b00, 2),
    ('rotated_sprite_asm_57b10', 0x57b10, 2),
    ('rotated_sprite_asm_57b1a', 0x57b1a, 2),
    ('rotated_sprite_asm_57b3c', 0x57b3c, 6),
    ('rotated_sprite_asm_57b4b', 0x57b4b, 11),
    ('rotated_sprite_asm_57b63', 0x57b63, 6),
    ('rotated_sprite_asm_57b74', 0x57b74, 6),
    ('rotated_sprite_asm_57b83', 0x57b83, 7),
    ('rotated_sprite_asm_57b94', 0x57b94, 2),
    ('rotated_sprite_asm_57baf', 0x57baf, 4),
    ('rotated_sprite_asm_57bf0', 0x57bf0, 5),
    ('rotated_sprite_asm_57c04', 0x57c04, 2),
    ('rotated_sprite_asm_57c0f', 0x57c0f, 5),
    ('rotated_sprite_asm_57c56', 0x57c56, 2),
    ('rotated_sprite_asm_57c65', 0x57c65, 2),
    ('rotated_sprite_asm_57c7f', 0x57c7f, 2),
    ('rotated_sprite_asm_57c95', 0x57c95, 6),
    ('rotated_sprite_asm_57d1f', 0x57d1f, 9),
    ('rotated_sprite_asm_57d40', 0x57d40, 2),
    ('rotated_sprite_asm_57d44', 0x57d44, 2),
    ('rotated_sprite_asm_57d52', 0x57d52, 8),
    ('rotated_sprite_asm_57d62', 0x57d62, 8),
    ('rotated_sprite_asm_57d72', 0x57d72, 6),
    ('rotated_sprite_asm_57d89', 0x57d89, 8),
    ('rotated_sprite_asm_57d98', 0x57d98, 10),
    ('rotated_sprite_asm_57dab', 0x57dab, 10),
    ('rotated_sprite_asm_57dbf', 0x57dbf, 4),
    ('rotated_sprite_asm_57dec', 0x57dec, 31),
    ('rotated_sprite_asm_57e19', 0x57e19, 2),
    ('rotated_sprite_asm_57e59', 0x57e59, 7),
    ('rotated_sprite_asm_57e92', 0x57e92, 5),
    ('rotated_sprite_asm_57ea0', 0x57ea0, 7),
    ('rotated_sprite_asm_57edb', 0x57edb, 5),
    ('rotated_sprite_asm_57ee9', 0x57ee9, 11),
    ('rotated_sprite_asm_57f28', 0x57f28, 10),
    ('rotated_sprite_asm_57f34', 0x57f34, 2),
    ('rotated_sprite_asm_57f7f', 0x57f7f, 2),
    ('rotated_sprite_asm_57fce', 0x57fce, 2),
    ('rotated_sprite_asm_5801d', 0x5801d, 2),
    ('rotated_sprite_asm_5806f', 0x5806f, 2),
    ('rotated_sprite_asm_580ae', 0x580ae, 2),
    ('rotated_sprite_asm_580c7', 0x580c7, 2),
    ('rotated_sprite_asm_580e0', 0x580e0, 9),
    ('rotated_sprite_asm_58110', 0x58110, 6),
    ('rotated_sprite_asm_5811a', 0x5811a, 9),
    ('rotated_sprite_asm_5814c', 0x5814c, 6),
    ('rotated_sprite_asm_58156', 0x58156, 13),
    ('rotated_sprite_asm_5818c', 0x5818c, 36),
    ('rotated_sprite_asm_581be', 0x581be, 2),
    ('rotated_sprite_asm_581fe', 0x581fe, 7),
    ('rotated_sprite_asm_58237', 0x58237, 5),
    ('rotated_sprite_asm_58245', 0x58245, 7),
    ('rotated_sprite_asm_58280', 0x58280, 5),
    ('rotated_sprite_asm_5828e', 0x5828e, 11),
    ('rotated_sprite_asm_582cd', 0x582cd, 10),
    ('rotated_sprite_asm_582d9', 0x582d9, 2),
    ('rotated_sprite_asm_58312', 0x58312, 5),
    ('rotated_sprite_asm_58324', 0x58324, 2),
    ('rotated_sprite_asm_58361', 0x58361, 5),
    ('rotated_sprite_asm_58373', 0x58373, 2),
    ('rotated_sprite_asm_583b0', 0x583b0, 5),
    ('rotated_sprite_asm_583c2', 0x583c2, 2),
    ('rotated_sprite_asm_583ff', 0x583ff, 5),
    ('rotated_sprite_asm_58414', 0x58414, 2),
    ('rotated_sprite_asm_58453', 0x58453, 2),
    ('rotated_sprite_asm_5846c', 0x5846c, 2),
    ('rotated_sprite_asm_58485', 0x58485, 9),
    ('rotated_sprite_asm_584b5', 0x584b5, 6),
    ('rotated_sprite_asm_584bf', 0x584bf, 9),
    ('rotated_sprite_asm_584f1', 0x584f1, 6),
    ('rotated_sprite_asm_584fb', 0x584fb, 9),
    ('rotated_sprite_asm_5852d', 0x5852d, 6),
    ('rotated_sprite_asm_58538', 0x58538, 3),
    ('rotated_sprite_asm_58541', 0x58541, 11),
    ('rotated_sprite_asm_5856e', 0x5856e, 4),
    ('rotated_sprite_asm_5857d', 0x5857d, 3),
    ('rotated_sprite_asm_58584', 0x58584, 11),
    ('rotated_sprite_asm_58599', 0x58599, 5),
    ('rotated_sprite_asm_585a3', 0x585a3, 9),
    ('rotated_sprite_asm_585c0', 0x585c0, 2),
    ('rotated_sprite_asm_585ee', 0x585ee, 2),
    ('rotated_sprite_asm_585fb', 0x585fb, 2),
    ('rotated_sprite_asm_58605', 0x58605, 4),
    ('rotated_sprite_asm_58610', 0x58610, 5),
    ('rotated_sprite_asm_58646', 0x58646, 2),
    ('rotated_sprite_asm_58659', 0x58659, 2),
    ('rotated_sprite_asm_58673', 0x58673, 2),
    ('rotated_sprite_asm_5868d', 0x5868d, 6),
    ('rotated_sprite_asm_5869a', 0x5869a, 6),
    ('rotated_sprite_asm_586ae', 0x586ae, 6),
    ('rotated_sprite_asm_586bb', 0x586bb, 7),
    ('rotated_sprite_asm_58721', 0x58721, 2),
    ('rotated_sprite_asm_58725', 0x58725, 2),
    ('rotated_sprite_asm_5875b', 0x5875b, 2),
    ('rotated_sprite_asm_58765', 0x58765, 2),
    ('rotated_sprite_asm_5878c', 0x5878c, 5),
    ('rotated_sprite_asm_5879f', 0x5879f, 2),
    ('rotated_sprite_asm_587b2', 0x587b2, 5),
    ('rotated_sprite_asm_587c5', 0x587c5, 2),
    ('rotated_sprite_asm_587d8', 0x587d8, 5),
    ('rotated_sprite_asm_587f6', 0x587f6, 6),
    ('rotated_sprite_asm_58806', 0x58806, 10),
    ('rotated_sprite_asm_588a9', 0x588a9, 10),
    ('rotated_sprite_asm_588bb', 0x588bb, 6),
    ('rotated_sprite_asm_588e6', 0x588e6, 5),
    ('rotated_sprite_asm_588f9', 0x588f9, 2),
    ('rotated_sprite_asm_5890c', 0x5890c, 2),
    ('rotated_sprite_asm_5891c', 0x5891c, 2),
    ('rotated_sprite_asm_5893a', 0x5893a, 6),
    ('rotated_sprite_asm_58947', 0x58947, 7),
    ('rotated_sprite_asm_589ad', 0x589ad, 2),
    ('rotated_sprite_asm_589b1', 0x589b1, 2),
    ('rotated_sprite_asm_589e7', 0x589e7, 6),
    ('rotated_sprite_asm_589f5', 0x589f5, 6),
    ('rotated_sprite_asm_58a20', 0x58a20, 5),
    ('rotated_sprite_asm_58a32', 0x58a32, 6),
    ('rotated_sprite_asm_58a46', 0x58a46, 2),
    ('rotated_sprite_asm_58a56', 0x58a56, 2),
    ('rotated_sprite_asm_58a69', 0x58a69, 5),
    ('rotated_sprite_asm_58a7c', 0x58a7c, 2),
    ('rotated_sprite_asm_58a8f', 0x58a8f, 5),
    ('rotated_sprite_asm_58aa4', 0x58aa4, 6),
    ('rotated_sprite_asm_58abb', 0x58abb, 2),
    ('rotated_sprite_asm_58acb', 0x58acb, 2),
    ('rotated_sprite_asm_58ade', 0x58ade, 2),
    ('rotated_sprite_asm_58aee', 0x58aee, 2),
    ('rotated_sprite_asm_58b0f', 0x58b0f, 6),
    ('rotated_sprite_asm_58b1c', 0x58b1c, 7),
    ('rotated_sprite_asm_58ba7', 0x58ba7, 6),
    ('rotated_sprite_asm_58bb5', 0x58bb5, 6),
    ('rotated_sprite_asm_58be0', 0x58be0, 14),
    ('rotated_sprite_asm_58c0e', 0x58c0e, 2),
    ('rotated_sprite_asm_58c2f', 0x58c2f, 2),
    ('rotated_sprite_asm_58c3e', 0x58c3e, 2),
    ('rotated_sprite_asm_58c64', 0x58c64, 1),
    ('rotated_sprite_asm_58c76', 0x58c76, 6),
    ('rotated_sprite_asm_58c8a', 0x58c8a, 6),
    ('rotated_sprite_asm_58c97', 0x58c97, 7),
    ('rotated_sprite_asm_58ca7', 0x58ca7, 7),
    ('rotated_sprite_asm_58ccb', 0x58ccb, 7),
    ('rotated_sprite_asm_58d27', 0x58d27, 2),
    ('rotated_sprite_asm_58d31', 0x58d31, 2),
    ('rotated_sprite_asm_58d43', 0x58d43, 6),
    ('rotated_sprite_asm_58d5a', 0x58d5a, 9),
    ('rotated_sprite_asm_58d75', 0x58d75, 6),
    ('rotated_sprite_asm_58d86', 0x58d86, 9),
    ('rotated_sprite_asm_58da1', 0x58da1, 6),
    ('rotated_sprite_asm_58db2', 0x58db2, 5),
    ('rotated_sprite_asm_58dcb', 0x58dcb, 7),
    ('rotated_sprite_asm_58de4', 0x58de4, 2),
    ('rotated_sprite_asm_58df6', 0x58df6, 2),
    ('rotated_sprite_asm_58e0e', 0x58e0e, 2),
    ('rotated_sprite_asm_58e26', 0x58e26, 2),
    ('rotated_sprite_asm_58e4c', 0x58e4c, 2),
    ('rotated_sprite_asm_58e53', 0x58e53, 2),
    ('rotated_sprite_asm_58e5a', 0x58e5a, 9),
    ('rotated_sprite_asm_58eb0', 0x58eb0, 2),
    ('rotated_sprite_asm_58ebf', 0x58ebf, 2),
    ('rotated_sprite_asm_58ed6', 0x58ed6, 2),
    ('rotated_sprite_asm_58eec', 0x58eec, 6),
    ('rotated_sprite_asm_58eff', 0x58eff, 20),
    ('rotated_sprite_asm_58f42', 0x58f42, 2),
    ('rotated_sprite_asm_58f73', 0x58f73, 2),
    ('rotated_sprite_asm_58fbe', 0x58fbe, 26),
    ('rotated_sprite_asm_58fe1', 0x58fe1, 22),
    ('rotated_sprite_asm_59017', 0x59017, 2),
    ('rotated_sprite_asm_5909a', 0x5909a, 2),
    ('rotated_sprite_asm_590a5', 0x590a5, 7),
    ('rotated_sprite_asm_590ba', 0x590ba, 2),
    ('rotated_sprite_asm_590c8', 0x590c8, 2),
    ('rotated_sprite_asm_590e7', 0x590e7, 1),
    ('rotated_sprite_asm_590ec', 0x590ec, 6),
    ('rotated_sprite_asm_590fc', 0x590fc, 2),
    ('rotated_sprite_asm_5910c', 0x5910c, 2),
    ('rotated_sprite_asm_59115', 0x59115, 2),
    ('rotated_sprite_asm_5912a', 0x5912a, 11),
)
ROTATED_SPRITE_POINTERS = {
    38: 0x274020,
    46: 0x272020,
    92: 0x26d3a0,
    99: 0x26d3a0,
    198: 0x2b00a0,
    221: 0x2b00a0,
    304: 0x306b00,
    310: 0x940b5,
    323: 0x307e7c,
    328: 0x307e90,
    338: 0x307e90,
    498: 0x306bac,
    510: 0x306bac,
    581: 0x251160,
    596: 0x251160,
    620: 0x251164,
    625: 0x251160,
    633: 0x251164,
    638: 0x25116c,
    645: 0x251160,
    670: 0x251160,
    676: 0x251168,
    686: 0x251164,
    698: 0x25116c,
    728: 0x251160,
    736: 0x251164,
    744: 0x251168,
    752: 0x25116c,
    800: 0x24d160,
    815: 0x24d164,
    825: 0x24d164,
    830: 0x24d16c,
    860: 0x24d168,
    870: 0x24d164,
    882: 0x24d16c,
    912: 0x24d160,
    920: 0x24d164,
    928: 0x24d168,
    936: 0x24d16c,
    961: 0x24d160,
    982: 0x251160,
    1023: 0x24d160,
    1046: 0x24d160,
    1061: 0x24d160,
    1130: 0x251160,
    1137: 0x251160,
    1208: 0x223e60,
    1253: 0x21f360,
    1352: 0x27fca0,
    1378: 0x278ca0,
    1387: 0x278ca0,
    1400: 0x26cda0,
    1406: 0x94029,
    1414: 0x26cda0,
    1429: 0x27fca0,
    1443: 0x309156,
    1469: 0x309156,
    1522: 0x283ca0,
    1626: 0x307e7c,
    1640: 0x307e7c,
    1869: 0x3091db,
    1896: 0x306b54,
    1905: 0x306b84,
    1914: 0x306b50,
    1920: 0x306b84,
    1931: 0x94003,
    2062: 0x21901c,
    2067: 0x219018,
    2072: 0x219014,
    2077: 0x219010,
    2094: 0x21902c,
    2100: 0x219028,
    2106: 0x219024,
    2112: 0x219020,
    2180: 0x223e60,
    2191: 0x21f360,
    2227: 0x2713a0,
    2253: 0x278020,
    2368: 0x219040,
    2378: 0x94029,
    2385: 0x219030,
    2429: 0x306b74,
    2687: 0x219040,
    2693: 0x219010,
    2700: 0x306bb0,
    2707: 0x219020,
    2715: 0x219030,
    2753: 0x219044,
    2759: 0x219034,
    2766: 0x306bb0,
    2772: 0x219014,
    2786: 0x219024,
    2828: 0x219048,
    2834: 0x219018,
    2841: 0x306bb0,
    2848: 0x219028,
    2856: 0x219038,
    2901: 0x21904c,
    2907: 0x21903c,
    2914: 0x306bb0,
    2920: 0x21901c,
    2936: 0x21902c,
    2963: 0x219030,
    2969: 0x219020,
    2975: 0x306bb0,
    2980: 0x219010,
    2992: 0x219040,
    3010: 0x219030,
    3049: 0x219044,
    3056: 0x306bb0,
    3062: 0x219034,
    3072: 0x219014,
    3077: 0x219024,
    3089: 0x219034,
    3117: 0x219038,
    3123: 0x219018,
    3132: 0x306bb0,
    3147: 0x219048,
    3157: 0x219028,
    3168: 0x219038,
    3203: 0x21904c,
    3212: 0x306bb0,
    3218: 0x21903c,
    3228: 0x21901c,
    3233: 0x21902c,
    3247: 0x21903c,
    3281: 0x306bb0,
    3312: 0x306bb4,
    3345: 0x219040,
    3351: 0x219030,
    3358: 0x219020,
    3366: 0x219010,
    3395: 0x219044,
    3401: 0x219034,
    3407: 0x219014,
    3424: 0x219024,
    3460: 0x219048,
    3466: 0x219038,
    3473: 0x219028,
    3484: 0x219018,
    3517: 0x21904c,
    3523: 0x21903c,
    3529: 0x21901c,
    3548: 0x21902c,
    3620: 0x219040,
    3626: 0x219010,
    3633: 0x306bb0,
    3640: 0x219020,
    3648: 0x219030,
    3686: 0x219044,
    3692: 0x219034,
    3699: 0x306bb0,
    3705: 0x219014,
    3719: 0x219024,
    3761: 0x219048,
    3767: 0x219018,
    3774: 0x306bb0,
    3781: 0x219028,
    3789: 0x219038,
    3834: 0x21904c,
    3840: 0x21903c,
    3847: 0x306bb0,
    3853: 0x21901c,
    3869: 0x21902c,
    3896: 0x219030,
    3902: 0x219020,
    3908: 0x306bb0,
    3913: 0x219010,
    3925: 0x219040,
    3943: 0x219030,
    3982: 0x219044,
    3989: 0x306bb0,
    3995: 0x219034,
    4005: 0x219014,
    4010: 0x219024,
    4022: 0x219034,
    4050: 0x219038,
    4056: 0x219018,
    4065: 0x306bb0,
    4080: 0x219048,
    4090: 0x219028,
    4101: 0x219038,
    4136: 0x21904c,
    4145: 0x306bb0,
    4151: 0x21903c,
    4161: 0x21901c,
    4166: 0x21902c,
    4180: 0x21903c,
    4214: 0x306bb0,
    4245: 0x306bb4,
    4278: 0x219040,
    4284: 0x219030,
    4291: 0x219020,
    4299: 0x219010,
    4328: 0x219044,
    4334: 0x219034,
    4340: 0x219014,
    4357: 0x219024,
    4393: 0x219048,
    4399: 0x219038,
    4406: 0x219028,
    4417: 0x219018,
    4446: 0x21904c,
    4452: 0x21903c,
    4458: 0x21901c,
    4477: 0x21902c,
    4652: 0x223e60,
    4679: 0x2713a0,
    4720: 0x223e60,
    4735: 0x21f360,
    4767: 0x2713a0,
    4801: 0x278020,
    5053: 0x306b74,
    5059: 0x306bb0,
    5065: 0x217d50,
    5095: 0x306bb0,
    5101: 0x306b74,
    5113: 0x217d50,
    5133: 0x306bb0,
    5139: 0x306b74,
    5151: 0x217d50,
    5399: 0x306b74,
    5405: 0x306bb0,
    5411: 0x217d50,
    5441: 0x306bb0,
    5447: 0x306b74,
    5459: 0x217d50,
    5476: 0x306bb0,
    5482: 0x306b74,
    5494: 0x217d50,
    5713: 0x306b74,
    5719: 0x306bb0,
    5725: 0x217d50,
    5778: 0x217d50,
    5790: 0x306bb0,
    5796: 0x306b74,
    5808: 0x217d50,
    5828: 0x306bb0,
    5834: 0x306b74,
    5846: 0x217d50,
    5892: 0x217d50,
    5907: 0x306bb0,
    5913: 0x306b74,
    5925: 0x217d50,
    5942: 0x306bb0,
    5948: 0x306b74,
    5960: 0x217d50,
    6161: 0x306b74,
    6167: 0x306bb0,
    6173: 0x217d50,
    6251: 0x223e62,
    6284: 0x2713a2,
    6541: 0x306b74,
    6547: 0x306bb0,
    6553: 0x217d50,
    6585: 0x306bb0,
    6591: 0x306b74,
    6603: 0x217d50,
    6629: 0x306bb0,
    6635: 0x306b74,
    6647: 0x217d50,
    6867: 0x223e60,
    6878: 0x21f360,
    6925: 0x2713a0,
    6948: 0x278020,
    7181: 0x94003,
    7255: 0x306bb0,
    7260: 0x306b4c,
    7284: 0x306bb0,
    7290: 0x306b74,
    7474: 0x94008,
    7497: 0x3091db,
    7524: 0x306b54,
    7536: 0x306b84,
    7541: 0x306b50,
}
HITSCAN_PARTS = (
    ('hitscan_asm_50f15', 0x50f15, 9),
    ('hitscan_asm_50f2d', 0x50f2d, 2),
    ('hitscan_asm_50f34', 0x50f34, 5),
    ('hitscan_asm_50f9e', 0x50f9e, 5),
    ('hitscan_asm_50faa', 0x50faa, 6),
    ('hitscan_asm_50fe3', 0x50fe3, 4),
    ('hitscan_asm_50ffb', 0x50ffb, 2),
    ('hitscan_asm_50fff', 0x50fff, 38),
    ('hitscan_asm_5102a', 0x5102a, 6),
    ('hitscan_asm_51045', 0x51045, 2),
    ('hitscan_asm_5104b', 0x5104b, 3),
    ('hitscan_asm_5106e', 0x5106e, 2),
    ('hitscan_asm_51083', 0x51083, 15),
    ('hitscan_asm_5109c', 0x5109c, 6),
    ('hitscan_asm_510d4', 0x510d4, 25),
    ('hitscan_asm_510ef', 0x510ef, 10),
    ('hitscan_asm_510fb', 0x510fb, 12),
    ('hitscan_asm_51109', 0x51109, 2),
    ('hitscan_asm_51111', 0x51111, 2),
    ('hitscan_asm_5111c', 0x5111c, 6),
    ('hitscan_asm_51126', 0x51126, 4),
    ('hitscan_asm_51137', 0x51137, 21),
    ('hitscan_asm_51155', 0x51155, 2),
    ('hitscan_asm_51160', 0x51160, 2),
    ('hitscan_asm_5116e', 0x5116e, 2),
    ('hitscan_asm_51180', 0x51180, 2),
    ('hitscan_asm_51184', 0x51184, 4),
    ('hitscan_asm_5118a', 0x5118a, 2),
    ('hitscan_asm_51192', 0x51192, 2),
    ('hitscan_asm_5119d', 0x5119d, 6),
    ('hitscan_asm_511a7', 0x511a7, 4),
    ('hitscan_asm_511b8', 0x511b8, 8),
    ('hitscan_asm_511d0', 0x511d0, 2),
    ('hitscan_asm_511dc', 0x511dc, 2),
    ('hitscan_asm_511e0', 0x511e0, 3),
    ('hitscan_asm_511f0', 0x511f0, 2),
    ('hitscan_asm_51207', 0x51207, 2),
    ('hitscan_asm_5120f', 0x5120f, 2),
    ('hitscan_asm_51223', 0x51223, 2),
    ('hitscan_asm_5127a', 0x5127a, 5),
    ('hitscan_asm_51286', 0x51286, 6),
    ('hitscan_asm_512d1', 0x512d1, 2),
    ('hitscan_asm_512d5', 0x512d5, 38),
    ('hitscan_asm_51300', 0x51300, 6),
    ('hitscan_asm_5131b', 0x5131b, 2),
    ('hitscan_asm_51321', 0x51321, 3),
    ('hitscan_asm_51344', 0x51344, 2),
    ('hitscan_asm_51359', 0x51359, 15),
    ('hitscan_asm_51372', 0x51372, 6),
    ('hitscan_asm_51393', 0x51393, 9),
    ('hitscan_asm_513a0', 0x513a0, 2),
    ('hitscan_asm_513aa', 0x513aa, 25),
    ('hitscan_asm_513c5', 0x513c5, 10),
    ('hitscan_asm_513d1', 0x513d1, 12),
    ('hitscan_asm_513df', 0x513df, 2),
    ('hitscan_asm_513e7', 0x513e7, 2),
    ('hitscan_asm_513f2', 0x513f2, 6),
    ('hitscan_asm_513fc', 0x513fc, 4),
    ('hitscan_asm_5140d', 0x5140d, 21),
    ('hitscan_asm_5142b', 0x5142b, 12),
    ('hitscan_asm_51443', 0x51443, 2),
    ('hitscan_asm_5145a', 0x5145a, 2),
    ('hitscan_asm_5145e', 0x5145e, 6),
    ('hitscan_asm_51466', 0x51466, 2),
    ('hitscan_asm_5146e', 0x5146e, 2),
    ('hitscan_asm_51479', 0x51479, 6),
    ('hitscan_asm_51483', 0x51483, 4),
    ('hitscan_asm_51494', 0x51494, 8),
    ('hitscan_asm_514ac', 0x514ac, 2),
    ('hitscan_asm_514b8', 0x514b8, 2),
    ('hitscan_asm_514bc', 0x514bc, 3),
    ('hitscan_asm_514cc', 0x514cc, 2),
    ('hitscan_asm_514e3', 0x514e3, 2),
    ('hitscan_asm_514eb', 0x514eb, 2),
    ('hitscan_asm_514ff', 0x514ff, 2),
    ('hitscan_asm_51572', 0x51572, 5),
    ('hitscan_asm_515a8', 0x515a8, 2),
    ('hitscan_asm_515ac', 0x515ac, 4),
    ('hitscan_asm_515b3', 0x515b3, 15),
    ('hitscan_asm_515d1', 0x515d1, 6),
    ('hitscan_asm_515fc', 0x515fc, 7),
    ('hitscan_asm_51604', 0x51604, 11),
    ('hitscan_asm_5161d', 0x5161d, 6),
    ('hitscan_asm_5162f', 0x5162f, 2),
    ('hitscan_asm_5163d', 0x5163d, 2),
    ('hitscan_asm_51641', 0x51641, 3),
    ('hitscan_asm_51651', 0x51651, 2),
    ('hitscan_asm_51660', 0x51660, 6),
    ('hitscan_asm_5166c', 0x5166c, 6),
    ('hitscan_asm_5167d', 0x5167d, 2),
    ('hitscan_asm_5168e', 0x5168e, 2),
    ('hitscan_asm_516df', 0x516df, 10),
    ('hitscan_asm_51702', 0x51702, 2),
    ('hitscan_asm_51708', 0x51708, 2),
    ('hitscan_asm_5170f', 0x5170f, 2),
    ('hitscan_asm_51719', 0x51719, 2),
    ('hitscan_asm_5171e', 0x5171e, 2),
    ('hitscan_asm_51722', 0x51722, 2),
    ('hitscan_asm_51757', 0x51757, 6),
    ('hitscan_asm_5176a', 0x5176a, 5),
    ('hitscan_asm_51780', 0x51780, 11),
    ('hitscan_asm_5179f', 0x5179f, 36),
    ('hitscan_asm_517f1', 0x517f1, 6),
    ('hitscan_asm_51806', 0x51806, 6),
    ('hitscan_asm_51817', 0x51817, 4),
    ('hitscan_asm_51841', 0x51841, 5),
    ('hitscan_asm_5185b', 0x5185b, 9),
    ('hitscan_asm_51894', 0x51894, 6),
    ('hitscan_asm_518a4', 0x518a4, 6),
    ('hitscan_asm_518dd', 0x518dd, 4),
    ('hitscan_asm_518ec', 0x518ec, 4),
    ('hitscan_asm_51918', 0x51918, 6),
    ('hitscan_asm_5192b', 0x5192b, 4),
    ('hitscan_asm_51940', 0x51940, 4),
    ('hitscan_asm_5195e', 0x5195e, 2),
    ('hitscan_asm_5196c', 0x5196c, 2),
    ('hitscan_asm_51970', 0x51970, 3),
    ('hitscan_asm_51980', 0x51980, 2),
    ('hitscan_asm_5198f', 0x5198f, 6),
    ('hitscan_asm_5199b', 0x5199b, 11),
    ('hitscan_asm_519cf', 0x519cf, 2),
    ('hitscan_asm_51a25', 0x51a25, 6),
    ('hitscan_asm_51a3b', 0x51a3b, 6),
    ('hitscan_asm_51a51', 0x51a51, 20),
    ('hitscan_asm_51a6f', 0x51a6f, 2),
    ('hitscan_asm_51a99', 0x51a99, 6),
    ('hitscan_asm_51ac4', 0x51ac4, 7),
    ('hitscan_asm_51acc', 0x51acc, 11),
    ('hitscan_asm_51ae7', 0x51ae7, 6),
    ('hitscan_asm_51afb', 0x51afb, 2),
    ('hitscan_asm_51b09', 0x51b09, 2),
    ('hitscan_asm_51b0d', 0x51b0d, 3),
    ('hitscan_asm_51b1f', 0x51b1f, 4),
    ('hitscan_asm_51b30', 0x51b30, 6),
    ('hitscan_asm_51b3c', 0x51b3c, 6),
    ('hitscan_asm_51b5f', 0x51b5f, 4),
    ('hitscan_asm_51b70', 0x51b70, 2),
    ('hitscan_asm_51b79', 0x51b79, 16),
    ('hitscan_asm_51bb9', 0x51bb9, 6),
    ('hitscan_asm_51bc9', 0x51bc9, 11),
    ('hitscan_asm_51bdd', 0x51bdd, 6),
    ('hitscan_asm_51bf4', 0x51bf4, 13),
    ('hitscan_asm_51c22', 0x51c22, 8),
    ('hitscan_asm_51c41', 0x51c41, 4),
    ('hitscan_asm_51c5c', 0x51c5c, 4),
    ('hitscan_asm_51c7a', 0x51c7a, 2),
    ('hitscan_asm_51c86', 0x51c86, 4),
    ('hitscan_asm_51c8c', 0x51c8c, 3),
    ('hitscan_asm_51c9c', 0x51c9c, 2),
    ('hitscan_asm_51cb3', 0x51cb3, 2),
    ('hitscan_asm_51cbb', 0x51cbb, 6),
    ('hitscan_asm_51d05', 0x51d05, 2),
    ('hitscan_asm_51d10', 0x51d10, 4),
    ('hitscan_asm_51d97', 0x51d97, 15),
    ('hitscan_asm_51dc6', 0x51dc6, 15),
    ('hitscan_asm_51de4', 0x51de4, 12),
    ('hitscan_asm_51dfc', 0x51dfc, 26),
    ('hitscan_asm_51e32', 0x51e32, 6),
    ('hitscan_asm_51e3c', 0x51e3c, 2),
    ('hitscan_asm_51e49', 0x51e49, 2),
    ('hitscan_asm_51e55', 0x51e55, 2),
    ('hitscan_asm_51e5b', 0x51e5b, 3),
    ('hitscan_asm_51e6f', 0x51e6f, 13),
    ('hitscan_asm_51e82', 0x51e82, 2),
    ('hitscan_asm_51e90', 0x51e90, 2),
    ('hitscan_asm_51eac', 0x51eac, 9),
    ('hitscan_asm_51ebb', 0x51ebb, 4),
    ('hitscan_asm_51ecb', 0x51ecb, 2),
    ('hitscan_asm_51ee2', 0x51ee2, 16),
    ('hitscan_asm_51ef8', 0x51ef8, 4),
    ('hitscan_asm_51f04', 0x51f04, 6),
    ('hitscan_asm_51f13', 0x51f13, 3),
    ('hitscan_asm_51f26', 0x51f26, 9),
    ('hitscan_asm_51f33', 0x51f33, 2),
    ('hitscan_asm_51f9a', 0x51f9a, 6),
    ('hitscan_asm_51fad', 0x51fad, 6),
    ('hitscan_asm_51fb5', 0x51fb5, 12),
)
HITSCAN_POINTERS = {
    0x050: 0x215f50, 0x05d: 0x215f50, 0x070: 0x2fc3a0, 0x0a3: 0x2b10a0,
    0x0bc: 0x2b10a0, 0x0f6: 0x25fa60, 0x108: 0x25fa60, 0x37f: 0x2b10a0,
    0x398: 0x2b10a0, 0x3cc: 0x25fa60, 0x3de: 0x25fa60, 0x64c: 0x2b10a0,
    0x66b: 0x2b10a0, 0x800: 0x215f50, 0x81d: 0x215f50, 0x851: 0x30891e,
    0x85f: 0x2840a0, 0x917: 0x274020, 0x948: 0x26d3a2, 0x951: 0x26d3a0,
    0x9f4: 0x272020, 0xa9c: 0x26d3a0, 0xad2: 0x2b00a0, 0xaed: 0x2b00a0,
    0xafc: 0x272020, 0xc35: 0x274020, 0xc6d: 0x26d3a2, 0xc76: 0x26d3a0,
    0xdb9: 0x26d3a0, 0xdd1: 0x26d3a0, 0xe0f: 0x2b00a0, 0xe1f: 0x272020,
    0xe34: 0x274020, 0xe6e: 0x2b00a0, 0x1077: 0x279ca0,
}
DRAWALLS_PARTS = (
    ('drawalls_asm_45610', 0x45610, 10),
    ('drawalls_asm_4565f', 0x4565f, 2),
    ('drawalls_asm_456b2', 0x456b2, 2),
    ('drawalls_asm_456c2', 0x456c2, 6),
    ('drawalls_asm_456da', 0x456da, 2),
    ('drawalls_asm_45704', 0x45704, 5),
    ('drawalls_asm_45716', 0x45716, 2),
    ('drawalls_asm_4573e', 0x4573e, 5),
    ('drawalls_asm_45758', 0x45758, 2),
    ('drawalls_asm_45769', 0x45769, 6),
    ('drawalls_asm_457cf', 0x457cf, 2),
    ('drawalls_asm_457de', 0x457de, 6),
    ('drawalls_asm_458bc', 0x458bc, 2),
    ('drawalls_asm_45909', 0x45909, 5),
    ('drawalls_asm_4592d', 0x4592d, 2),
    ('drawalls_asm_45945', 0x45945, 2),
    ('drawalls_asm_45955', 0x45955, 6),
    ('drawalls_asm_4595e', 0x4595e, 2),
    ('drawalls_asm_45979', 0x45979, 2),
    ('drawalls_asm_45981', 0x45981, 2),
    ('drawalls_asm_45993', 0x45993, 6),
    ('drawalls_asm_459c1', 0x459c1, 4),
    ('drawalls_asm_459cf', 0x459cf, 2),
    ('drawalls_asm_459fd', 0x459fd, 2),
    ('drawalls_asm_45a10', 0x45a10, 2),
    ('drawalls_asm_45a18', 0x45a18, 2),
    ('drawalls_asm_45a3c', 0x45a3c, 6),
    ('drawalls_asm_45a54', 0x45a54, 7),
    ('drawalls_asm_45a7f', 0x45a7f, 7),
    ('drawalls_asm_45a88', 0x45a88, 6),
    ('drawalls_asm_45ae9', 0x45ae9, 2),
    ('drawalls_asm_45b04', 0x45b04, 5),
    ('drawalls_asm_45b19', 0x45b19, 2),
    ('drawalls_asm_45b43', 0x45b43, 2),
    ('drawalls_asm_45b6d', 0x45b6d, 2),
    ('drawalls_asm_45b71', 0x45b71, 2),
    ('drawalls_asm_45bb8', 0x45bb8, 6),
    ('drawalls_asm_45bc0', 0x45bc0, 6),
    ('drawalls_asm_45c2c', 0x45c2c, 2),
    ('drawalls_asm_45c46', 0x45c46, 5),
    ('drawalls_asm_45c5f', 0x45c5f, 2),
    ('drawalls_asm_45c89', 0x45c89, 2),
    ('drawalls_asm_45cb6', 0x45cb6, 2),
    ('drawalls_asm_45cba', 0x45cba, 2),
    ('drawalls_asm_45ce3', 0x45ce3, 9),
    ('drawalls_asm_45cfa', 0x45cfa, 6),
    ('drawalls_asm_45d12', 0x45d12, 2),
    ('drawalls_asm_45d3f', 0x45d3f, 5),
    ('drawalls_asm_45d51', 0x45d51, 2),
    ('drawalls_asm_45d79', 0x45d79, 5),
    ('drawalls_asm_45d93', 0x45d93, 2),
    ('drawalls_asm_45da4', 0x45da4, 6),
    ('drawalls_asm_45e0a', 0x45e0a, 2),
    ('drawalls_asm_45e19', 0x45e19, 6),
    ('drawalls_asm_45ef7', 0x45ef7, 2),
    ('drawalls_asm_45f44', 0x45f44, 5),
    ('drawalls_asm_45f68', 0x45f68, 2),
    ('drawalls_asm_45f80', 0x45f80, 2),
    ('drawalls_asm_45f90', 0x45f90, 6),
    ('drawalls_asm_45f99', 0x45f99, 2),
    ('drawalls_asm_45fb5', 0x45fb5, 2),
    ('drawalls_asm_45fbd', 0x45fbd, 2),
    ('drawalls_asm_45fcf', 0x45fcf, 6),
    ('drawalls_asm_45ffd', 0x45ffd, 4),
    ('drawalls_asm_4600b', 0x4600b, 2),
    ('drawalls_asm_46039', 0x46039, 2),
    ('drawalls_asm_4604c', 0x4604c, 2),
    ('drawalls_asm_46054', 0x46054, 2),
    ('drawalls_asm_46078', 0x46078, 6),
    ('drawalls_asm_46090', 0x46090, 7),
    ('drawalls_asm_460bb', 0x460bb, 7),
    ('drawalls_asm_460c4', 0x460c4, 6),
    ('drawalls_asm_46123', 0x46123, 2),
    ('drawalls_asm_4613e', 0x4613e, 5),
    ('drawalls_asm_46153', 0x46153, 2),
    ('drawalls_asm_4617d', 0x4617d, 2),
    ('drawalls_asm_461a7', 0x461a7, 2),
    ('drawalls_asm_461ab', 0x461ab, 2),
    ('drawalls_asm_461f2', 0x461f2, 6),
    ('drawalls_asm_461fa', 0x461fa, 6),
    ('drawalls_asm_46266', 0x46266, 2),
    ('drawalls_asm_46280', 0x46280, 5),
    ('drawalls_asm_46299', 0x46299, 2),
    ('drawalls_asm_462c3', 0x462c3, 2),
    ('drawalls_asm_462f0', 0x462f0, 2),
    ('drawalls_asm_462f4', 0x462f4, 2),
    ('drawalls_asm_4631d', 0x4631d, 9),
    ('drawalls_asm_46331', 0x46331, 5),
    ('drawalls_asm_4635b', 0x4635b, 2),
    ('drawalls_asm_4635f', 0x4635f, 2),
    ('drawalls_asm_46371', 0x46371, 2),
    ('drawalls_asm_46376', 0x46376, 2),
    ('drawalls_asm_4637a', 0x4637a, 6),
    ('drawalls_asm_463df', 0x463df, 6),
    ('drawalls_asm_463f0', 0x463f0, 6),
    ('drawalls_asm_463f8', 0x463f8, 6),
    ('drawalls_asm_4640f', 0x4640f, 2),
    ('drawalls_asm_46436', 0x46436, 2),
    ('drawalls_asm_46441', 0x46441, 2),
    ('drawalls_asm_46469', 0x46469, 2),
    ('drawalls_asm_46470', 0x46470, 2),
    ('drawalls_asm_464a0', 0x464a0, 6),
    ('drawalls_asm_46532', 0x46532, 2),
    ('drawalls_asm_46541', 0x46541, 6),
    ('drawalls_asm_465c9', 0x465c9, 2),
    ('drawalls_asm_465e2', 0x465e2, 2),
    ('drawalls_asm_46622', 0x46622, 2),
    ('drawalls_asm_46640', 0x46640, 2),
    ('drawalls_asm_46677', 0x46677, 2),
    ('drawalls_asm_4668a', 0x4668a, 2),
    ('drawalls_asm_466a6', 0x466a6, 2),
    ('drawalls_asm_466c6', 0x466c6, 5),
    ('drawalls_asm_466d9', 0x466d9, 2),
    ('drawalls_asm_466eb', 0x466eb, 2),
    ('drawalls_asm_46707', 0x46707, 7),
    ('drawalls_asm_46713', 0x46713, 2),
    ('drawalls_asm_46733', 0x46733, 2),
    ('drawalls_asm_4674a', 0x4674a, 2),
    ('drawalls_asm_46775', 0x46775, 2),
    ('drawalls_asm_46786', 0x46786, 6),
    ('drawalls_asm_4679a', 0x4679a, 6),
    ('drawalls_asm_467b2', 0x467b2, 6),
    ('drawalls_asm_467bc', 0x467bc, 2),
    ('drawalls_asm_467d2', 0x467d2, 2),
    ('drawalls_asm_467e2', 0x467e2, 2),
    ('drawalls_asm_467ee', 0x467ee, 2),
    ('drawalls_asm_467fa', 0x467fa, 2),
    ('drawalls_asm_4680a', 0x4680a, 6),
    ('drawalls_asm_46815', 0x46815, 6),
    ('drawalls_asm_46836', 0x46836, 6),
    ('drawalls_asm_46884', 0x46884, 5),
    ('drawalls_asm_468a5', 0x468a5, 2),
    ('drawalls_asm_468bb', 0x468bb, 2),
    ('drawalls_asm_468ce', 0x468ce, 2),
    ('drawalls_asm_468da', 0x468da, 2),
    ('drawalls_asm_468e7', 0x468e7, 2),
    ('drawalls_asm_468eb', 0x468eb, 2),
    ('drawalls_asm_468fd', 0x468fd, 2),
    ('drawalls_asm_46a00', 0x46a00, 2),
    ('drawalls_asm_46a0f', 0x46a0f, 6),
    ('drawalls_asm_46a47', 0x46a47, 2),
    ('drawalls_asm_46a60', 0x46a60, 2),
    ('drawalls_asm_46aa0', 0x46aa0, 2),
    ('drawalls_asm_46abf', 0x46abf, 2),
    ('drawalls_asm_46afa', 0x46afa, 2),
    ('drawalls_asm_46b0d', 0x46b0d, 2),
    ('drawalls_asm_46b39', 0x46b39, 2),
    ('drawalls_asm_46b50', 0x46b50, 2),
    ('drawalls_asm_46b5c', 0x46b5c, 2),
    ('drawalls_asm_46b6a', 0x46b6a, 2),
    ('drawalls_asm_46b71', 0x46b71, 2),
    ('drawalls_asm_46b85', 0x46b85, 6),
    ('drawalls_asm_46ba6', 0x46ba6, 2),
    ('drawalls_asm_46bf0', 0x46bf0, 15),
    ('drawalls_asm_46c15', 0x46c15, 2),
    ('drawalls_asm_46c26', 0x46c26, 6),
    ('drawalls_asm_46c3a', 0x46c3a, 6),
    ('drawalls_asm_46c52', 0x46c52, 6),
    ('drawalls_asm_46c5c', 0x46c5c, 2),
    ('drawalls_asm_46c72', 0x46c72, 2),
    ('drawalls_asm_46c7e', 0x46c7e, 2),
    ('drawalls_asm_46c95', 0x46c95, 2),
    ('drawalls_asm_46ca1', 0x46ca1, 2),
    ('drawalls_asm_46cb1', 0x46cb1, 6),
    ('drawalls_asm_46cbc', 0x46cbc, 6),
    ('drawalls_asm_46cdd', 0x46cdd, 6),
    ('drawalls_asm_46d2b', 0x46d2b, 5),
    ('drawalls_asm_46d4f', 0x46d4f, 2),
    ('drawalls_asm_46d65', 0x46d65, 2),
    ('drawalls_asm_46d78', 0x46d78, 2),
    ('drawalls_asm_46d84', 0x46d84, 2),
    ('drawalls_asm_46d91', 0x46d91, 2),
    ('drawalls_asm_46d95', 0x46d95, 2),
    ('drawalls_asm_46da7', 0x46da7, 2),
    ('drawalls_asm_46dcc', 0x46dcc, 2),
    ('drawalls_asm_46e00', 0x46e00, 6),
    ('drawalls_asm_46ebd', 0x46ebd, 5),
    ('drawalls_asm_46f5c', 0x46f5c, 2),
    ('drawalls_asm_46f6b', 0x46f6b, 6),
    ('drawalls_asm_46fe5', 0x46fe5, 2),
    ('drawalls_asm_46ffe', 0x46ffe, 2),
    ('drawalls_asm_4703e', 0x4703e, 2),
    ('drawalls_asm_4705c', 0x4705c, 2),
    ('drawalls_asm_47097', 0x47097, 2),
    ('drawalls_asm_470aa', 0x470aa, 2),
    ('drawalls_asm_470d6', 0x470d6, 2),
    ('drawalls_asm_470f1', 0x470f1, 2),
    ('drawalls_asm_470fd', 0x470fd, 2),
    ('drawalls_asm_4710b', 0x4710b, 2),
    ('drawalls_asm_47112', 0x47112, 2),
    ('drawalls_asm_47126', 0x47126, 6),
    ('drawalls_asm_47147', 0x47147, 2),
    ('drawalls_asm_47191', 0x47191, 15),
    ('drawalls_asm_471ba', 0x471ba, 6),
    ('drawalls_asm_4724b', 0x4724b, 2),
    ('drawalls_asm_4725a', 0x4725a, 6),
    ('drawalls_asm_472e2', 0x472e2, 2),
    ('drawalls_asm_472fb', 0x472fb, 2),
    ('drawalls_asm_4733b', 0x4733b, 2),
    ('drawalls_asm_47359', 0x47359, 2),
    ('drawalls_asm_47390', 0x47390, 2),
    ('drawalls_asm_473a3', 0x473a3, 2),
    ('drawalls_asm_473bf', 0x473bf, 2),
    ('drawalls_asm_473e9', 0x473e9, 2),
    ('drawalls_asm_473f6', 0x473f6, 2),
    ('drawalls_asm_473fa', 0x473fa, 2),
    ('drawalls_asm_47430', 0x47430, 6),
    ('drawalls_asm_47459', 0x47459, 6),
    ('drawalls_asm_47464', 0x47464, 6),
    ('drawalls_asm_47479', 0x47479, 6),
    ('drawalls_asm_4748f', 0x4748f, 2),
    ('drawalls_asm_4749b', 0x4749b, 2),
    ('drawalls_asm_474a1', 0x474a1, 2),
    ('drawalls_asm_474b3', 0x474b3, 2),
    ('drawalls_asm_474bf', 0x474bf, 2),
    ('drawalls_asm_474c4', 0x474c4, 2),
    ('drawalls_asm_474c8', 0x474c8, 2),
    ('drawalls_asm_47510', 0x47510, 14),
)
DRAWALLS_POINTERS = {
    0x00e: 0x257560, 0x01a: 0x25bde0, 0x02a: 0x2fc3a0, 0x056: 0x223e60,
    0x070: 0x21f360, 0x090: 0x258560, 0x0d4: 0x259560, 0x0dd: 0x257560,
    0x0e4: 0x243160, 0x0eb: 0x245160, 0x110: 0x259560, 0x117: 0x257560,
    0x11e: 0x243160, 0x125: 0x245160, 0x134: 0x306ae4, 0x13a: 0x306b8c,
    0x14b: 0x306af4, 0x161: 0x306af4, 0x16a: 0x306ae4, 0x17a: 0x306adc,
    0x180: 0x306a84, 0x18a: 0x309144, 0x19b: 0x309144, 0x1a8: 0x306a88,
    0x1ad: 0x306aa0, 0x1b2: 0x306ab8, 0x1ca: 0x306ab8, 0x1d5: 0x306ab8,
    0x1e3: 0x306abc, 0x1ed: 0x306ac0, 0x1f4: 0x309144, 0x1fb: 0x26d3a0,
    0x20f: 0x309144, 0x216: 0x309144, 0x21e: 0x265fe0, 0x228: 0x309146,
    0x230: 0x274020, 0x237: 0x309146, 0x23e: 0x94031, 0x247: 0x309146,
    0x253: 0x309146, 0x25a: 0x309144, 0x260: 0x306b88, 0x26a: 0x274020,
    0x270: 0x309146, 0x27a: 0x306ac0, 0x288: 0x309146, 0x298: 0x306a85,
    0x2a0: 0x306a8c, 0x2a5: 0x306ab4, 0x2b8: 0x306ab4, 0x2bd: 0x306a8c,
    0x2c4: 0x309144, 0x2ca: 0x265fe0, 0x2df: 0x309150, 0x2f1: 0x257560,
    0x302: 0x242160, 0x312: 0x2b10ac, 0x32a: 0x2fc3ac, 0x33a: 0x2b10ae,
    0x357: 0x245160, 0x360: 0x3091da, 0x36d: 0x245160, 0x375: 0x306b08,
    0x37d: 0x306b04, 0x38c: 0x309148, 0x3a2: 0x21ffdc, 0x3ad: 0x243160,
    0x3bb: 0x245160, 0x3c4: 0x309148, 0x3cc: 0x25cde0, 0x3de: 0x21ffdc,
    0x3e9: 0x243160, 0x3f6: 0x3091da, 0x404: 0x245160, 0x40e: 0x25cde0,
    0x420: 0x2b00a0, 0x426: 0x306b14, 0x435: 0x224adc, 0x440: 0x243160,
    0x44d: 0x306b14, 0x453: 0x245160, 0x459: 0x243160, 0x469: 0x224ae0,
    0x481: 0x309144, 0x48b: 0x265fe0, 0x4a4: 0x21ffe0, 0x4ab: 0x245160,
    0x4b9: 0x26d1a0, 0x4c0: 0x21ffdc, 0x4c8: 0x21ffe0, 0x4d3: 0x309144,
    0x4dc: 0x21ffe0, 0x4e1: 0x223e60, 0x4e6: 0x21e6e0, 0x4eb: 0x224ae0,
    0x505: 0x245160, 0x512: 0x21ffe0, 0x520: 0x26d1a0, 0x529: 0x309144,
    0x536: 0x21ffe0, 0x53b: 0x223e60, 0x540: 0x224ae0, 0x545: 0x21e6e0,
    0x558: 0x309144, 0x564: 0x21ffe0, 0x569: 0x223e60, 0x56e: 0x224ae0,
    0x573: 0x21e6e0, 0x589: 0x309144, 0x595: 0x258560, 0x5b9: 0x309144,
    0x5c3: 0x265fe0, 0x5d8: 0x21ffe0, 0x5e6: 0x26d1a0, 0x5f3: 0x259560,
    0x5fd: 0x309144, 0x603: 0x243160, 0x609: 0x21ffe0, 0x610: 0x21ffe0,
    0x61f: 0x21ffe0, 0x624: 0x223e60, 0x62b: 0x224ae0, 0x632: 0x21e6e0,
    0x644: 0x259560, 0x64b: 0x243160, 0x658: 0x21ffe0, 0x666: 0x26d1a0,
    0x66f: 0x309144, 0x67c: 0x21ffe0, 0x681: 0x223e60, 0x686: 0x21e6e0,
    0x68b: 0x224ae0, 0x6a1: 0x309144, 0x6ad: 0x21ffe0, 0x6b2: 0x223e60,
    0x6b7: 0x21e6e0, 0x6bc: 0x224ae0, 0x6cf: 0x309144, 0x6d8: 0x306ae4,
    0x711: 0x259560, 0x718: 0x257560, 0x71f: 0x243160, 0x726: 0x245160,
    0x74b: 0x259560, 0x752: 0x257560, 0x759: 0x243160, 0x760: 0x245160,
    0x76f: 0x306ae4, 0x775: 0x306b8c, 0x786: 0x306af4, 0x79c: 0x306af4,
    0x7a5: 0x306ae4, 0x7b5: 0x306adc, 0x7bb: 0x306a84, 0x7c5: 0x309144,
    0x7d6: 0x309144, 0x7e3: 0x306a88, 0x7e8: 0x306aa0, 0x7ed: 0x306ab8,
    0x805: 0x306ab8, 0x810: 0x306ab8, 0x81e: 0x306abc, 0x828: 0x306ac0,
    0x82f: 0x309144, 0x836: 0x26d3a0, 0x84a: 0x309144, 0x851: 0x309144,
    0x859: 0x265fe0, 0x863: 0x309146, 0x86b: 0x274020, 0x872: 0x309146,
    0x879: 0x94031, 0x882: 0x309146, 0x88e: 0x309146, 0x895: 0x309144,
    0x89b: 0x306b88, 0x8a5: 0x274020, 0x8ab: 0x309146, 0x8b5: 0x306ac0,
    0x8c3: 0x309146, 0x8d3: 0x306a85, 0x8db: 0x306a8c, 0x8e0: 0x306ab4,
    0x8f3: 0x306ab4, 0x8f8: 0x306a8c, 0x8ff: 0x309144, 0x905: 0x265fe0,
    0x91a: 0x309150, 0x92c: 0x257560, 0x93d: 0x242160, 0x94d: 0x2b10ac,
    0x965: 0x2fc3ae, 0x975: 0x2b10ae, 0x992: 0x245160, 0x99c: 0x3091da,
    0x9a9: 0x245160, 0x9b1: 0x306b08, 0x9b9: 0x306b04, 0x9c8: 0x309148,
    0x9de: 0x21ffdc, 0x9e9: 0x243160, 0x9f7: 0x245160, 0xa00: 0x309148,
    0xa08: 0x25cde0, 0xa1a: 0x21ffdc, 0xa25: 0x243160, 0xa32: 0x3091da,
    0xa40: 0x245160, 0xa4a: 0x25cde0, 0xa5c: 0x2b00a0, 0xa62: 0x306b14,
    0xa71: 0x224adc, 0xa7c: 0x243160, 0xa89: 0x306b14, 0xa8f: 0x245160,
    0xa95: 0x243160, 0xaa5: 0x224ae0, 0xabd: 0x309144, 0xac7: 0x265fe0,
    0xadc: 0x21ffe0, 0xaea: 0x26d1a0, 0xaf7: 0x245160, 0xafd: 0x21ffe0,
    0xb04: 0x21ffdc, 0xb0d: 0x309144, 0xb16: 0x21ffe0, 0xb1b: 0x227ce0,
    0xb20: 0x21f360, 0xb25: 0x224ae0, 0xb3f: 0x245160, 0xb4c: 0x21ffe0,
    0xb5a: 0x26d1a0, 0xb63: 0x309144, 0xb70: 0x21ffe0, 0xb75: 0x227ce0,
    0xb7a: 0x224ae0, 0xb7f: 0x21f360, 0xb92: 0x309144, 0xb9e: 0x21ffe0,
    0xba3: 0x227ce0, 0xba8: 0x224ae0, 0xbad: 0x21f360, 0xbc3: 0x309144,
    0xbcf: 0x258560, 0xbf3: 0x309144, 0xbfd: 0x265fe0, 0xc12: 0x21ffe0,
    0xc20: 0x26d1a0, 0xc2d: 0x259560, 0xc37: 0x309144, 0xc3d: 0x243160,
    0xc43: 0x21ffe0, 0xc4a: 0x21ffe0, 0xc59: 0x21ffe0, 0xc5e: 0x227ce0,
    0xc65: 0x224ae0, 0xc6c: 0x21f360, 0xc7e: 0x259560, 0xc85: 0x243160,
    0xc92: 0x21ffe0, 0xca0: 0x26d1a0, 0xca9: 0x309144, 0xcb6: 0x21ffe0,
    0xcbb: 0x227ce0, 0xcc0: 0x21f360, 0xcc5: 0x224ae0, 0xcdb: 0x309144,
    0xce7: 0x21ffe0, 0xcec: 0x227ce0, 0xcf1: 0x21f360, 0xcf6: 0x224ae0,
    0xd09: 0x309144, 0xd12: 0x306ae4, 0xd1d: 0x257560, 0xd29: 0x243160,
    0xd30: 0x245160, 0xd38: 0x21e6e0, 0xd40: 0x227ce0, 0xd55: 0x21e6e0,
    0xd5d: 0x227ce0, 0xd78: 0x242160, 0xd7d: 0x2b10a0, 0xd9e: 0x2fc3a0,
    0xda8: 0x940b1, 0xdb5: 0x30914e, 0xdc4: 0x30912a, 0xdda: 0x94187,
    0xdf2: 0x3063cc, 0xdf9: 0x223e60, 0xe07: 0x309124, 0xe11: 0x309128,
    0xe1c: 0x309122, 0xe22: 0x30912a, 0xe2b: 0x21f360, 0xe43: 0x309124,
    0xe4a: 0x309122, 0xe55: 0x30912a, 0xe6f: 0x309124, 0xe76: 0x309122,
    0xe81: 0x30912a, 0xe87: 0x309128, 0xe9f: 0x306a84, 0xead: 0x309144,
    0xebe: 0x309144, 0xecc: 0x306abc, 0xed6: 0x306ac0, 0xedd: 0x309144,
    0xee4: 0x26d3a0, 0xefe: 0x309144, 0xf0b: 0x306a88, 0xf10: 0x306a9c,
    0xf15: 0x306ab8, 0xf2d: 0x306ab8, 0xf38: 0x306ab8, 0xf46: 0x306adc,
    0xf4d: 0x309144, 0xf55: 0x265fe0, 0xf5f: 0x309146, 0xf67: 0x274020,
    0xf6e: 0x309146, 0xf75: 0x94031, 0xf7e: 0x309146, 0xf8a: 0x309146,
    0xf92: 0x309146, 0xf9d: 0x309146, 0xfad: 0x306a84, 0xfb2: 0x306ab4,
    0xfc0: 0x306ad8, 0xfc9: 0x306ab4, 0xfd9: 0x306ad8, 0xfe2: 0x306ab4,
    0xfef: 0x306a8c, 0xff4: 0x306ac0, 0xffa: 0x306a8c, 0x1005: 0x306a85,
    0x100b: 0x306a8c, 0x1016: 0x306ab4, 0x1022: 0x306ab4, 0x1027: 0x306a8c,
    0x1040: 0x219150, 0x1045: 0x21f360, 0x104a: 0x223e60, 0x1053: 0x2218e0,
    0x106f: 0x21e6e0, 0x1076: 0x227ce0, 0x1081: 0x21e6e0, 0x1088: 0x227ce0,
    0x108f: 0x309134, 0x1099: 0x940b1, 0x10a7: 0x25555c, 0x10ad: 0x25b5df,
    0x10b2: 0x940b1, 0x1106: 0x940b1, 0x1111: 0x255560, 0x1119: 0x940b1,
    0x111f: 0x25b5df, 0x113f: 0x30914c, 0x114f: 0x21b6e0, 0x1156: 0x30914c,
    0x11b4: 0x21e6e0, 0x11bb: 0x227ce0, 0x11c7: 0x223e60, 0x11ce: 0x21e6e0,
    0x11d7: 0x21e6e0, 0x11e3: 0x309134, 0x1217: 0x30914e, 0x122f: 0x228960,
    0x1238: 0x940b1, 0x123f: 0x30914e, 0x1249: 0x25a560, 0x124f: 0x25b5e0,
    0x1261: 0x940b1, 0x1267: 0x21e6e0, 0x1270: 0x25555c, 0x1282: 0x2263e0,
    0x129d: 0x2263e0, 0x12a4: 0x21f360, 0x12b0: 0x2263e0, 0x12c3: 0x30912a,
    0x12d1: 0x94187, 0x12df: 0x3063cc, 0x12e7: 0x2263e0, 0x12fc: 0x309124,
    0x1303: 0x309122, 0x130e: 0x30912a, 0x1314: 0x309128, 0x1321: 0x306a84,
    0x132f: 0x309144, 0x1340: 0x309144, 0x134e: 0x306abc, 0x1358: 0x306ac0,
    0x135f: 0x309144, 0x1367: 0x265fe0, 0x1371: 0x309146, 0x1379: 0x274020,
    0x1380: 0x309146, 0x1387: 0x94031, 0x1390: 0x309146, 0x139c: 0x309146,
    0x13a4: 0x309146, 0x13ab: 0x309144, 0x13b2: 0x26d3a0, 0x13cc: 0x309144,
    0x13d9: 0x306a88, 0x13de: 0x306a9c, 0x13e3: 0x306ab8, 0x13fb: 0x306ab8,
    0x1406: 0x306ab8, 0x1416: 0x309146, 0x141b: 0x306adc, 0x142b: 0x306a84,
    0x1430: 0x306ab4, 0x143e: 0x306ad8, 0x1447: 0x306ab4, 0x1457: 0x306ad8,
    0x1460: 0x306ab4, 0x146d: 0x306a8c, 0x1472: 0x306ac0, 0x1478: 0x306a8c,
    0x1483: 0x306a85, 0x1489: 0x306a8c, 0x1494: 0x306ab4, 0x14a0: 0x306ab4,
    0x14a6: 0x306a8c, 0x14c8: 0x219150, 0x14cd: 0x2263e0, 0x14d2: 0x223e60,
    0x14db: 0x2218e0, 0x14f2: 0x21e6e0, 0x14f9: 0x227ce0, 0x1502: 0x223e60,
    0x1509: 0x2263e0, 0x1523: 0x21e6e0, 0x1532: 0x227ce0, 0x1539: 0x21e6e0,
    0x1545: 0x309134, 0x1553: 0x306ad8, 0x1587: 0x30914e, 0x159d: 0x228960,
    0x15a6: 0x940b1, 0x15ad: 0x30914e, 0x15b7: 0x25a560, 0x15c7: 0x940b1,
    0x15ce: 0x25555c, 0x15d6: 0x21e6e0, 0x15dc: 0x25b5df, 0x15f6: 0x30914e,
    0x1654: 0x21e6e0, 0x165b: 0x227ce0, 0x1667: 0x21f360, 0x1673: 0x227ce0,
    0x167a: 0x21e6e0, 0x1681: 0x227ce0, 0x168a: 0x309134, 0x16be: 0x30914e,
    0x16d6: 0x228960, 0x16df: 0x940b1, 0x16e6: 0x30914e, 0x16f0: 0x25a560,
    0x16f6: 0x25b5e0, 0x1708: 0x940b1, 0x170e: 0x227ce0, 0x1717: 0x25555c,
    0x172e: 0x21aa60, 0x1747: 0x21aa60, 0x174e: 0x223e60, 0x175a: 0x21aa60,
    0x176d: 0x30912a, 0x177b: 0x94187, 0x1789: 0x3063cc, 0x1791: 0x21aa60,
    0x179f: 0x309124, 0x17a9: 0x309128, 0x17c8: 0x309128, 0x17d6: 0x309122,
    0x17dd: 0x30912a, 0x17ff: 0x2b10a0, 0x1811: 0x306a84, 0x181b: 0x309144,
    0x1830: 0x309144, 0x183e: 0x306abc, 0x1848: 0x306ac0, 0x184f: 0x309144,
    0x1856: 0x26d3a0, 0x1870: 0x309144, 0x1881: 0x306a88, 0x188b: 0x306adc,
    0x1897: 0x242160, 0x189c: 0x2b10a0, 0x18bb: 0x306a84, 0x18c9: 0x309144,
    0x18da: 0x309144, 0x18e8: 0x306abc, 0x18f2: 0x306ac0, 0x18f9: 0x309144,
    0x1900: 0x26d3a0, 0x191a: 0x309144, 0x192b: 0x306a88, 0x1935: 0x306adc,
    0x193a: 0x306a9c, 0x193f: 0x306ab8, 0x1957: 0x306ab8, 0x1962: 0x306ab8,
    0x1969: 0x309144, 0x1971: 0x265fe0, 0x197b: 0x309146, 0x1983: 0x274020,
    0x198a: 0x309146, 0x1991: 0x94031, 0x199a: 0x309146, 0x19a6: 0x309146,
    0x19ae: 0x309146, 0x19b9: 0x309146, 0x19c9: 0x306a84, 0x19ce: 0x306ab4,
    0x19dc: 0x306ad8, 0x19e5: 0x306ab4, 0x19f5: 0x306ad8, 0x19fe: 0x306ab4,
    0x1a0b: 0x306a8c, 0x1a10: 0x306ac0, 0x1a16: 0x306a8c, 0x1a21: 0x306a85,
    0x1a27: 0x306a8c, 0x1a32: 0x306ab4, 0x1a3e: 0x306ab4, 0x1a43: 0x306a8c,
    0x1a65: 0x219150, 0x1a6a: 0x21f360, 0x1a6f: 0x21aa60, 0x1a78: 0x2218e0,
    0x1a8f: 0x21e6e0, 0x1a96: 0x227ce0, 0x1a9f: 0x21f360, 0x1aa6: 0x21aa60,
    0x1ac0: 0x227ce0, 0x1acf: 0x227ce0, 0x1ad6: 0x21e6e0, 0x1add: 0x227ce0,
    0x1ae6: 0x309134, 0x1af4: 0x306ad8, 0x1b28: 0x30914e, 0x1b3e: 0x228960,
    0x1b47: 0x940b1, 0x1b4e: 0x30914e, 0x1b58: 0x25a560, 0x1b68: 0x940b1,
    0x1b6f: 0x25555c, 0x1b77: 0x227ce0, 0x1b7d: 0x25b5df, 0x1b97: 0x30914e,
    0x1bb9: 0x306a84, 0x1bc7: 0x309144, 0x1bd7: 0x309144, 0x1be5: 0x306abc,
    0x1bef: 0x306ac0, 0x1bf6: 0x309144, 0x1bfd: 0x26d3a0, 0x1c17: 0x309144,
    0x1c24: 0x306a88, 0x1c29: 0x306a9c, 0x1c2e: 0x306ab8, 0x1c46: 0x306ab8,
    0x1c51: 0x306ab8, 0x1c5f: 0x306adc, 0x1c66: 0x309144, 0x1c6e: 0x265fe0,
    0x1c78: 0x309146, 0x1c80: 0x274020, 0x1c87: 0x309146, 0x1c8e: 0x94031,
    0x1c97: 0x309146, 0x1ca3: 0x309146, 0x1cab: 0x309146, 0x1cb6: 0x309146,
    0x1cc6: 0x306a84, 0x1ccb: 0x306ab4, 0x1cd9: 0x306ad8, 0x1ce2: 0x306ab4,
    0x1cf2: 0x306ad8, 0x1cfb: 0x306ab4, 0x1d08: 0x306a8c, 0x1d0d: 0x306ac0,
    0x1d13: 0x306a8c, 0x1d1e: 0x306a85, 0x1d24: 0x306a8c, 0x1d2f: 0x306ab4,
    0x1d3b: 0x306ab4, 0x1d40: 0x306a8c, 0x1d59: 0x219150, 0x1d5e: 0x21f360,
    0x1d63: 0x223e60, 0x1d6c: 0x2218e0, 0x1d88: 0x21e6e0, 0x1d8f: 0x227ce0,
    0x1d9a: 0x21e6e0, 0x1da1: 0x227ce0, 0x1da8: 0x309134, 0x1db2: 0x940b1,
    0x1dc0: 0x25555c, 0x1dc6: 0x25b5df, 0x1dcd: 0x30912a, 0x1dd2: 0x940b1,
    0x1de0: 0x94187, 0x1dfc: 0x309124, 0x1e03: 0x309122, 0x1e0e: 0x30912a,
    0x1e14: 0x309128, 0x1e1b: 0x309134, 0x1e31: 0x26cd20, 0x1e3e: 0x94029,
    0x1e73: 0x21e6e0, 0x1e7b: 0x227ce0, 0x1e97: 0x21e6e0, 0x1e9f: 0x227ce0,
    0x1ebf: 0x940b1, 0x1ec9: 0x30914e, 0x1edb: 0x25555c, 0x1ee1: 0x25b5df,
    0x1ee6: 0x940b1, 0x1ef2: 0x258560,
}
WALLSCAN_PARTS = (
    ('wallscan_asm_48588', 0x48588, 1),
    ('wallscan_asm_485f1', 0x485f1, 6),
    ('wallscan_asm_485fc', 0x485fc, 6),
    ('wallscan_asm_48617', 0x48617, 2),
    ('wallscan_asm_48626', 0x48626, 6),
    ('wallscan_asm_48639', 0x48639, 2),
    ('wallscan_asm_48647', 0x48647, 6),
    ('wallscan_asm_4865c', 0x4865c, 2),
    ('wallscan_asm_4866a', 0x4866a, 2),
    ('wallscan_asm_4869e', 0x4869e, 2),
    ('wallscan_asm_486c3', 0x486c3, 3),
    ('wallscan_asm_48709', 0x48709, 2),
    ('wallscan_asm_48740', 0x48740, 2),
    ('wallscan_asm_48793', 0x48793, 2),
    ('wallscan_asm_48799', 0x48799, 2),
    ('wallscan_asm_487a3', 0x487a3, 2),
    ('wallscan_asm_487ac', 0x487ac, 2),
    ('wallscan_asm_487c7', 0x487c7, 5),
    ('wallscan_asm_487de', 0x487de, 6),
    ('wallscan_asm_487f5', 0x487f5, 2),
    ('wallscan_asm_487f9', 0x487f9, 2),
    ('wallscan_asm_487fe', 0x487fe, 3),
    ('wallscan_asm_48805', 0x48805, 4),
    ('wallscan_asm_4881a', 0x4881a, 2),
    ('wallscan_asm_4881e', 0x4881e, 2),
    ('wallscan_asm_4882c', 0x4882c, 10),
    ('wallscan_asm_48849', 0x48849, 6),
    ('wallscan_asm_4887f', 0x4887f, 2),
    ('wallscan_asm_48886', 0x48886, 2),
    ('wallscan_asm_4888d', 0x4888d, 2),
    ('wallscan_asm_48895', 0x48895, 2),
    ('wallscan_asm_488a6', 0x488a6, 6),
    ('wallscan_asm_488b9', 0x488b9, 2),
    ('wallscan_asm_48932', 0x48932, 2),
    ('wallscan_asm_48940', 0x48940, 2),
    ('wallscan_asm_48966', 0x48966, 6),
    ('wallscan_asm_48971', 0x48971, 11),
    ('wallscan_asm_4898a', 0x4898a, 5),
    ('wallscan_asm_489a6', 0x489a6, 2),
    ('wallscan_asm_489aa', 0x489aa, 2),
    ('wallscan_asm_489cb', 0x489cb, 2),
    ('wallscan_asm_489cf', 0x489cf, 2),
    ('wallscan_asm_489e0', 0x489e0, 2),
    ('wallscan_asm_489f2', 0x489f2, 5),
    ('wallscan_asm_48a13', 0x48a13, 2),
    ('wallscan_asm_48a1a', 0x48a1a, 2),
    ('wallscan_asm_48a27', 0x48a27, 2),
    ('wallscan_asm_48a2b', 0x48a2b, 2),
    ('wallscan_asm_48a34', 0x48a34, 2),
    ('wallscan_asm_48a3b', 0x48a3b, 2),
    ('wallscan_asm_48aa6', 0x48aa6, 6),
    ('wallscan_asm_48ab5', 0x48ab5, 6),
    ('wallscan_asm_48ad6', 0x48ad6, 6),
    ('wallscan_asm_48b13', 0x48b13, 6),
    ('wallscan_asm_48b36', 0x48b36, 2),
    ('wallscan_asm_48b43', 0x48b43, 2),
    ('wallscan_asm_48b54', 0x48b54, 2),
    ('wallscan_asm_48b75', 0x48b75, 6),
    ('wallscan_asm_48bb0', 0x48bb0, 6),
    ('wallscan_asm_48bcc', 0x48bcc, 4),
    ('wallscan_asm_48bd6', 0x48bd6, 2),
    ('wallscan_asm_48bdd', 0x48bdd, 8),
    ('wallscan_asm_48be9', 0x48be9, 2),
    ('wallscan_asm_48bee', 0x48bee, 4),
    ('wallscan_asm_48bf4', 0x48bf4, 2),
    ('wallscan_asm_48bf8', 0x48bf8, 14),
    ('wallscan_asm_48c08', 0x48c08, 4),
    ('wallscan_asm_48c12', 0x48c12, 4),
    ('wallscan_asm_48c18', 0x48c18, 4),
    ('wallscan_asm_48c26', 0x48c26, 2),
    ('wallscan_asm_48c2c', 0x48c2c, 2),
    ('wallscan_asm_48c38', 0x48c38, 2),
    ('wallscan_asm_48c3c', 0x48c3c, 2),
    ('wallscan_asm_48c48', 0x48c48, 2),
    ('wallscan_asm_48c56', 0x48c56, 2),
    ('wallscan_asm_48c5a', 0x48c5a, 6),
    ('wallscan_asm_48c6b', 0x48c6b, 2),
    ('wallscan_asm_48caa', 0x48caa, 2),
    ('wallscan_asm_48cef', 0x48cef, 2),
    ('wallscan_asm_48d32', 0x48d32, 6),
    ('wallscan_asm_48d6d', 0x48d6d, 5),
    ('wallscan_asm_48d77', 0x48d77, 2),
    ('wallscan_asm_48db5', 0x48db5, 2),
    ('wallscan_asm_48df3', 0x48df3, 2),
    ('wallscan_asm_48e33', 0x48e33, 2),
    ('wallscan_asm_48e73', 0x48e73, 2),
    ('wallscan_asm_48ea7', 0x48ea7, 2),
    ('wallscan_asm_48ed8', 0x48ed8, 2),
    ('wallscan_asm_48f0a', 0x48f0a, 2),
    ('wallscan_asm_48f2e', 0x48f2e, 1),
    ('wallscan_asm_48f3c', 0x48f3c, 2),
    ('wallscan_asm_48f60', 0x48f60, 1),
    ('wallscan_asm_48f92', 0x48f92, 15),
    ('wallscan_asm_48fb2', 0x48fb2, 2),
    ('wallscan_asm_48fb6', 0x48fb6, 2),
    ('wallscan_asm_48fd7', 0x48fd7, 2),
    ('wallscan_asm_48fdb', 0x48fdb, 2),
    ('wallscan_asm_48fe9', 0x48fe9, 6),
    ('wallscan_asm_49009', 0x49009, 6),
    ('wallscan_asm_49040', 0x49040, 2),
    ('wallscan_asm_49047', 0x49047, 2),
    ('wallscan_asm_4904f', 0x4904f, 5),
    ('wallscan_asm_4905a', 0x4905a, 2),
    ('wallscan_asm_4906b', 0x4906b, 6),
    ('wallscan_asm_4907e', 0x4907e, 2),
    ('wallscan_asm_490f9', 0x490f9, 2),
    ('wallscan_asm_49131', 0x49131, 6),
    ('wallscan_asm_4913e', 0x4913e, 2),
    ('wallscan_asm_49151', 0x49151, 7),
    ('wallscan_asm_49168', 0x49168, 1),
    ('wallscan_asm_49172', 0x49172, 2),
    ('wallscan_asm_4917c', 0x4917c, 6),
)
WALLSCAN_POINTERS = {
    0x017: 0x309144, 0x01f: 0x272020, 0x027: 0x274020, 0x031: 0x309144,
    0x03e: 0x278ca0, 0x047: 0x278ca0, 0x054: 0x26cda0, 0x05a: 0x94029,
    0x062: 0x26cda0, 0x088: 0x306af4, 0x0ca: 0x309144, 0x0d1: 0x27fca0,
    0x0df: 0x94003, 0x0e7: 0x306ae8, 0x0f7: 0x94029, 0x120: 0x306ae8,
    0x12a: 0x94029, 0x155: 0x309144, 0x15b: 0x265fe0, 0x171: 0x94031,
    0x18f: 0x309144, 0x195: 0x265fe0, 0x1a8: 0x94031, 0x1bf: 0x309144,
    0x1c5: 0x265fe0, 0x1d6: 0x306adc, 0x1dd: 0x283ca0, 0x1e8: 0x309146,
    0x201: 0x21e6e0, 0x209: 0x227ce0, 0x221: 0x94003, 0x22e: 0x306ae8,
    0x234: 0x306b4c, 0x24c: 0x306b74, 0x252: 0x306ae8, 0x265: 0x21e6e0,
    0x28a: 0x227ce0, 0x2b6: 0x306ab8, 0x2bf: 0x306a88, 0x2df: 0x219010,
    0x2e5: 0x306abc, 0x2f3: 0x219040, 0x30b: 0x219040, 0x317: 0x219040,
    0x327: 0x219040, 0x32f: 0x219040, 0x33b: 0x219040, 0x34e: 0x306ab4,
    0x359: 0x306ae4, 0x35e: 0x219020, 0x369: 0x219020, 0x373: 0x306a8c,
    0x37d: 0x219040, 0x38a: 0x309144, 0x38f: 0x219030, 0x399: 0x27fca0,
    0x39f: 0x219030, 0x3a6: 0x306bb0, 0x3b0: 0x219010, 0x3b5: 0x219020,
    0x415: 0x21e6e0, 0x43a: 0x227ce0, 0x462: 0x94029, 0x47e: 0x306abc,
    0x4c0: 0x309144, 0x4c7: 0x27fca0, 0x4d0: 0x219040, 0x4e1: 0x306ab4,
    0x4ed: 0x306ae4, 0x4f4: 0x219020, 0x500: 0x219020, 0x50a: 0x306a8c,
    0x513: 0x219030, 0x544: 0x306ab8, 0x54c: 0x306a88, 0x57b: 0x219010,
    0x581: 0x306ab8, 0x589: 0x306a88, 0x5a4: 0x219010, 0x5aa: 0x21901c,
    0x5c0: 0x219010, 0x5c5: 0x219014, 0x5ca: 0x219018, 0x5e3: 0x306ab8,
    0x5eb: 0x306a88, 0x618: 0x219014, 0x61e: 0x306ab8, 0x626: 0x306a88,
    0x642: 0x219018, 0x6f0: 0x219040, 0x6f7: 0x306bb0, 0x6fd: 0x219030,
    0x709: 0x219010, 0x710: 0x219020, 0x734: 0x219044, 0x73a: 0x219034,
    0x741: 0x306bb0, 0x74d: 0x219014, 0x754: 0x219024, 0x775: 0x219048,
    0x77b: 0x219038, 0x782: 0x306bb0, 0x788: 0x219018, 0x798: 0x219028,
    0x7c0: 0x21904c, 0x7c6: 0x21903c, 0x7cd: 0x306bb0, 0x7d9: 0x21901c,
    0x7e0: 0x21902c, 0x7fc: 0x219040, 0x802: 0x219030, 0x809: 0x306bb0,
    0x815: 0x219010, 0x81a: 0x219020, 0x825: 0x219030, 0x837: 0x219034,
    0x83d: 0x219014, 0x846: 0x306bb0, 0x850: 0x219044, 0x858: 0x219024,
    0x863: 0x219034, 0x875: 0x219048, 0x880: 0x306bb0, 0x886: 0x219038,
    0x890: 0x219018, 0x895: 0x219028, 0x8a3: 0x219038, 0x8b5: 0x21904c,
    0x8c0: 0x306bb0, 0x8c6: 0x21903c, 0x8d0: 0x21901c, 0x8d5: 0x21902c,
    0x8e3: 0x21903c, 0x8f8: 0x306bb0, 0x915: 0x306bb4, 0x929: 0x219040,
    0x92f: 0x219030, 0x937: 0x219010, 0x93e: 0x219020, 0x95a: 0x219044,
    0x960: 0x219034, 0x96a: 0x219024, 0x972: 0x219014, 0x988: 0x219048,
    0x98e: 0x219038, 0x994: 0x219018, 0x9a4: 0x219028, 0x9be: 0x21904c,
    0x9c4: 0x21903c, 0x9ce: 0x21902c, 0x9d6: 0x21901c, 0xa22: 0x21e6e0,
    0xa47: 0x227ce0, 0xa76: 0x306ab8, 0xa7f: 0x306a88, 0xaa1: 0x219010,
    0xaa7: 0x306abc, 0xab4: 0x219040, 0xad0: 0x219040, 0xadc: 0x219040,
    0xaec: 0x219040, 0xaf4: 0x219040, 0xb00: 0x219040, 0xb13: 0x306ab4,
    0xb1e: 0x306ae4, 0xb23: 0x219020, 0xb2e: 0x219020, 0xb44: 0x306a8c,
    0xb4e: 0x309144, 0xb53: 0x219030, 0xb5d: 0x27fca0, 0xb63: 0x219030,
    0xb6a: 0x306bb0, 0xb6f: 0x219040, 0xb77: 0x219020, 0xb7f: 0x219010,
    0xbb3: 0x94003,
}
MASKWALLSCAN_PARTS = (
    ('maskwallscan_save_frame_pointer', 0x49192, 1),
    ('maskwallscan_reject_width', 0x491fb, 2),
    ('maskwallscan_reject_height', 0x49202, 2),
    ('maskwallscan_upper_endpoint_join', 0x49219, 2),
    ('maskwallscan_reject_upper', 0x49228, 6),
    ('maskwallscan_lower_endpoint_join', 0x4923b, 2),
    ('maskwallscan_reject_lower', 0x49249, 6),
    ('maskwallscan_cache_hit', 0x4925e, 2),
    ('maskwallscan_planar_mode_branch', 0x4926c, 2),
    ('maskwallscan_planar_extent_branch', 0x492a0, 2),
    ('maskwallscan_planar_vga_output', 0x492ba, 14),
    ('maskwallscan_texture_width_branch', 0x4930b, 2),
    ('maskwallscan_texture_height_branch', 0x49342, 2),
    ('maskwallscan_open_column_branch', 0x4939f, 2),
    ('maskwallscan_all_columns_clipped_branch', 0x493a5, 2),
    ('maskwallscan_advance_clipped_column_branch', 0x493af, 2),
    ('maskwallscan_linear_destination_branch', 0x493b8, 2),
    ('maskwallscan_column_scan_continuation', 0x493d3, 5),
    ('maskwallscan_publish_linear_destination_branch', 0x493ea, 2),
    ('maskwallscan_select_top_branch', 0x49415, 2),
    ('maskwallscan_select_bottom_branch', 0x49449, 2),
    ('maskwallscan_skip_empty_column_branch', 0x49456, 6),
    ('maskwallscan_scale_visibility_product', 0x49476, 6),
    ('maskwallscan_wrap_texture_x_branch', 0x494ad, 2),
    ('maskwallscan_texture_mask_branch', 0x494b4, 2),
    ('maskwallscan_texture_column_divide', 0x494bb, 2),
    ('maskwallscan_texture_scale_join', 0x494c3, 2),
    ('maskwallscan_texture_row_shift_branch', 0x494d4, 2),
    ('maskwallscan_texture_row_join', 0x494e7, 2),
    ('maskwallscan_single_column_end_branch', 0x49594, 6),
    ('maskwallscan_single_column_continuation', 0x4959f, 11),
    ('maskwallscan_group_first_lane_branch', 0x495b8, 5),
    ('maskwallscan_group_upper_bound_branch', 0x495e1, 2),
    ('maskwallscan_group_lower_bound_branch', 0x4960d, 2),
    ('maskwallscan_group_visible_lane_branch', 0x4961b, 2),
    ('maskwallscan_group_invisible_lane_branch', 0x4962d, 5),
    ('maskwallscan_group_width_branch', 0x4964e, 2),
    ('maskwallscan_group_mask_branch', 0x49655, 2),
    ('maskwallscan_group_texture_divide', 0x49662, 2),
    ('maskwallscan_group_remainder_branch', 0x49666, 2),
    ('maskwallscan_group_height_branch', 0x4966f, 2),
    ('maskwallscan_group_multiply_branch', 0x49676, 2),
    ('maskwallscan_group_next_lane_branch', 0x496e1, 6),
    ('maskwallscan_skip_fully_clipped_group_branch', 0x496f0, 6),
    ('maskwallscan_first_lane_visibility_product', 0x49711, 6),
    ('maskwallscan_last_lane_visibility_product', 0x4974a, 6),
    ('maskwallscan_different_edge_shades_branch', 0x4976d, 2),
    ('maskwallscan_clipped_edge_shade_branch', 0x4977a, 2),
    ('maskwallscan_shared_shade_join', 0x4978b, 2),
    ('maskwallscan_first_inner_visibility_product', 0x497ae, 6),
    ('maskwallscan_second_inner_visibility_product', 0x497e6, 6),
    ('maskwallscan_compare_trailing_top_branch', 0x4980c, 2),
    ('maskwallscan_choose_trailing_top_join', 0x49810, 2),
    ('maskwallscan_compare_leading_top_branch', 0x4981d, 2),
    ('maskwallscan_compare_common_top_branch', 0x49823, 2),
    ('maskwallscan_select_leading_top_branch', 0x4982e, 2),
    ('maskwallscan_select_leading_top_join', 0x49832, 2),
    ('maskwallscan_select_trailing_top_branch', 0x4983e, 2),
    ('maskwallscan_compare_trailing_bottom_branch', 0x4984e, 2),
    ('maskwallscan_compare_leading_bottom_branch', 0x4985c, 2),
    ('maskwallscan_compare_common_bottom_branch', 0x49862, 2),
    ('maskwallscan_select_leading_bottom_branch', 0x4986e, 2),
    ('maskwallscan_select_leading_bottom_join', 0x49872, 2),
    ('maskwallscan_select_trailing_bottom_branch', 0x4987e, 2),
    ('maskwallscan_common_clip_mask_branch', 0x4988c, 2),
    ('maskwallscan_shared_row_range_branch', 0x49890, 6),
    ('maskwallscan_skip_fallback_lane_zero_branch', 0x498a1, 2),
    ('maskwallscan_skip_fallback_lane_one_branch', 0x498e0, 2),
    ('maskwallscan_skip_fallback_lane_two_branch', 0x49925, 2),
    ('maskwallscan_skip_fallback_lane_three_branch', 0x49968, 6),
    ('maskwallscan_fallback_last_lane_draw_branch', 0x499a3, 5),
    ('maskwallscan_skip_group_leading_lane_zero_branch', 0x499ad, 2),
    ('maskwallscan_skip_group_leading_lane_one_branch', 0x499eb, 2),
    ('maskwallscan_skip_group_leading_lane_two_branch', 0x49a29, 2),
    ('maskwallscan_skip_group_leading_lane_three_branch', 0x49a69, 2),
    ('maskwallscan_skip_shared_group_band_branch', 0x49aa9, 2),
    ('maskwallscan_skip_trailing_lane_zero_branch', 0x49add, 2),
    ('maskwallscan_skip_trailing_lane_one_branch', 0x49b0e, 2),
    ('maskwallscan_skip_trailing_lane_two_branch', 0x49b40, 2),
    ('maskwallscan_skip_trailing_lane_three_branch', 0x49b72, 2),
    ('maskwallscan_next_group_or_remainder_branch', 0x49bc8, 11),
    ('maskwallscan_remainder_upper_branch', 0x49bfa, 2),
    ('maskwallscan_remainder_lower_branch', 0x49c2e, 2),
    ('maskwallscan_remainder_empty_branch', 0x49c3b, 6),
    ('maskwallscan_remainder_visibility_product', 0x49c58, 6),
    ('maskwallscan_remainder_texture_x_branch', 0x49c8e, 2),
    ('maskwallscan_remainder_texture_mask_branch', 0x49c95, 2),
    ('maskwallscan_remainder_texture_divide', 0x49ca1, 2),
    ('maskwallscan_remainder_texture_remainder_branch', 0x49ca9, 2),
    ('maskwallscan_remainder_texture_height_branch', 0x49cb6, 2),
    ('maskwallscan_remainder_texture_scale_join', 0x49cc9, 2),
    ('maskwallscan_remainder_column_repeat_branch', 0x49d77, 6),
    ('maskwallscan_remainder_planar_test_branch', 0x49d84, 2),
    ('maskwallscan_remainder_lane_wrap_branch', 0x49d97, 7),
    ('maskwallscan_remainder_vga_output', 0x49dae, 1),
    ('maskwallscan_remainder_planar_step_branch', 0x49db8, 6),
    ('maskwallscan_remainder_last_lane_branch', 0x49dc6, 11),
)
TRANSMASKVLINE2_POINTERS = {
    0x015: 0x940b5, 0x034: 0x94003, 0x044: 0x306b9c, 0x04c: 0x306b94,
    0x054: 0x2713a0, 0x05c: 0x21aa60, 0x06d: 0x306b9c, 0x075: 0x306b94,
    0x07d: 0x278020, 0x085: 0x2263e0, 0x0a4: 0x306b9c, 0x0ac: 0x306b94,
    0x0b4: 0x2713a0, 0x0bc: 0x21aa60, 0x0cd: 0x306b9c, 0x0d5: 0x306b94,
    0x0dd: 0x278020, 0x0e7: 0x2263e0, 0x107: 0x306a88, 0x10d: 0x306ab8,
    0x117: 0x2218e0, 0x11d: 0x306adc, 0x135: 0x283ca0, 0x13c: 0x219010,
    0x141: 0x306adc, 0x152: 0x306ab8, 0x15c: 0x2218e0, 0x162: 0x306a88,
    0x17b: 0x283ca0, 0x181: 0x219010, 0x18a: 0x309146, 0x190: 0x219014,
    0x19b: 0x306ab4, 0x1a2: 0x2218e0, 0x1af: 0x2218e0, 0x1b8: 0x306ae4,
    0x1c8: 0x219020, 0x1cd: 0x306a8c, 0x1d5: 0x219030, 0x1e3: 0x219024,
    0x1ec: 0x306abc, 0x1f3: 0x309144, 0x1fc: 0x219150, 0x201: 0x219034,
    0x20b: 0x272020, 0x221: 0x309144, 0x229: 0x274020, 0x235: 0x27fca0,
    0x23d: 0x306abc, 0x243: 0x219040, 0x24a: 0x219150, 0x254: 0x272020,
    0x26a: 0x309144, 0x272: 0x274020, 0x27c: 0x27fca0, 0x287: 0x219044,
    0x2ad: 0x94003, 0x2bb: 0x306ae8, 0x2c1: 0x306b4c, 0x2cc: 0x306b74,
    0x2d2: 0x306ae8, 0x2f8: 0x219040, 0x2fe: 0x219030, 0x305: 0x306bb0,
    0x30b: 0x219010, 0x314: 0x219020, 0x31f: 0x219030, 0x330: 0x219044,
    0x336: 0x219034, 0x33c: 0x219014, 0x345: 0x306bb0, 0x358: 0x219024,
    0x362: 0x219034, 0x373: 0x219024, 0x379: 0x219030, 0x37e: 0x306aa4,
    0x388: 0x219044, 0x38e: 0x219040, 0x395: 0x306bb0, 0x39c: 0x306bb0,
    0x3a4: 0x219020, 0x3ac: 0x306aa8, 0x3b1: 0x219034, 0x3c4: 0x94008,
    0x3ce: 0x94008, 0x3d5: 0x219030, 0x3da: 0x306aa4, 0x3df: 0x219034,
    0x3e4: 0x306aa8, 0x403: 0x219040, 0x409: 0x306aa4, 0x40f: 0x219010,
    0x415: 0x306bb4, 0x422: 0x219020, 0x42d: 0x219044, 0x433: 0x306bb4,
    0x442: 0x306aa8, 0x44a: 0x219014, 0x453: 0x219024,
}
INVENTORY_PANEL_PARTS = (
    ('draw_inventory_panel', 0x11628, 9),
    ('inventory_panel_asm_11649', 0x11649, 2),
    ('inventory_panel_asm_1166e', 0x1166e, 5),
    ('inventory_panel_asm_11678', 0x11678, 2),
    ('inventory_panel_asm_1169d', 0x1169d, 2),
    ('inventory_panel_asm_116a4', 0x116a4, 2),
    ('inventory_panel_asm_116c9', 0x116c9, 2),
    ('inventory_panel_asm_11739', 0x11739, 2),
    ('inventory_panel_asm_11741', 0x11741, 2),
    ('inventory_panel_asm_1175a', 0x1175a, 2),
    ('inventory_panel_asm_1177e', 0x1177e, 2),
    ('inventory_panel_asm_1178d', 0x1178d, 2),
    ('inventory_panel_asm_117c6', 0x117c6, 2),
    ('inventory_panel_asm_117f7', 0x117f7, 2),
    ('inventory_panel_asm_11802', 0x11802, 2),
    ('inventory_panel_asm_11806', 0x11806, 2),
    ('inventory_panel_asm_1180d', 0x1180d, 2),
    ('inventory_panel_asm_11814', 0x11814, 2),
    ('inventory_panel_asm_11859', 0x11859, 2),
    ('inventory_panel_asm_118aa', 0x118aa, 2),
    ('inventory_panel_asm_118b6', 0x118b6, 2),
    ('inventory_panel_asm_118ce', 0x118ce, 2),
    ('inventory_panel_asm_118d9', 0x118d9, 2),
    ('inventory_panel_asm_118de', 0x118de, 2),
    ('inventory_panel_asm_118ea', 0x118ea, 2),
    ('inventory_panel_asm_11902', 0x11902, 2),
    ('inventory_panel_asm_119d7', 0x119d7, 2),
    ('inventory_panel_asm_119f0', 0x119f0, 2),
    ('inventory_panel_asm_119f7', 0x119f7, 2),
    ('inventory_panel_asm_11a0f', 0x11a0f, 2),
    ('inventory_panel_asm_11a1e', 0x11a1e, 2),
    ('inventory_panel_asm_11a2b', 0x11a2b, 2),
    ('inventory_panel_asm_11a34', 0x11a34, 2),
    ('inventory_panel_asm_11a42', 0x11a42, 2),
    ('inventory_panel_asm_11a59', 0x11a59, 2),
    ('inventory_panel_asm_11a60', 0x11a60, 2),
    ('inventory_panel_asm_11a67', 0x11a67, 2),
    ('inventory_panel_asm_11ab8', 0x11ab8, 2),
    ('inventory_panel_asm_11b43', 0x11b43, 18),
    ('inventory_panel_asm_11b75', 0x11b75, 9),
    ('inventory_panel_asm_11bc5', 0x11bc5, 2),
    ('inventory_panel_asm_11bdb', 0x11bdb, 5),
    ('inventory_panel_asm_11be7', 0x11be7, 9),
    ('inventory_panel_asm_11bf4', 0x11bf4, 5),
    ('inventory_panel_asm_11c01', 0x11c01, 5),
    ('inventory_panel_asm_11c18', 0x11c18, 6),
    ('inventory_panel_asm_11c22', 0x11c22, 27),
    ('inventory_panel_asm_11c5e', 0x11c5e, 2),
    ('inventory_panel_asm_11c65', 0x11c65, 4),
    ('inventory_panel_asm_11ca2', 0x11ca2, 5),
    ('inventory_panel_asm_11cb0', 0x11cb0, 9),
    ('inventory_panel_asm_11cc2', 0x11cc2, 14),
    ('inventory_panel_asm_11d12', 0x11d12, 14),
    ('inventory_panel_asm_11d38', 0x11d38, 10),
    ('inventory_panel_asm_11d5f', 0x11d5f, 20),
    ('inventory_panel_asm_11dae', 0x11dae, 2),
    ('inventory_panel_asm_11dc7', 0x11dc7, 2),
    ('inventory_panel_asm_11e54', 0x11e54, 10),
)
INVENTORY_PANEL_POINTERS = {10: 0x306b98, 16: 0x306b9c, 200: 0x306b90, 207: 0x306b98, 213: 0x306b94, 220: 0x306b9c, 264: 0xff87c,
      301: 0x83b9d, 316: 0xff87c, 326: 0xff87c, 362: 0x83e10, 403: 0xff87c, 408: 0xff877, 431: 0xff87c,
      455: 0xff87c, 496: 0x306b90, 503: 0x306b98, 510: 0x306b94, 517: 0x306b9c, 564: 0x306b90, 571: 0x306b98,
      578: 0x306b94, 585: 0x306b9c, 626: 0xfa994, 633: 0x82bf2, 647: 0x83e10, 659: 0x83e10, 671: 0x83e10,
      683: 0x83e10, 699: 0x83e10, 711: 0x83e10, 723: 0x83e10, 735: 0x83e10, 805: 0x83b9d, 812: 0x83e10,
      830: 0x82bf2, 860: 0x82bf0, 887: 0x82bf6, 956: 0x82bf6, 964: 0x83e14, 995: 0x83e14, 1020: 0x83e14,
      1118: 0x83e10, 1199: 0x83e10, 1298: 0xfdee2, 1318: 0x83e12, 1344: 0x83e12, 1353: 0x82bf6, 1372: 0xff8dc,
      1387: 0xff8da, 1413: 0x83b9d, 1419: 0xff8d8, 1426: 0x93654, 1432: 0xe793c, 1442: 0x83b9d, 1448: 0x82bf6,
      1455: 0x83b9d, 1467: 0x83b9d, 1516: 0x83e14, 1583: 0x83e14, 1627: 0x83b9d, 1644: 0x83e14, 1654: 0x82bf6,
      1742: 0x82bf2, 1750: 0x82bf0, 1773: 0x82bf6, 1811: 0x83b9d, 1820: 0x82bf6, 1833: 0x83b9d, 1877: 0x8227d,
      1884: 0x83b9d, 1898: 0xf70c8, 1910: 0x8227d, 1917: 0x8226d, 1947: 0x83b9d, 1972: 0xff8dc, 1988: 0xff8da,
      2002: 0xff8d8, 2009: 0x83b9d, 2017: 0x82bf6, 2026: 0x83e12, 2059: 0x82bf2, 2075: 0x82bf0}

MAP_OVERLAY_PARTS = (
    ('draw_map_overlays', 0x3279b, 13),
    ('map_overlay_asm_327f8', 0x327f8, 6),
    ('map_overlay_asm_32812', 0x32812, 6),
    ('map_overlay_asm_328b4', 0x328b4, 2),
    ('map_overlay_asm_328f7', 0x328f7, 2),
    ('map_overlay_asm_32903', 0x32903, 2),
    ('map_overlay_asm_3295e', 0x3295e, 2),
    ('map_overlay_asm_3297a', 0x3297a, 2),
    ('map_overlay_asm_32993', 0x32993, 2),
    ('map_overlay_asm_32a1e', 0x32a1e, 15),
    ('map_overlay_asm_32a56', 0x32a56, 15),
    ('map_overlay_asm_32aaf', 0x32aaf, 15),
    ('map_overlay_asm_32ae7', 0x32ae7, 15),
    ('map_overlay_asm_32bc8', 0x32bc8, 28),
    ('map_overlay_asm_32bf7', 0x32bf7, 2),
    ('map_overlay_asm_32c3e', 0x32c3e, 4),
    ('map_overlay_asm_32c45', 0x32c45, 8),
    ('map_overlay_asm_32c50', 0x32c50, 4),
    ('map_overlay_asm_32c56', 0x32c56, 2),
    ('map_overlay_asm_32c5b', 0x32c5b, 4),
    ('map_overlay_asm_32c6b', 0x32c6b, 2),
    ('map_overlay_asm_32c7a', 0x32c7a, 2),
    ('map_overlay_asm_32c8b', 0x32c8b, 2),
    ('map_overlay_asm_32c9c', 0x32c9c, 2),
    ('map_overlay_asm_32cd2', 0x32cd2, 6),
    ('map_overlay_asm_32cf2', 0x32cf2, 6),
    ('map_overlay_asm_32d05', 0x32d05, 30),
    ('map_overlay_asm_32d60', 0x32d60, 15),
    ('map_overlay_asm_32d8d', 0x32d8d, 15),
    ('map_overlay_asm_32dd1', 0x32dd1, 8),
    ('map_overlay_asm_32e02', 0x32e02, 15),
    ('map_overlay_asm_32e28', 0x32e28, 15),
    ('map_overlay_asm_32e53', 0x32e53, 2),
    ('map_overlay_asm_32e84', 0x32e84, 6),
    ('map_overlay_asm_32e99', 0x32e99, 6),
    ('map_overlay_asm_32fbe', 0x32fbe, 10),
    ('map_overlay_asm_32fe2', 0x32fe2, 2),
    ('map_overlay_asm_33040', 0x33040, 6),
    ('map_overlay_asm_330be', 0x330be, 2),
    ('map_overlay_asm_33148', 0x33148, 6),
    ('map_overlay_asm_33155', 0x33155, 2),
    ('map_overlay_asm_33160', 0x33160, 6),
    ('map_overlay_asm_33179', 0x33179, 6),
    ('map_overlay_asm_3319e', 0x3319e, 6),
    ('map_overlay_asm_331db', 0x331db, 15),
    ('map_overlay_asm_3320c', 0x3320c, 15),
    ('map_overlay_asm_33249', 0x33249, 15),
    ('map_overlay_asm_33278', 0x33278, 15),
    ('map_overlay_asm_3331e', 0x3331e, 2),
    ('map_overlay_asm_33330', 0x33330, 2),
    ('map_overlay_asm_3338b', 0x3338b, 5),
    ('map_overlay_asm_333bc', 0x333bc, 15),
    ('map_overlay_asm_333e6', 0x333e6, 15),
    ('map_overlay_asm_33418', 0x33418, 6),
    ('map_overlay_asm_33432', 0x33432, 6),
    ('map_overlay_asm_33460', 0x33460, 6),
    ('map_overlay_asm_33499', 0x33499, 6),
    ('map_overlay_asm_33500', 0x33500, 15),
    ('map_overlay_asm_33531', 0x33531, 15),
    ('map_overlay_asm_3356e', 0x3356e, 15),
    ('map_overlay_asm_335a3', 0x335a3, 15),
    ('map_overlay_asm_335c1', 0x335c1, 2),
    ('map_overlay_asm_335e6', 0x335e6, 15),
    ('map_overlay_asm_33614', 0x33614, 15),
    ('map_overlay_asm_33652', 0x33652, 15),
    ('map_overlay_asm_3367c', 0x3367c, 15),
    ('map_overlay_asm_33712', 0x33712, 3),
    ('map_overlay_asm_3376e', 0x3376e, 4),
    ('map_overlay_asm_33826', 0x33826, 2),
    ('map_overlay_asm_3386f', 0x3386f, 15),
    ('map_overlay_asm_338a7', 0x338a7, 15),
    ('map_overlay_asm_33907', 0x33907, 15),
    ('map_overlay_asm_3393f', 0x3393f, 15),
    ('map_overlay_asm_339af', 0x339af, 10),
)
MAP_OVERLAY_POINTERS = {30: 0x2b00a0, 59: 0x2b00a0, 75: 0x307e7c, 101: 0x307e7c, 154: 0x2fc3a0, 162: 0x2fc3a2, 170: 0x2b10a0, 181:
      0x2fc3a4, 196: 0x2fc3a8, 251: 0x26c920, 288: 0x26c920, 344: 0x2fc3a4, 352: 0x2fc3a8, 376: 0x2b10ae, 401:
      0x83cfa, 407: 0xe2f1c, 441: 0x2fc3a8, 447: 0x2fc3a4, 469: 0x2fc3a8, 475: 0x2fc3a4, 495: 0x2b10ae, 508:
      0x2fc3a8, 514: 0x2fc3a8, 555: 0x2fc3b8, 562: 0x2fc3b8, 574: 0x2fc3bc, 580: 0x2fc3bc, 660: 0x307e90, 716:
      0x307e8c, 744: 0x2b10a0, 805: 0x307e90, 861: 0x307e8c, 957: 0x309154, 972: 0x83cfa, 982: 0xe2f2c, 1006:
      0x30891e, 1022: 0x26cfa0, 1058: 0x2840a0, 1133: 0x83ccb, 1178: 0xf70d4, 1221: 0xf70bc, 1238: 0xf70bc,
      1254: 0xf70bc, 1271: 0xf70bc, 1287: 0xf70bc, 1324: 0xa0a2c, 1344: 0xa0a2c, 1351: 0xa0a30, 1376: 0xa0a30,
      1547: 0x83cfa, 1555: 0xe2f1c, 1586: 0x2b00a0, 1609: 0x2b00a0, 1702: 0x83cfa, 1714: 0xe2f2c, 1765:
      0x307e7c, 1777: 0x307e7c, 1798: 0x307e8c, 1843: 0x307e90, 1910: 0x307e90, 1925: 0x307e8c, 1977: 0x307e8c,
      1993: 0x307e90, 2057: 0x26cd20, 2107: 0xe2f2c, 2143: 0x306b90, 2154: 0x306b98, 2163: 0x306b94, 2172:
      0x306b9c, 2209: 0x307e7c, 2228: 0x307e8c, 2249: 0x307e90, 2304: 0x26d3a0, 2390: 0x2b00a0, 2422: 0x2b00a0,
      2433: 0x272020, 2808: 0x307e8c, 2830: 0x307e90, 2856: 0x83cfa, 2862: 0xe2f1c, 2887: 0x26d3a0, 2911:
      0x26d3a0, 2996: 0x2b00a0, 3008: 0x272020, 3029: 0x274020, 3087: 0x2b00a0, 3835: 0x307e90, 3848: 0x307e8c,
      3891: 0x307e8c, 3910: 0x307e90, 3945: 0x307e8c, 3951: 0x307e90, 3990: 0x307e8c, 3995: 0x307e90, 4031:
      0x279ca0, 4062: 0x309154, 4096: 0x2fc3a0, 4104: 0x2fc3a2, 4109: 0x2b10a0, 4171: 0x26c920, 4199: 0x272020,
      4213: 0x274020, 4325: 0x307e90, 4381: 0x307e8c, 4416: 0x2b10a0, 4477: 0x307e90, 4533: 0x307e8c, 4616:
      0x309154}
MAP_OVERLAY_DATA_SITES = (30, 59, 75, 101, 154, 162, 170, 181, 196, 251, 288, 344, 352, 376, 401, 407, 441, 447,
     469, 475, 495, 508, 514, 555, 562, 574, 580, 660, 716, 744, 805, 861, 957, 972, 982, 1006, 1022, 1058,
     1133, 1178, 1221, 1238, 1254, 1271, 1287, 1324, 1344, 1351, 1376, 1547, 1555, 1586, 1609, 1702, 1714, 1765,
     1777, 1798, 1843, 1910, 1925, 1977, 1993, 2057, 2107, 2143, 2154, 2163, 2172, 2209, 2228, 2249, 2304, 2390,
     2422, 2433, 2808, 2830, 2856, 2862, 2887, 2911, 2996, 3008, 3029, 3087, 3835, 3848, 3891, 3910, 3945, 3951,
     3990, 3995, 4031, 4062, 4096, 4104, 4109, 4171, 4199, 4213, 4325, 4381, 4416, 4477, 4533, 4616)


GROUSCAN_PARTS = (
    ('grouscan_asm_5f4b5', 0x5f4b5, 6),
    ('grouscan_asm_5f4d1', 0x5f4d1, 6),
    ('grouscan_asm_5f4fb', 0x5f4fb, 6),
    ('grouscan_asm_5f525', 0x5f525, 15),
    ('grouscan_asm_5f554', 0x5f554, 15),
    ('grouscan_asm_5f57b', 0x5f57b, 6),
    ('grouscan_asm_5f59c', 0x5f59c, 6),
    ('grouscan_asm_5f5c0', 0x5f5c0, 6),
    ('grouscan_asm_5f5f4', 0x5f5f4, 2),
    ('grouscan_asm_5f600', 0x5f600, 9),
    ('grouscan_asm_5f63a', 0x5f63a, 15),
    ('grouscan_asm_5f65c', 0x5f65c, 15),
    ('grouscan_asm_5f66d', 0x5f66d, 6),
    ('grouscan_asm_5f6b9', 0x5f6b9, 15),
    ('grouscan_asm_5f6d9', 0x5f6d9, 15),
    ('grouscan_asm_5f6ea', 0x5f6ea, 6),
    ('grouscan_asm_5f711', 0x5f711, 15),
    ('grouscan_asm_5f729', 0x5f729, 25),
    ('grouscan_asm_5f744', 0x5f744, 6),
    ('grouscan_asm_5f756', 0x5f756, 2),
    ('grouscan_asm_5f7b4', 0x5f7b4, 2),
    ('grouscan_asm_5f7d8', 0x5f7d8, 2),
    ('grouscan_asm_5f80b', 0x5f80b, 2),
    ('grouscan_asm_5f86a', 0x5f86a, 15),
    ('grouscan_asm_5f888', 0x5f888, 6),
    ('grouscan_asm_5f898', 0x5f898, 6),
    ('grouscan_asm_5f8aa', 0x5f8aa, 6),
    ('grouscan_asm_5f8ba', 0x5f8ba, 6),
    ('grouscan_asm_5f908', 0x5f908, 2),
    ('grouscan_asm_5f986', 0x5f986, 2),
    ('grouscan_asm_5f9af', 0x5f9af, 2),
    ('grouscan_asm_5f9fd', 0x5f9fd, 2),
    ('grouscan_asm_5fa0c', 0x5fa0c, 6),
    ('grouscan_asm_5fa20', 0x5fa20, 6),
    ('grouscan_asm_5fa31', 0x5fa31, 6),
    ('grouscan_asm_5fa9b', 0x5fa9b, 6),
    ('grouscan_asm_5faa7', 0x5faa7, 2),
    ('grouscan_asm_5fab1', 0x5fab1, 2),
    ('grouscan_asm_5fad1', 0x5fad1, 2),
    ('grouscan_asm_5fada', 0x5fada, 2),
    ('grouscan_asm_5faed', 0x5faed, 2),
    ('grouscan_asm_5faf1', 0x5faf1, 2),
    ('grouscan_asm_5fb04', 0x5fb04, 6),
    ('grouscan_asm_5fb29', 0x5fb29, 2),
    ('grouscan_asm_5fb2f', 0x5fb2f, 2),
    ('grouscan_asm_5fb65', 0x5fb65, 5),
    ('grouscan_asm_5fb72', 0x5fb72, 2),
    ('grouscan_asm_5fb90', 0x5fb90, 2),
    ('grouscan_asm_5fb94', 0x5fb94, 2),
    ('grouscan_asm_5fb99', 0x5fb99, 2),
    ('grouscan_asm_5fbac', 0x5fbac, 2),
    ('grouscan_asm_5fbb0', 0x5fbb0, 2),
    ('grouscan_asm_5fbd4', 0x5fbd4, 6),
    ('grouscan_asm_5fc03', 0x5fc03, 2),
    ('grouscan_asm_5fc20', 0x5fc20, 2),
    ('grouscan_asm_5fc28', 0x5fc28, 2),
    ('grouscan_asm_5fc4e', 0x5fc4e, 6),
    ('grouscan_asm_5fc76', 0x5fc76, 2),
    ('grouscan_asm_5fc80', 0x5fc80, 6),
    ('grouscan_asm_5fca1', 0x5fca1, 2),
    ('grouscan_asm_5fca9', 0x5fca9, 2),
    ('grouscan_asm_5fccf', 0x5fccf, 6),
    ('grouscan_asm_5fd00', 0x5fd00, 5),
    ('grouscan_asm_5fd29', 0x5fd29, 6),
    ('grouscan_asm_5fd5d', 0x5fd5d, 6),
    ('grouscan_asm_5fda0', 0x5fda0, 2),
    ('grouscan_asm_5fda8', 0x5fda8, 2),
    ('grouscan_asm_5fde5', 0x5fde5, 2),
    ('grouscan_asm_5fe06', 0x5fe06, 2),
    ('grouscan_asm_5fe0e', 0x5fe0e, 2),
    ('grouscan_asm_5fe67', 0x5fe67, 7),
    ('grouscan_asm_5feca', 0x5feca, 13),
)
GROUSCAN_POINTERS = {
    0x019: 0x2fc3a0, 0x02b: 0x306ad4, 0x031: 0x306ad0, 0x03e: 0x306ad8,
    0x04d: 0x306a84, 0x057: 0x309144, 0x060: 0x306a88, 0x06a: 0x306adc,
    0x07d: 0x306ad4, 0x083: 0x306ad0, 0x090: 0x306ad8, 0x09f: 0x306a84,
    0x0a9: 0x309144, 0x0b2: 0x306a88, 0x0bc: 0x306adc, 0x0d2: 0x309144,
    0x0d9: 0x26d3a0, 0x0eb: 0x309144, 0x0f2: 0x309144, 0x0fc: 0x272020,
    0x10a: 0x274020, 0x118: 0x27fca0, 0x128: 0x309144, 0x131: 0x278ca0,
    0x13a: 0x278ca0, 0x147: 0x26cda0, 0x14d: 0x94029, 0x155: 0x26cda0,
    0x15e: 0x2b10a0, 0x178: 0x2b10a0, 0x18c: 0x2b10a4, 0x19c: 0x306b20,
    0x1a2: 0x306b20, 0x1a8: 0x306b20, 0x1ae: 0x306b23, 0x1bd: 0x25fa60,
    0x1d4: 0x25fa60, 0x1e0: 0x306b20, 0x1e6: 0x306b20, 0x1ee: 0x306b20,
    0x1f5: 0x306b20, 0x20e: 0x253160, 0x238: 0x306b04, 0x23d: 0x306af8,
    0x24d: 0x306b04, 0x254: 0x306a78, 0x25b: 0x306ac8, 0x261: 0x306a78,
    0x26c: 0x306a7c, 0x271: 0x306ad0, 0x279: 0x306a80, 0x27e: 0x306ad4,
    0x287: 0x306b08, 0x28c: 0x306a50, 0x29a: 0x306b04, 0x2a3: 0x306ac8,
    0x2ae: 0x306a50, 0x2b3: 0x306af8, 0x2c7: 0x306a4c, 0x2cd: 0x306af8,
    0x2d2: 0x306ac8, 0x2e2: 0x306b14, 0x2e8: 0x306a58, 0x2f1: 0x306ae4,
    0x2f6: 0x306a8c, 0x313: 0x306a4c, 0x31f: 0x306a58, 0x344: 0x306a60,
    0x352: 0x306a78, 0x358: 0x306a7c, 0x36e: 0x306a70, 0x376: 0x306a84,
    0x37c: 0x306a70, 0x39c: 0x2b10a0, 0x3c2: 0x2b10a4, 0x3e3: 0x306b20,
    0x3e9: 0x306b20, 0x3ef: 0x306b20, 0x3f5: 0x306b23, 0x404: 0x25fa60,
    0x41b: 0x25fa60, 0x425: 0x306a78, 0x430: 0x306a7c, 0x456: 0x306a78,
    0x47c: 0x306a7c, 0x486: 0x306ad0, 0x49b: 0x306ad4, 0x4d9: 0x306a80,
    0x4f9: 0x306a50, 0x4fe: 0x306a4c, 0x507: 0x306a58, 0x52d: 0x306a4c,
    0x553: 0x306a58, 0x559: 0x306a84, 0x561: 0x306a78, 0x56a: 0x306a7c,
    0x56f: 0x306a78, 0x57a: 0x306a7c, 0x581: 0x306a7c, 0x586: 0x306a80,
    0x58f: 0x306a50, 0x594: 0x306a80, 0x59d: 0x306a50, 0x5a2: 0x306a4c,
    0x5ad: 0x306a58, 0x5b3: 0x306a78, 0x5b8: 0x306a4c, 0x5c7: 0x306a58,
    0x5cf: 0x306a4c, 0x5d5: 0x306a58, 0x5db: 0x306a84, 0x5e4: 0x306a80,
    0x5ea: 0x306a4c, 0x5f0: 0x306a78, 0x5fc: 0x306a80, 0x602: 0x306a4c,
    0x608: 0x306a78, 0x60e: 0x306a84, 0x616: 0x306a50, 0x61c: 0x306a58,
    0x622: 0x306a7c, 0x62d: 0x306a50, 0x633: 0x306a58, 0x639: 0x306a7c,
    0x647: 0x306ad8, 0x64d: 0x306ad0, 0x65d: 0x306ad4, 0x68c: 0x306a4c,
    0x697: 0x306a4c, 0x69c: 0x306a78, 0x6a7: 0x306a78, 0x6ae: 0x306a58,
    0x6b9: 0x306a58, 0x6be: 0x306a7c, 0x6c9: 0x306a7c, 0x6d0: 0x309144,
    0x6d6: 0x265fe0, 0x6ec: 0x265fe0, 0x705: 0x306a84, 0x726: 0x306a80,
    0x72b: 0x306a4c, 0x731: 0x306a78, 0x737: 0x306a50, 0x740: 0x306a58,
    0x74c: 0x306a80, 0x752: 0x306a7c, 0x75f: 0x306a4c, 0x765: 0x306a78,
    0x778: 0x306a50, 0x782: 0x306a58, 0x788: 0x306a7c, 0x797: 0x306a80,
    0x7a2: 0x306a80, 0x7b3: 0x306a50, 0x7c0: 0x306a80, 0x7cb: 0x306a80,
    0x7db: 0x306a50, 0x7e0: 0x306a8c, 0x7ea: 0x306aa4, 0x7f1: 0x306a9c,
    0x7f7: 0x306aa4, 0x7fc: 0x306ab8, 0x810: 0x306ab8, 0x81b: 0x306ab8,
    0x824: 0x306ab8, 0x830: 0x306b14, 0x835: 0x306ab8, 0x840: 0x306ab8,
    0x845: 0x306adc, 0x84c: 0x283ca0, 0x857: 0x309144, 0x85f: 0x306bb4,
    0x869: 0x265fe0, 0x870: 0x27fca0, 0x88d: 0x306a8c, 0x896: 0x306b00,
    0x89f: 0x306a70, 0x8c2: 0x306af4, 0x8de: 0x21e6e0, 0x8e7: 0x21e6e0,
    0x8ee: 0x21f360, 0x908: 0x306a8c, 0x914: 0x306a60, 0x922: 0x306a8c,
    0x928: 0x306a8c, 0x959: 0x260a60, 0x97f: 0x21e6e0, 0x986: 0x223e60,
    0x991: 0x227ce0, 0x9a6: 0x21e6e0, 0x9ad: 0x21f360, 0x9c9: 0x227ce0,
    0x9ee: 0x260a60, 0x9ff: 0x260a60, 0xa13: 0x306a88, 0xa19: 0x306ab8,
    0xa1e: 0x306b20, 0xa24: 0x306b20, 0xa2c: 0x306b20, 0xa33: 0x306b20,
    0xa4c: 0x253160, 0xa94: 0x306a88, 0xa9a: 0x306ab8, 0xa9f: 0x306b20,
    0xaa5: 0x306b20, 0xaad: 0x306b20, 0xab4: 0x306b20, 0xacd: 0x253160,
    0xb0e: 0x306a4c, 0xb16: 0x306a48, 0xb1b: 0x306a58, 0xb24: 0x306a8c,
    0xb29: 0x306a54, 0xb39: 0x306a60, 0xb47: 0x306aac, 0xb5b: 0x94003,
    0xb71: 0x306ae8, 0xb7a: 0x94029, 0xb8a: 0x306aac, 0xb90: 0x306a50,
    0xb99: 0x306a80, 0xb9e: 0x306b20, 0xba4: 0x306b20, 0xbac: 0x306b20,
    0xbb3: 0x306b20, 0xbcc: 0x253160, 0xbda: 0x306ae8, 0xbe3: 0x306bb0,
    0xbe9: 0x306b4c, 0xbf0: 0x306aac, 0xbf6: 0x306a50, 0xbff: 0x306a80,
    0xc04: 0x306b20, 0xc0a: 0x306b20, 0xc12: 0x306b20, 0xc19: 0x306b20,
    0xc32: 0x253160, 0xc3c: 0x306bb0, 0xc46: 0x306b74, 0xc50: 0x306ae8,
    0xc80: 0x306a78, 0xc86: 0x306a4c, 0xc8c: 0x306a58, 0xc93: 0x306a7c,
    0xc99: 0x306a60, 0xca0: 0x306a70, 0xca6: 0x306a4c, 0xcb2: 0x306a58,
    0xcbe: 0x306a60,
}
SLOPEVLIN_POINTERS = {2: 3173180, 8: 3173164, 16: 479297, 22: 3173036, 34: 3173032, 40: 3173028, 48: 3172936, 54: 3172948, 82: 3173152, 87: 3173152, 113: 2437472, 123: 3173028, 129: 3172936, 134: 3173028, 142: 3172948, 154: 3173032, 163: 3173040, 232: 3173040, 250: 3173164, 256: 3173180}
SCANSECTOR_PARTS = (
    ('scansector_asm_44bd6', 0x44bd6, 10),
    ('scansector_asm_44be3', 0x44be3, 6),
    ('scansector_asm_44bf0', 0x44bf0, 2),
    ('scansector_asm_44c4b', 0x44c4b, 5),
    ('scansector_asm_44c64', 0x44c64, 2),
    ('scansector_asm_44c6d', 0x44c6d, 6),
    ('scansector_asm_44c77', 0x44c77, 6),
    ('scansector_asm_44c81', 0x44c81, 6),
    ('scansector_asm_44c91', 0x44c91, 2),
    ('scansector_asm_44cb5', 0x44cb5, 2),
    ('scansector_asm_44cc9', 0x44cc9, 2),
    ('scansector_asm_44ce0', 0x44ce0, 12),
    ('scansector_asm_44d1d', 0x44d1d, 6),
    ('scansector_asm_44d9f', 0x44d9f, 5),
    ('scansector_asm_44ded', 0x44ded, 6),
    ('scansector_asm_44e02', 0x44e02, 6),
    ('scansector_asm_44e2a', 0x44e2a, 2),
    ('scansector_asm_44e4a', 0x44e4a, 2),
    ('scansector_asm_44e6e', 0x44e6e, 6),
    ('scansector_asm_44e76', 0x44e76, 2),
    ('scansector_asm_44e9b', 0x44e9b, 2),
    ('scansector_asm_44eac', 0x44eac, 2),
    ('scansector_asm_44ec2', 0x44ec2, 15),
    ('scansector_asm_44ee7', 0x44ee7, 19),
    ('scansector_asm_44f18', 0x44f18, 17),
    ('scansector_asm_44f3f', 0x44f3f, 15),
    ('scansector_asm_44f58', 0x44f58, 2),
    ('scansector_asm_44f5f', 0x44f5f, 6),
    ('scansector_asm_44f75', 0x44f75, 11),
    ('scansector_asm_44f82', 0x44f82, 6),
    ('scansector_asm_44f92', 0x44f92, 6),
    ('scansector_asm_44f9a', 0x44f9a, 6),
    ('scansector_asm_44fa2', 0x44fa2, 6),
    ('scansector_asm_44fb2', 0x44fb2, 4),
    ('scansector_asm_44fd4', 0x44fd4, 2),
    ('scansector_asm_44ff5', 0x44ff5, 2),
    ('scansector_asm_4500e', 0x4500e, 2),
    ('scansector_asm_4501c', 0x4501c, 6),
    ('scansector_asm_4503e', 0x4503e, 6),
    ('scansector_asm_4504b', 0x4504b, 2),
    ('scansector_asm_4504f', 0x4504f, 4),
    ('scansector_asm_45078', 0x45078, 6),
    ('scansector_asm_45088', 0x45088, 6),
    ('scansector_asm_45094', 0x45094, 6),
    ('scansector_asm_4509c', 0x4509c, 6),
    ('scansector_asm_450ae', 0x450ae, 4),
    ('scansector_asm_450d1', 0x450d1, 2),
    ('scansector_asm_450f2', 0x450f2, 2),
    ('scansector_asm_45108', 0x45108, 2),
    ('scansector_asm_45110', 0x45110, 6),
    ('scansector_asm_4512d', 0x4512d, 6),
    ('scansector_asm_45141', 0x45141, 4),
    ('scansector_asm_4516c', 0x4516c, 2),
    ('scansector_asm_4517a', 0x4517a, 2),
    ('scansector_asm_451df', 0x451df, 2),
    ('scansector_asm_451ef', 0x451ef, 2),
    ('scansector_asm_45227', 0x45227, 6),
    ('scansector_asm_4523a', 0x4523a, 2),
    ('scansector_asm_45261', 0x45261, 2),
    ('scansector_asm_45271', 0x45271, 2),
    ('scansector_asm_452b1', 0x452b1, 2),
    ('scansector_asm_452bb', 0x452bb, 2),
    ('scansector_asm_452d7', 0x452d7, 2),
    ('scansector_asm_452db', 0x452db, 2),
    ('scansector_asm_452fe', 0x452fe, 2),
    ('scansector_asm_45308', 0x45308, 11),
)
SCANSECTOR_POINTERS = {
    0x015: 0x3091d8, 0x030: 0x94029, 0x036: 0x26c6a0, 0x044: 0x217b50,
    0x04b: 0x309138, 0x052: 0x309138, 0x05e: 0x217b50, 0x06a: 0x30891e,
    0x071: 0x309138, 0x081: 0x2840a0, 0x092: 0x3091d9, 0x0b3: 0x307e84,
    0x0bf: 0x306ad0, 0x0d1: 0x306ad4, 0x0e4: 0x306ac8, 0x0eb: 0x306af8,
    0x0f7: 0x307e84, 0x103: 0x2f10a0, 0x117: 0x307e84, 0x126: 0x2f10be,
    0x12b: 0x307e84, 0x138: 0x279ca0, 0x163: 0x26cd20, 0x169: 0x94029,
    0x171: 0x26cd20, 0x177: 0x309132, 0x181: 0x309130, 0x194: 0x2fc3a0,
    0x19c: 0x2fc3a2, 0x1bc: 0x2b10a0, 0x1e0: 0x306ad0, 0x1f0: 0x2b10a0,
    0x1f6: 0x306ad4, 0x23c: 0x26cd20, 0x249: 0x94029, 0x2a5: 0x309138,
    0x2b1: 0x217b50, 0x2b8: 0x309138, 0x2d2: 0x2b1088, 0x2de: 0x306af8,
    0x2e4: 0x306ac8, 0x2fd: 0x306af8, 0x303: 0x306ac8, 0x336: 0x306af8,
    0x33c: 0x306ac8, 0x355: 0x306af8, 0x35b: 0x306ac8, 0x3d4: 0x306b08,
    0x3e2: 0x306b08, 0x3eb: 0x309130, 0x3f8: 0x245160, 0x405: 0x245160,
    0x40c: 0x309130, 0x415: 0x940b5, 0x41b: 0x245160, 0x426: 0x245160,
    0x42d: 0x309130, 0x434: 0x249160, 0x44f: 0x309130, 0x45c: 0x245160,
    0x483: 0x309130, 0x48a: 0x249160, 0x491: 0x309130, 0x49a: 0x249160,
    0x4d2: 0x306b08, 0x4de: 0x306b08, 0x4e7: 0x309130, 0x4f5: 0x243160,
    0x502: 0x243160, 0x509: 0x309130, 0x512: 0x940b5, 0x518: 0x243160,
    0x523: 0x243160, 0x52a: 0x309130, 0x542: 0x940b5, 0x549: 0x243160,
    0x575: 0x309130, 0x57c: 0x247160, 0x583: 0x309130, 0x58e: 0x247160,
    0x59a: 0x245160, 0x5a0: 0x243160, 0x5ad: 0x25bde0, 0x5b9: 0x242160,
    0x5c3: 0x24d160, 0x5cd: 0x24b160, 0x5d7: 0x251160, 0x5dd: 0x24f160,
    0x5e3: 0x309130, 0x5ea: 0x309130, 0x5f2: 0x258560, 0x605: 0x2b10a8,
    0x612: 0x309130, 0x626: 0x25855e, 0x62c: 0x309130, 0x66d: 0x242160,
    0x675: 0x258560, 0x680: 0x242160, 0x687: 0x2b10a8, 0x690: 0x243160,
    0x697: 0x245160, 0x6a0: 0x309132, 0x6b0: 0x258560, 0x6b9: 0x257560,
    0x6c1: 0x258560, 0x6c8: 0x309132, 0x6d7: 0x309130, 0x6ee: 0x257560,
    0x6fa: 0x258560, 0x715: 0x259560, 0x724: 0x309132, 0x72d: 0x309138,
}
PRESENT_REGIONS_POINTERS = {
    0x00c: 0x306b84, 0x019: 0x306b98, 0x023: 0x306b90, 0x028: 0x306b9c,
    0x032: 0x93ffd, 0x038: 0x306b94, 0x042: 0x307e90, 0x04d: 0x307e8c,
    0x069: 0x306b60, 0x07a: 0x93ff0, 0x08e: 0x26c5a0, 0x09a: 0x93ffd,
    0x0a9: 0x2713a0, 0x0bc: 0x2713a0, 0x0c4: 0x278020, 0x0fb: 0x306bb0,
    0x102: 0x26afe0, 0x147: 0x306bb0, 0x14e: 0x26afe0, 0x181: 0x26afe4,
    0x1a3: 0x306bb0, 0x1aa: 0x26afe0, 0x1dd: 0x26afdc, 0x200: 0x306bb0,
    0x207: 0x26afe0, 0x238: 0x2713a2, 0x271: 0x306bb0, 0x278: 0x26afe0,
    0x29e: 0x306bb0, 0x2a7: 0x26c5a0, 0x2ad: 0x93ff0, 0x2e8: 0x306bb4,
    0x313: 0x306bb0, 0x32c: 0x93ffe, 0x339: 0x93ff5, 0x33e: 0x93ffe,
    0x348: 0x306b5c, 0x358: 0x93ff5, 0x365: 0x93ffe, 0x36b: 0x306b5c,
    0x3af: 0x93ff0, 0x3fe: 0x93ff5, 0x403: 0x93ffe, 0x40d: 0x306b5c,
    0x41d: 0x93ff5, 0x42e: 0x93ffe, 0x439: 0x306b5c, 0x467: 0x93ff0,
    0x48c: 0x306bb4, 0x4b1: 0x93ffd, 0x4b7: 0x306b54, 0x4c4: 0x93ff9,
    0x4d0: 0x306b70, 0x4f0: 0x93ff9, 0x509: 0x26c4a0, 0x51a: 0x26c4a2,
}
DRAWROOMS_PARTS = (
    ('drawrooms_asm_44796', 0x44796, 3),
    ('drawrooms_asm_447f8', 0x447f8, 6),
    ('drawrooms_asm_44844', 0x44844, 6),
    ('drawrooms_asm_4485a', 0x4485a, 6),
    ('drawrooms_asm_4486b', 0x4486b, 6),
    ('drawrooms_asm_4487b', 0x4487b, 6),
    ('drawrooms_asm_448d6', 0x448d6, 6),
    ('drawrooms_asm_448e3', 0x448e3, 2),
    ('drawrooms_asm_448f0', 0x448f0, 6),
    ('drawrooms_asm_4490f', 0x4490f, 6),
    ('drawrooms_asm_4492b', 0x4492b, 2),
    ('drawrooms_asm_44932', 0x44932, 2),
    ('drawrooms_asm_4493f', 0x4493f, 6),
    ('drawrooms_asm_4495e', 0x4495e, 6),
    ('drawrooms_asm_4497b', 0x4497b, 2),
    ('drawrooms_asm_44993', 0x44993, 2),
    ('drawrooms_asm_449b4', 0x449b4, 7),
    ('drawrooms_asm_449db', 0x449db, 4),
    ('drawrooms_asm_449ef', 0x449ef, 8),
    ('drawrooms_asm_449f8', 0x449f8, 2),
    ('drawrooms_asm_44a18', 0x44a18, 60),
    ('drawrooms_asm_44a8c', 0x44a8c, 6),
    ('drawrooms_asm_44ab8', 0x44ab8, 6),
    ('drawrooms_asm_44ac6', 0x44ac6, 6),
    ('drawrooms_asm_44acf', 0x44acf, 5),
    ('drawrooms_asm_44adc', 0x44adc, 7),
    ('drawrooms_asm_44aed', 0x44aed, 2),
    ('drawrooms_asm_44af8', 0x44af8, 4),
    ('drawrooms_asm_44b04', 0x44b04, 2),
    ('drawrooms_asm_44b18', 0x44b18, 2),
    ('drawrooms_asm_44b1c', 0x44b1c, 2),
    ('drawrooms_asm_44b25', 0x44b25, 2),
    ('drawrooms_asm_44b30', 0x44b30, 4),
    ('drawrooms_asm_44b3c', 0x44b3c, 2),
    ('drawrooms_asm_44b52', 0x44b52, 2),
    ('drawrooms_asm_44b62', 0x44b62, 2),
    ('drawrooms_asm_44b6c', 0x44b6c, 2),
    ('drawrooms_asm_44b9d', 0x44b9d, 2),
    ('drawrooms_asm_44bd1', 0x44bd1, 5),
)
DRAWROOMS_POINTERS = {
    0x007: 0x94010, 0x00d: 0x306b98, 0x013: 0x306b9c, 0x01c: 0x306b90,
    0x022: 0x306b94, 0x02d: 0x306ad0, 0x033: 0x306ad4, 0x039: 0x306ad8,
    0x046: 0x306b00, 0x04c: 0x9400c, 0x053: 0x309148, 0x05e: 0x9400c,
    0x06a: 0x306af4, 0x074: 0x306b14, 0x079: 0x306ae4, 0x084: 0x306ae4,
    0x08a: 0x306af4, 0x08f: 0x306acc, 0x094: 0x306b14, 0x09f: 0x306b00,
    0x0a4: 0x306ba0, 0x0aa: 0x306afc, 0x0b6: 0x306b00, 0x0bb: 0x306aa0,
    0x0c0: 0x306ba8, 0x0cc: 0x306bac, 0x0d1: 0x306a9c, 0x0e1: 0x306a98,
    0x0ec: 0x306a94, 0x0f6: 0x30914a, 0x0fb: 0x307e88, 0x100: 0x3063c0,
    0x107: 0x309148, 0x119: 0x2b00a0, 0x11e: 0x306ac8, 0x124: 0x309148,
    0x130: 0x2b00a0, 0x135: 0x306af8, 0x13b: 0x94014, 0x148: 0x306b38,
    0x151: 0x306b40, 0x156: 0x306af8, 0x162: 0x306ad0, 0x168: 0x306b40,
    0x16f: 0x306ac8, 0x175: 0x306ad0, 0x181: 0x306ad4, 0x188: 0x306b24,
    0x18e: 0x306ad4, 0x198: 0x93ff0, 0x1a0: 0x306b40, 0x1a5: 0x306af8,
    0x1b1: 0x306ad0, 0x1b8: 0x306ac8, 0x1be: 0x306ad0, 0x1c4: 0x306b40,
    0x1d0: 0x306ad4, 0x1d8: 0x306b24, 0x1de: 0x306ad4, 0x1e8: 0x93ff0,
    0x1f2: 0x306b74, 0x1f8: 0x94004, 0x20d: 0x309154, 0x212: 0x26cd20,
    0x21f: 0x2713a0, 0x227: 0x306b9c, 0x22d: 0x940b5, 0x234: 0x306b94,
    0x23f: 0x278020, 0x24f: 0x21e6e0, 0x25d: 0x227ce0, 0x26b: 0x21e6e0,
    0x276: 0x940b1, 0x27c: 0x227ce0, 0x285: 0x25b560, 0x2ab: 0x81a31,
    0x2bf: 0x30914a, 0x2c5: 0x940b5, 0x2cb: 0x306ad4, 0x2d3: 0x309134,
    0x2da: 0x309130, 0x2e1: 0x309132, 0x2e8: 0x30914c, 0x2f2: 0x940b1,
    0x2f8: 0x30914e, 0x2fd: 0x306ad0, 0x303: 0x307e84, 0x30f: 0x30914a,
    0x31b: 0x309132, 0x32b: 0x309134, 0x33a: 0x25da60, 0x353: 0x25da60,
    0x36a: 0x25da60, 0x372: 0x25da60, 0x37c: 0x309132, 0x38a: 0x25da60,
    0x3a2: 0x25da60, 0x3aa: 0x25da60, 0x3b6: 0x309132, 0x3c7: 0x3091d8,
    0x3d2: 0x257560, 0x3de: 0x242160, 0x3e8: 0x242160, 0x3f4: 0x94029,
    0x3fa: 0x26c920, 0x401: 0x258560, 0x40c: 0x309132, 0x417: 0x309132,
    0x41f: 0x257560, 0x427: 0x259560, 0x42f: 0x257560, 0x437: 0x259560,
}
DRAWMASKWALL_PARTS = (
    ('drawmaskwall_', 0x4d193, 6),
    ('drawmaskwall_portal_upper_wallmost', 0x4d20b, 8),
    ('drawmaskwall_animation', 0x4d312, 2),
    ('drawmaskwall_visibility_exit', 0x4d34a, 2),
    ('drawmaskwall_visibility_product', 0x4d359, 6),
    ('drawmaskwall_scale_ceiling_entry', 0x4d3d9, 2),
    ('drawmaskwall_scale_floor_entry', 0x4d3ee, 2),
    ('drawmaskwall_occlusion', 0x4d451, 5),
    ('drawmaskwall_occlusion_left_exit', 0x4d46e, 6),
    ('drawmaskwall_occlusion_wallfront', 0x4d480, 6),
    ('drawmaskwall_occlusion_wallfront_exit', 0x4d491, 6),
    ('drawmaskwall_occlusion_intersection_select', 0x4d4c1, 8),
    ('drawmaskwall_occlusion_zero_dispatch', 0x4d4d8, 2),
    ('drawmaskwall_occlusion_upper_dispatch', 0x4d4e6, 6),
    ('drawmaskwall_occlusion_lower_dispatch', 0x4d4ef, 11),
    ('drawmaskwall_occlusion_zero_exit', 0x4d4fc, 6),
    ('drawmaskwall_occlusion_empty_exit', 0x4d504, 6),
    ('drawmaskwall_occlusion_left_coverage_exit', 0x4d515, 2),
    ('drawmaskwall_occlusion_right_coverage_exit', 0x4d51d, 6),
    ('drawmaskwall_occlusion_fill', 0x4d53a, 2),
    ('drawmaskwall_fill_odd_byte', 0x4d53f, 3),
    ('drawmaskwall_fill_short_words', 0x4d544, 14),
    ('drawmaskwall_fill_align_word', 0x4d553, 10),
    ('drawmaskwall_fill_dwords', 0x4d565, 2),
    ('drawmaskwall_fill_tail_word', 0x4d56a, 4),
    ('drawmaskwall_fill_tail_byte', 0x4d571, 8),
    ('drawmaskwall_occlusion_upper_merge_jump', 0x4d586, 2),
    ('drawmaskwall_occlusion_lower_entry', 0x4d5ac, 2),
    ('drawmaskwall_occlusion_lower_merge_jump', 0x4d5bb, 2),
    ('drawmaskwall_occlusion_advance', 0x4d5f0, 6),
    ('drawmaskwall_raster_select', 0x4d66b, 2),
    ('drawmaskwall_raster_opaque_exit', 0x4d694, 2),
    ('drawmaskwall_raster_translucent_check', 0x4d698, 2),
    ('drawmaskwall_raster_return', 0x4d6c5, 5),
)
DRAWMASKWALL_POINTERS = {
    0x010: 0x21b6e0, 0x018: 0x25bde0, 0x029: 0x242160, 0x030: 0x2fc3a0,
    0x03e: 0x2b10a0, 0x059: 0x2fc3a0, 0x08d: 0x21aa60, 0x097: 0x223e60,
    0x0ab: 0x245160, 0x0b7: 0x223e60, 0x0be: 0x21aa60, 0x0c7: 0x21aa60,
    0x0d3: 0x243160, 0x0e3: 0x2263e0, 0x0f4: 0x21f360, 0x105: 0x245160,
    0x111: 0x21f360, 0x118: 0x2263e0, 0x121: 0x2263e0, 0x129: 0x243160,
    0x13d: 0x306a84, 0x147: 0x309144, 0x158: 0x309144, 0x162: 0x306abc,
    0x16c: 0x306ac0, 0x173: 0x309144, 0x17a: 0x26d3a0, 0x185: 0x242160,
    0x197: 0x309144, 0x1a0: 0x306a88, 0x1a5: 0x306a9c, 0x1aa: 0x306ab8,
    0x1c2: 0x306ab8, 0x1cd: 0x306ab8, 0x1d7: 0x306adc, 0x1de: 0x309144,
    0x1e6: 0x265fe0, 0x1f0: 0x309146, 0x1f8: 0x274020, 0x1ff: 0x309146,
    0x206: 0x94031, 0x20f: 0x309146, 0x21b: 0x309146, 0x223: 0x309146,
    0x22a: 0x309146, 0x23a: 0x306a84, 0x23f: 0x306ab4, 0x24c: 0x306ad8,
    0x252: 0x306ab4, 0x262: 0x306ad8, 0x268: 0x306ab4, 0x275: 0x306a8c,
    0x27a: 0x306ac0, 0x280: 0x306a8c, 0x28b: 0x306a8c, 0x291: 0x306a85,
    0x29a: 0x306ab4, 0x2a0: 0x306a8c, 0x2aa: 0x306ab4, 0x2b0: 0x306a8c,
    0x2b5: 0x940b1, 0x2c6: 0x255560, 0x2d1: 0x243160, 0x2d7: 0x245160,
    0x2e3: 0x243160, 0x2e9: 0x245160, 0x306: 0x245160, 0x30c: 0x245160,
    0x322: 0x243160, 0x328: 0x243160, 0x33c: 0x25b5e0, 0x37e: 0x245160,
    0x386: 0x243160, 0x395: 0x2263e0, 0x3e9: 0x25a560, 0x3ef: 0x245160,
    0x3fd: 0x228960, 0x407: 0x21aa60, 0x410: 0x21aa60, 0x41e: 0x25a560,
    0x424: 0x245160, 0x432: 0x228960, 0x43c: 0x2263e0, 0x445: 0x2263e0,
    0x466: 0x30912a, 0x470: 0x94187, 0x476: 0x245160, 0x47e: 0x243160,
    0x488: 0x3063cc, 0x48f: 0x21aa60, 0x49a: 0x2263e0, 0x4a8: 0x309124,
    0x4b0: 0x242160, 0x4bb: 0x309128, 0x4c7: 0x309122, 0x4cd: 0x30912a,
    0x4d2: 0x306a84, 0x4db: 0x219150, 0x4e0: 0x2263e0, 0x4e5: 0x21aa60,
    0x4ea: 0x2218e0, 0x4f1: 0x243160, 0x4f8: 0x245160, 0x509: 0x306a85,
    0x51f: 0x243160, 0x526: 0x245160,
}
DRAWSPRITE_PARTS = (
    ('drawsprite_', 0x4d6ca, 6),
    ('drawsprite_animation_exit', 0x4d731, 2),
    ('drawsprite_width_exit', 0x4d75c, 6),
    ('drawsprite_height_exit', 0x4d76a, 6),
    ('drawsprite_owner_exit', 0x4d779, 6),
    ('drawsprite_x_repeat_exit', 0x4d787, 6),
    ('drawsprite_y_repeat_exit', 0x4d791, 6),
    ('drawsprite_orientation_branch', 0x4d849, 2),
    ('drawsprite_wall_branch', 0x4d855, 6),
    ('drawsprite_depth_branch', 0x4d865, 6),
    ('drawsprite_projection_divide', 0x4d87a, 2),
    ('drawsprite_aspect_product', 0x4d898, 6),
    ('drawsprite_width_product', 0x4d8c4, 6),
    ('drawsprite_height_product', 0x4d8ed, 6),
    ('drawsprite_width_branch', 0x4d910, 6),
    ('drawsprite_height_branch', 0x4d923, 6),
    ('drawsprite_center_branch', 0x4d941, 2),
    ('drawsprite_center_product', 0x4d947, 6),
    ('drawsprite_x_offset_product', 0x4d95c, 6),
    ('drawsprite_x_flip_branch', 0x4d965, 2),
    ('drawsprite_x_offset_exit', 0x4d96b, 2),
    ('drawsprite_vertical_z_product', 0x4d982, 6),
    ('drawsprite_vertical_y_product', 0x4d99f, 6),
    ('drawsprite_vertical_center_branch', 0x4d9c9, 2),
    ('drawsprite_vertical_odd_height_branch', 0x4d9e0, 2),
    ('drawsprite_vertical_center_product', 0x4d9ef, 6),
    ('drawsprite_vertical_row_branch', 0x4da29, 6),
    ('drawsprite_vertical_right_branch', 0x4da58, 2),
    ('drawsprite_vertical_column_branch', 0x4da69, 6),
    ('drawsprite_height_divide', 0x4da7f, 2),
    ('drawsprite_clip_ceiling_branch', 0x4da93, 2),
    ('drawsprite_clip_ceiling_product', 0x4daa9, 6),
    ('drawsprite_clip_ceiling_done', 0x4dab8, 2),
    ('drawsprite_clip_floor_branch', 0x4dace, 2),
    ('drawsprite_clip_floor_product', 0x4dae4, 6),
    ('drawsprite_clip_floor_done', 0x4daf3, 2),
    ('drawsprite_clip_rows_exit', 0x4db30, 6),
    ('drawsprite_texture_flip_branch', 0x4db44, 2),
    ('drawsprite_texture_left_divide', 0x4db59, 2),
    ('drawsprite_texture_left_join', 0x4db6e, 2),
    ('drawsprite_texture_right_divide', 0x4db83, 2),
    ('drawsprite_texture_product', 0x4dba4, 6),
    ('drawsprite_texture_clip_branch', 0x4dbc8, 2),
    ('drawsprite_clip_columns_loop', 0x4dc15, 2),
    ('drawsprite_occlusion_list_entry', 0x4dc21, 5),
    ('drawsprite_occlusion_first_exit', 0x4dc3e, 6),
    ('drawsprite_occlusion_last_exit', 0x4dc4e, 6),
    ('drawsprite_occlusion_depth_branch', 0x4dc5e, 2),
    ('drawsprite_occlusion_depth_exit', 0x4dc66, 6),
    ('drawsprite_occlusion_facing_branch', 0x4dc83, 2),
    ('drawsprite_occlusion_facing_last_exit', 0x4dc96, 6),
    ('drawsprite_occlusion_facing_first_exit', 0x4dca2, 6),
    ('drawsprite_occlusion_first_branch', 0x4dcbb, 2),
    ('drawsprite_occlusion_first_join', 0x4dcbf, 2),
    ('drawsprite_occlusion_last_branch', 0x4dcda, 2),
    ('drawsprite_occlusion_last_join', 0x4dcde, 2),
    ('drawsprite_clip_zero_dispatch', 0x4dcf3, 2),
    ('drawsprite_clip_upper_dispatch', 0x4dd05, 6),
    ('drawsprite_clip_lower_dispatch', 0x4dd0e, 11),
    ('drawsprite_clip_solid_exit', 0x4dd1b, 6),
    ('drawsprite_clip_empty_exit', 0x4dd27, 6),
    ('drawsprite_clip_partial_dispatch', 0x4dd31, 2),
    ('drawsprite_clip_hidden_exit', 0x4dd37, 6),
    ('drawsprite_clip_fill_size_branch', 0x4dd5b, 2),
    ('drawsprite_clip_fill_odd', 0x4dd60, 3),
    ('drawsprite_clip_fill_words', 0x4dd65, 14),
    ('drawsprite_clip_fill_align_word', 0x4dd74, 10),
    ('drawsprite_clip_fill_dwords', 0x4dd86, 2),
    ('drawsprite_clip_fill_tail_word', 0x4dd8b, 4),
    ('drawsprite_clip_fill_tail_byte', 0x4dd92, 8),
    ('drawsprite_occlusion_upper_entry', 0x4ddad, 2),
    ('drawsprite_occlusion_upper_branch', 0x4ddc6, 2),
    ('drawsprite_occlusion_upper_loop', 0x4ddd4, 4),
    ('drawsprite_occlusion_lower_entry', 0x4ddeb, 2),
    ('drawsprite_occlusion_lower_branch', 0x4de04, 2),
    ('drawsprite_occlusion_lower_loop', 0x4de12, 2),
    ('drawsprite_occlusion_next_branch', 0x4de1c, 8),
    ('drawsprite_last_column_visible_branch', 0x4de38, 2),
    ('drawsprite_visibility_scan_entry', 0x4de42, 2),
    ('drawsprite_visibility_scan_done', 0x4de54, 2),
    ('drawsprite_visibility_scan_loop', 0x4de59, 2),
    ('drawsprite_visibility_reject', 0x4de5f, 6),
    ('drawsprite_picking_state_branch', 0x4de6f, 2),
    ('drawsprite_picking_left_branch', 0x4de7c, 2),
    ('drawsprite_picking_right_branch', 0x4de82, 2),
    ('drawsprite_picking_upper_branch', 0x4de96, 2),
    ('drawsprite_picking_lower_branch', 0x4dea1, 2),
    ('drawsprite_raster_center_branch', 0x4def9, 2),
    ('drawsprite_raster_odd_branch', 0x4df13, 2),
    ('drawsprite_raster_picture_branch', 0x4df51, 2),
    ('drawsprite_raster_visibility_branch', 0x4df7f, 2),
    ('drawsprite_raster_visibility_product', 0x4df8e, 6),
    ('drawsprite_raster_exponent_branch', 0x4dfc8, 2),
    ('drawsprite_raster_scale_divide', 0x4dffd, 8),
    ('drawsprite_raster_flip_branch', 0x4e02b, 2),
    ('drawsprite_face_pair_count_branch', 0x4e07c, 2),
    ('drawsprite_face_odd_column_branch', 0x4e095, 8),
    ('drawsprite_face_depth_product', 0x4e0b1, 6),
    ('drawsprite_face_depth_store', 0x4e0bf, 2),
    ('drawsprite_face_translucency_branch', 0x4e0c6, 2),
    ('drawsprite_face_opaque_join', 0x4e0e9, 2),
    ('drawsprite_face_visibility_exit', 0x4e102, 6),
    ('drawsprite_face_exit', 0x4e12e, 5),
    ('drawsprite_wall_orientation_branch', 0x4e136, 6),
    ('drawsprite_wall_x_flip_branch', 0x4e145, 2),
    ('drawsprite_wall_y_flip_branch', 0x4e152, 2),
    ('drawsprite_wall_first_x_product', 0x4e1d5, 6),
    ('drawsprite_wall_last_x_product', 0x4e1e7, 6),
    ('drawsprite_wall_first_y_product', 0x4e205, 6),
    ('drawsprite_wall_last_y_product', 0x4e219, 6),
    ('drawsprite_wall_first_depth_product', 0x4e236, 15),
    ('drawsprite_wall_last_depth_product', 0x4e263, 15),
    ('drawsprite_wall_depth_branch', 0x4e278, 2),
    ('drawsprite_wall_depth_reject', 0x4e27c, 6),
    ('drawsprite_wall_first_side_product', 0x4e298, 15),
    ('drawsprite_wall_last_side_product', 0x4e2c3, 15),
    ('drawsprite_wall_cross_product', 0x4e32b, 11),
    ('drawsprite_wall_winding_branch', 0x4e338, 2),
    ('drawsprite_wall_one_sided_reject', 0x4e33f, 6),
    ('drawsprite_wall_left_edge_branch', 0x4e3a2, 2),
    ('drawsprite_wall_left_outside', 0x4e3aa, 6),
    ('drawsprite_wall_left_zero_depth', 0x4e3b2, 6),
    ('drawsprite_wall_left_project_divide', 0x4e3c4, 4),
    ('drawsprite_wall_left_round_branch', 0x4e3d7, 2),
    ('drawsprite_wall_left_clamp_branch', 0x4e3ef, 2),
    ('drawsprite_wall_left_join', 0x4e402, 2),
    ('drawsprite_wall_left_both_outside', 0x4e410, 6),
    ('drawsprite_wall_left_intersection_reject', 0x4e430, 6),
    ('drawsprite_wall_left_intersection_divide', 0x4e449, 4),
    ('drawsprite_wall_right_edge_branch', 0x4e463, 2),
    ('drawsprite_wall_right_outside', 0x4e46f, 6),
    ('drawsprite_wall_right_zero_depth', 0x4e477, 6),
    ('drawsprite_wall_right_project_divide', 0x4e489, 4),
    ('drawsprite_wall_right_round_branch', 0x4e49f, 2),
    ('drawsprite_wall_right_clamp_branch', 0x4e4b7, 2),
    ('drawsprite_wall_right_join', 0x4e4ca, 2),
    ('drawsprite_wall_right_opposite_outside', 0x4e4d6, 6),
    ('drawsprite_wall_right_intercept_reject', 0x4e4f9, 6),
    ('drawsprite_wall_right_intercept_divide', 0x4e50d, 4),
    ('drawsprite_wall_left_depth_reject', 0x4e527, 6),
    ('drawsprite_wall_right_depth_reject', 0x4e537, 6),
    ('drawsprite_wall_interval_reject', 0x4e548, 6),
    ('drawsprite_wall_interpolation_width_product', 0x4e556, 6),
    ('drawsprite_wall_interpolation_left_side_product', 0x4e56f, 6),
    ('drawsprite_wall_interpolation_first_delta_product', 0x4e588, 6),
    ('drawsprite_wall_interpolation_side_step_product', 0x4e5c5, 6),
    ('drawsprite_wall_interpolation_last_delta_product', 0x4e5e1, 6),
    ('drawsprite_wall_reciprocal_carry_mask', 0x4e60a, 2),
    ('drawsprite_wall_initial_column_product', 0x4e634, 6),
    ('drawsprite_wall_column_loop_entry', 0x4e650, 5),
    ('drawsprite_wall_column_carry_mask', 0x4e680, 2),
    ('drawsprite_wall_column_sample_product', 0x4e6ac, 6),
    ('drawsprite_wall_column_loop_branch', 0x4e701, 6),
    ('drawsprite_wall_first_clamp_branch', 0x4e716, 2),
    ('drawsprite_wall_last_clamp_branch', 0x4e733, 2),
    ('drawsprite_wall_mirror_branch', 0x4e75f, 2),
    ('drawsprite_wall_mirror_entry', 0x4e776, 2),
    ('drawsprite_wall_mirror_loop_branch', 0x4e78f, 2),
    ('drawsprite_wall_first_depth_divide', 0x4e7c8, 2),
    ('drawsprite_wall_last_depth_divide', 0x4e7e1, 2),
    ('drawsprite_wall_depth_step_divide', 0x4e7fb, 2),
    ('drawsprite_wall_origin_center_branch', 0x4e825, 2),
    ('drawsprite_wall_origin_odd_branch', 0x4e83f, 2),
    ('drawsprite_wall_tile_range_branch', 0x4e87d, 2),
    ('drawsprite_wall_sector_visibility_branch', 0x4e8ab, 2),
    ('drawsprite_wall_sector_visibility_product', 0x4e8ba, 6),
    ('drawsprite_wall_tile_exponent_branch', 0x4e8f4, 2),
    ('drawsprite_wall_vertical_scale_divide', 0x4e929, 8),
    ('drawsprite_wall_vertical_flip_branch', 0x4e957, 2),
    ('drawsprite_wall_ceiling_mode_branch', 0x4e98c, 2),
    ('drawsprite_wall_ceiling_clamp_branch', 0x4e99e, 2),
    ('drawsprite_wall_floor_mode_branch', 0x4e9b6, 2),
    ('drawsprite_wall_floor_clamp_branch', 0x4e9c4, 2),
    ('drawsprite_wall_depth_column_entry', 0x4ea04, 2),
    ('drawsprite_wall_depth_carry_mask', 0x4ea1b, 2),
    ('drawsprite_wall_depth_column_loop', 0x4ea62, 2),
    ('drawsprite_wall_occluder_entry', 0x4ea6e, 5),
    ('drawsprite_occluder_reject_first', 0x4ea8d, 6),
    ('drawsprite_occluder_reject_last', 0x4ea9f, 6),
    ('drawsprite_occluder_depth_reject', 0x4eae3, 6),
    ('drawsprite_occluder_max_le', 0x4eafe, 2),
    ('drawsprite_occluder_max_join', 0x4eb02, 2),
    ('drawsprite_occluder_geometry_gate', 0x4eb1a, 2),
    ('drawsprite_occluder_sentinel_jump', 0x4eb21, 5),
    ('drawsprite_occluder_straddle', 0x4ebbb, 2),
    ('drawsprite_occluder_clip_jump', 0x4ebbf, 5),
    ('drawsprite_cross_classify_segments', 0x4ec24, 2),
    ('drawsprite_cross_same_side_jump', 0x4ec2c, 5),
    ('drawsprite_cross_origin_class', 0x4ec54, 2),
    ('drawsprite_cross_wall_sector', 0x4ec5a, 7),
    ('drawsprite_cross_sector_jump', 0x4ec65, 11),
    ('drawsprite_cross_multiply_divide_x', 0x4ec90, 4),
    ('drawsprite_cross_multiply_divide_y', 0x4ecaa, 4),
    ('drawsprite_cross_project_depth', 0x4ecc8, 15),
    ('drawsprite_cross_projection_gate', 0x4ecdb, 2),
    ('drawsprite_cross_project_center', 0x4ecf1, 15),
    ('drawsprite_cross_divide_center', 0x4ed08, 4),
    ('drawsprite_cross_round_column', 0x4ed16, 2),
    ('drawsprite_cross_clip_select', 0x4ed1e, 2),
    ('drawsprite_cross_first_compare', 0x4ed24, 2),
    ('drawsprite_cross_first_join', 0x4ed2a, 2),
    ('drawsprite_cross_projection_join', 0x4ed3b, 2),
    ('drawsprite_rows_visibility_gate', 0x4ed44, 6),
    ('drawsprite_rows_mode_zero', 0x4ed7b, 2),
    ('drawsprite_rows_mode_upper', 0x4ed8d, 6),
    ('drawsprite_rows_mode_lower', 0x4ed96, 11),
    ('drawsprite_rows_solid_gate', 0x4eda3, 6),
    ('drawsprite_rows_empty_interval', 0x4edb3, 6),
    ('drawsprite_rows_partial_first', 0x4edbf, 2),
    ('drawsprite_rows_full_hidden', 0x4edc7, 6),
    ('drawsprite_rows_fill_split', 0x4edea, 2),
    ('drawsprite_rows_short_byte', 0x4edef, 3),
    ('drawsprite_rows_short_bulk', 0x4edf4, 14),
    ('drawsprite_rows_align_bulk', 0x4ee03, 10),
    ('drawsprite_rows_bulk_store', 0x4ee15, 2),
    ('drawsprite_rows_store_word', 0x4ee1a, 4),
    ('drawsprite_rows_store_byte', 0x4ee21, 8),
    ('drawsprite_rows_upper_start', 0x4ee3e, 2),
    ('drawsprite_rows_upper_gate', 0x4ee57, 2),
    ('drawsprite_rows_upper_loop', 0x4ee65, 4),
    ('drawsprite_rows_lower_start', 0x4ee82, 2),
    ('drawsprite_rows_lower_gate', 0x4ee9b, 2),
    ('drawsprite_rows_lower_loop', 0x4eea7, 2),
    ('drawsprite_pick_more_occluders', 0x4eeb3, 6),
    ('drawsprite_pick_inactive', 0x4eec3, 2),
    ('drawsprite_pick_outside_left', 0x4eed0, 2),
    ('drawsprite_pick_outside_right', 0x4eed8, 2),
    ('drawsprite_pick_above', 0x4eeec, 2),
    ('drawsprite_pick_below', 0x4eef7, 2),
    ('drawsprite_pick_translucent', 0x4ef2f, 2),
    ('drawsprite_pick_opaque_done', 0x4ef55, 5),
    ('drawsprite_pick_translucent_done', 0x4ef6a, 5),
    ('drawsprite_floor_orientation', 0x4ef72, 6),
    ('drawsprite_floor_one_sided', 0x4ef7b, 2),
    ('drawsprite_floor_wrong_side', 0x4efa1, 6),
    ('drawsprite_floor_x_flip', 0x4efb0, 2),
    ('drawsprite_floor_y_flip', 0x4efbd, 2),
    ('drawsprite_floor_rotate_depth', 0x4f01b, 15),
    ('drawsprite_floor_rotate_side', 0x4f042, 15),
    ('drawsprite_floor_pivot_depth_product', 0x4f0e5, 15),
    ('drawsprite_floor_pivot_side_product', 0x4f118, 15),
    ('drawsprite_floor_quad_width_depth', 0x4f15b, 6),
    ('drawsprite_floor_quad_width_side', 0x4f180, 6),
    ('drawsprite_floor_quad_height_depth', 0x4f19c, 6),
    ('drawsprite_floor_quad_height_side', 0x4f1b1, 6),
    ('drawsprite_floor_axis_height_product', 0x4f20a, 4),
    ('drawsprite_floor_axis_zero_height', 0x4f215, 6),
    ('drawsprite_floor_axis_flip', 0x4f231, 2),
    ('drawsprite_floor_axis_join', 0x4f243, 2),
    ('drawsprite_floor_axis_column_length', 0x4f2b7, 15),
    ('drawsprite_floor_axis_column_x_abs', 0x4f2ce, 2),
    ('drawsprite_floor_axis_column_x_guard', 0x4f2d7, 6),
    ('drawsprite_floor_axis_column_y_abs', 0x4f2e1, 2),
    ('drawsprite_floor_axis_column_y_guard', 0x4f2ea, 6),
    ('drawsprite_floor_axis_column_x_divide', 0x4f2fe, 2),
    ('drawsprite_floor_axis_column_y_divide', 0x4f30f, 2),
    ('drawsprite_floor_axis_row_length', 0x4f345, 15),
    ('drawsprite_floor_axis_row_x_abs', 0x4f35c, 2),
    ('drawsprite_floor_axis_row_x_guard', 0x4f365, 6),
    ('drawsprite_floor_axis_row_y_abs', 0x4f36f, 2),
    ('drawsprite_floor_axis_row_y_guard', 0x4f378, 6),
    ('drawsprite_floor_axis_row_x_divide', 0x4f38c, 2),
    ('drawsprite_floor_axis_row_y_divide', 0x4f39d, 2),
    ('drawsprite_floor_axis_winding_gate', 0x4f3ab, 2),
    ('drawsprite_floor_left_entry', 0x4f3fc, 5),
    ('drawsprite_floor_left_wrap', 0x4f409, 2),
    ('drawsprite_floor_left_vertex_gate', 0x4f425, 2),
    ('drawsprite_floor_left_cross_gate', 0x4f474, 6),
    ('drawsprite_floor_left_fraction_divide', 0x4f486, 2),
    ('drawsprite_floor_left_side_product', 0x4f4b7, 6),
    ('drawsprite_floor_left_height_product', 0x4f4f4, 6),
    ('drawsprite_floor_left_depth_product', 0x4f52c, 6),
    ('drawsprite_floor_left_next_edge', 0x4f54c, 6),
    ('drawsprite_floor_left_reject', 0x4f555, 6),
    ('drawsprite_floor_right_entry', 0x4f56d, 5),
    ('drawsprite_floor_right_wrap', 0x4f57a, 2),
    ('drawsprite_floor_right_vertex_gate', 0x4f596, 2),
    ('drawsprite_floor_right_cross_gate', 0x4f5e5, 6),
    ('drawsprite_floor_right_fraction_divide', 0x4f5f7, 2),
    ('drawsprite_floor_right_side_product', 0x4f628, 6),
    ('drawsprite_floor_right_height_product', 0x4f665, 6),
    ('drawsprite_floor_right_depth_product', 0x4f69d, 6),
    ('drawsprite_floor_right_next_edge', 0x4f6bd, 6),
    ('drawsprite_floor_right_reject', 0x4f6c6, 6),
    ('drawsprite_floor_top_entry', 0x4f6ee, 5),
    ('drawsprite_floor_top_wrap', 0x4f6fb, 2),
    ('drawsprite_floor_top_vertex_gate', 0x4f72a, 2),
    ('drawsprite_floor_top_cross_gate', 0x4f779, 6),
    ('drawsprite_floor_top_fraction_divide', 0x4f78b, 2),
    ('drawsprite_floor_top_side_product', 0x4f7bc, 6),
    ('drawsprite_floor_top_height_product', 0x4f7f9, 6),
    ('drawsprite_floor_top_depth_product', 0x4f831, 6),
    ('drawsprite_floor_top_next_edge', 0x4f851, 6),
    ('drawsprite_floor_top_reject', 0x4f85a, 6),
    ('drawsprite_floor_bottom_entry', 0x4f888, 5),
    ('drawsprite_floor_bottom_wrap', 0x4f895, 2),
    ('drawsprite_floor_bottom_vertex_gate', 0x4f8ca, 2),
    ('drawsprite_floor_bottom_cross_gate', 0x4f919, 6),
    ('drawsprite_floor_bottom_fraction_divide', 0x4f92b, 2),
    ('drawsprite_floor_bottom_side_product', 0x4f95c, 6),
    ('drawsprite_floor_bottom_height_product', 0x4f999, 6),
    ('drawsprite_floor_bottom_depth_product', 0x4f9d1, 6),
    ('drawsprite_floor_bottom_next_edge', 0x4f9f1, 6),
    ('drawsprite_floor_bottom_reject', 0x4f9fa, 6),
    ('drawsprite_floor_projection_entry', 0x4fa21, 5),
    ('drawsprite_floor_project_x_divide', 0x4fa40, 4),
    ('drawsprite_floor_project_y_divide', 0x4fa61, 4),
    ('drawsprite_floor_project_negative_x', 0x4fa7e, 2),
    ('drawsprite_floor_project_next_vertex', 0x4fb0f, 6),
    ('drawsprite_floor_upper_entry', 0x4fb19, 5),
    ('drawsprite_floor_upper_wrap_gate', 0x4fb26, 2),
    ('drawsprite_floor_upper_empty_edge', 0x4fb5a, 6),
    ('drawsprite_floor_upper_slope_divide', 0x4fb86, 2),
    ('drawsprite_floor_upper_scaled_start_product', 0x4fb99, 6),
    ('drawsprite_floor_upper_zero_run', 0x4fbc2, 2),
    ('drawsprite_floor_upper_alignment_gate', 0x4fbc6, 2),
    ('drawsprite_floor_upper_aligned_continue', 0x4fbd6, 2),
    ('drawsprite_floor_upper_pairs_gate', 0x4fbdb, 2),
    ('drawsprite_floor_upper_clear_low_bits', 0x4fbe6, 6),
    ('drawsprite_floor_upper_pairs_loop', 0x4fbf8, 2),
    ('drawsprite_floor_upper_tail_gate', 0x4fbfd, 2),
    ('drawsprite_floor_upper_next_edge', 0x4fc0e, 11),
    ('drawsprite_floor_lower_wrap_gate', 0x4fc21, 2),
    ('drawsprite_floor_lower_empty', 0x4fc54, 6),
    ('drawsprite_floor_lower_slope_divide', 0x4fc7c, 2),
    ('drawsprite_floor_lower_sample_product', 0x4fc8f, 6),
    ('drawsprite_floor_lower_zero_run', 0x4fcb1, 2),
    ('drawsprite_floor_lower_alignment', 0x4fcb5, 2),
    ('drawsprite_floor_lower_aligned_continue', 0x4fcc5, 2),
    ('drawsprite_floor_lower_pairs_gate', 0x4fcca, 2),
    ('drawsprite_floor_lower_clear_low_bits', 0x4fcd5, 6),
    ('drawsprite_floor_lower_pairs_loop', 0x4fce7, 2),
    ('drawsprite_floor_lower_tail_gate', 0x4fcec, 2),
    ('drawsprite_floor_lower_next_edge', 0x4fcfd, 6),
    ('drawsprite_floor_window_entry', 0x4fd37, 2),
    ('drawsprite_floor_window_loop_branch', 0x4fd8b, 2),
    ('drawsprite_floor_window_occlusion_entry', 0x4fd97, 5),
    ('drawsprite_floor_occlusion_reject_right', 0x4fdb4, 6),
    ('drawsprite_floor_occlusion_reject_left', 0x4fdc4, 6),
    ('drawsprite_floor_occlusion_near_depth', 0x4fdd4, 2),
    ('drawsprite_floor_occlusion_far_depth', 0x4fddc, 6),
    ('drawsprite_floor_occlusion_near_override', 0x4fe65, 2),
    ('drawsprite_floor_occlusion_far_override', 0x4fe6d, 2),
    ('drawsprite_floor_occlusion_side_gate', 0x4fe76, 8),
    ('drawsprite_floor_occlusion_sector_gate', 0x4fe9c, 6),
    ('drawsprite_floor_occlusion_first_bound', 0x4feb5, 2),
    ('drawsprite_floor_occlusion_first_join', 0x4feb9, 2),
    ('drawsprite_floor_occlusion_last_bound', 0x4fed4, 2),
    ('drawsprite_floor_occlusion_last_join', 0x4fed8, 2),
    ('drawsprite_floor_occlusion_solid_gate', 0x4feed, 2),
    ('drawsprite_floor_occlusion_upper_mode', 0x4feff, 6),
    ('drawsprite_floor_occlusion_lower_or_other_mode', 0x4ff08, 11),
    ('drawsprite_floor_occlusion_reject_solid_mode', 0x4ff15, 6),
    ('drawsprite_floor_occlusion_reject_solid_empty', 0x4ff21, 6),
    ('drawsprite_floor_occlusion_solid_partial_start', 0x4ff2b, 2),
    ('drawsprite_floor_occlusion_solid_fully_hidden', 0x4ff31, 6),
    ('drawsprite_floor_occlusion_fill_split', 0x4ff54, 2),
    ('drawsprite_floor_occlusion_fill_short_byte', 0x4ff59, 3),
    ('drawsprite_floor_occlusion_fill_short_bulk', 0x4ff5e, 14),
    ('drawsprite_floor_occlusion_fill_align_bulk', 0x4ff6d, 10),
    ('drawsprite_floor_occlusion_fill_store_dword', 0x4ff7f, 2),
    ('drawsprite_floor_occlusion_fill_store_word', 0x4ff84, 4),
    ('drawsprite_floor_occlusion_fill_store_byte', 0x4ff8b, 8),
    ('drawsprite_floor_occlusion_upper_entry', 0x4ffa8, 2),
    ('drawsprite_floor_occlusion_upper_gate', 0x4ffc1, 2),
    ('drawsprite_floor_occlusion_upper_loop', 0x4ffcf, 4),
    ('drawsprite_floor_occlusion_lower_entry', 0x4ffec, 2),
    ('drawsprite_floor_occlusion_lower_gate', 0x50005, 2),
    ('drawsprite_floor_occlusion_lower_loop', 0x50011, 2),
    ('drawsprite_floor_occlusion_next_record', 0x5001d, 6),
    ('drawsprite_floor_pick_gate', 0x5002d, 2),
    ('drawsprite_floor_pick_left_gate', 0x5003a, 2),
    ('drawsprite_floor_pick_right_gate', 0x50040, 2),
    ('drawsprite_floor_pick_upper_gate', 0x50054, 2),
    ('drawsprite_floor_pick_lower_gate', 0x5005f, 2),
    ('drawsprite_floor_material_picture_gate', 0x500af, 2),
    ('drawsprite_floor_material_cache_gate', 0x500c9, 2),
    ('drawsprite_floor_sector_visibility_gate', 0x5012e, 2),
    ('drawsprite_floor_sector_visibility_product', 0x5013d, 6),
    ('drawsprite_floor_material_width_gate', 0x50170, 2),
    ('drawsprite_floor_material_column_x_product', 0x5017e, 5),
    ('drawsprite_floor_material_column_y_product', 0x5018d, 5),
    ('drawsprite_floor_material_column_origin_product', 0x501b7, 15),
    ('drawsprite_floor_material_row_origin_product', 0x501e2, 15),
    ('drawsprite_floor_material_blend_gate', 0x5023e, 2),
    ('drawsprite_floor_material_raster_join', 0x5024b, 2),
    ('drawsprite_raster', 0x5026c, 5),
)
DRAWSPRITE_POINTERS = {
    0x012: 0x2f10a0, 0x021: 0x21c6e0, 0x028: 0x21d6e0, 0x059: 0x26d3a0,
    0x08d: 0x272020, 0x09b: 0x274020, 0x0e0: 0x2fc3a0, 0x106: 0x306adc,
    0x113: 0x306a88, 0x13a: 0x26d3a0, 0x14a: 0x26d3a0, 0x1a2: 0x306b00,
    0x1bf: 0x306bac, 0x1da: 0x272020, 0x1e6: 0x274020, 0x236: 0x272020,
    0x2ad: 0x306ad8, 0x2de: 0x306ae4, 0x384: 0x940b5, 0x3d4: 0x306ad8,
    0x3e7: 0x306ae4, 0x40f: 0x306ad8, 0x422: 0x306ae4, 0x4fa: 0x306b94,
    0x501: 0x306b9c, 0x50b: 0x2713a0, 0x511: 0x306b94, 0x522: 0x21aa60,
    0x527: 0x306b9c, 0x531: 0x278020, 0x545: 0x2263de, 0x54e: 0x940b1,
    0x55f: 0x255560, 0x570: 0x245160, 0x580: 0x243160, 0x590: 0x249160,
    0x598: 0x247160, 0x5ae: 0x242160, 0x5c8: 0x249160, 0x5d4: 0x247160,
    0x5eb: 0x245160, 0x60a: 0x243160, 0x61e: 0x25b5e0, 0x68a: 0x2263e0,
    0x6d3: 0x25a560, 0x6d9: 0x245160, 0x6f1: 0x228960, 0x6f8: 0x21aa60,
    0x701: 0x21aa60, 0x711: 0x25a560, 0x717: 0x245160, 0x72f: 0x228960,
    0x736: 0x2263e0, 0x73f: 0x2263e0, 0x762: 0x21aa60, 0x76a: 0x2263e0,
    0x77e: 0x21aa60, 0x786: 0x2263e0, 0x79e: 0x30912a, 0x7ac: 0x94187,
    0x7bf: 0x3063cc, 0x7c6: 0x21aa60, 0x7d1: 0x2263e0, 0x7ec: 0x309124,
    0x7f3: 0x309122, 0x801: 0x30912a, 0x807: 0x309128, 0x873: 0x306a84,
    0x879: 0x309144, 0x88d: 0x309144, 0x892: 0x306a9c, 0x899: 0x306ab8,
    0x8a6: 0x306abc, 0x8ac: 0x306ac0, 0x8c0: 0x306ab8, 0x8cb: 0x306ab8,
    0x8d2: 0x309144, 0x8da: 0x265fe0, 0x8e4: 0x309146, 0x8ec: 0x274020,
    0x8f3: 0x309146, 0x8fa: 0x94031, 0x903: 0x309146, 0x90f: 0x309146,
    0x917: 0x309146, 0x942: 0x306ab4, 0x947: 0x306ad8, 0x954: 0x306a8c,
    0x966: 0x306ad8, 0x976: 0x306ab4, 0x97b: 0x306a8c, 0x99b: 0x219150,
    0x9de: 0x306b14, 0x9e3: 0x2218e0, 0x9ff: 0x219150, 0xa04: 0x2263e0,
    0xa09: 0x21aa60, 0xa0e: 0x2218e0, 0xa31: 0x3091d8, 0xa5a: 0x94029,
    0xa60: 0x26cfa0, 0xaa1: 0x272020, 0xab3: 0x274020, 0xad6: 0x2b00a0,
    0xaec: 0x2b00a0, 0xafb: 0x306ad0, 0xb25: 0x306ad4, 0xb57: 0x306af8,
    0xb5d: 0x306ac8, 0xb81: 0x306af8, 0xb87: 0x306ac8, 0xbc2: 0x306af8,
    0xbc8: 0x306ac8, 0xbe3: 0x306af8, 0xbe9: 0x306ac8, 0xc1b: 0x306ad0,
    0xc26: 0x306ad4, 0xc33: 0x306ad0, 0xc42: 0x306ad4, 0xcf4: 0x306b08,
    0xd00: 0x306b08, 0xd07: 0x24715c, 0xd14: 0x24715c, 0xd19: 0x24715c,
    0xd1f: 0x940b5, 0xd2b: 0x24715c, 0xd34: 0x24b15c, 0xd5c: 0x24715c,
    0xd8b: 0x24b15c, 0xdb9: 0x306b08, 0xdc5: 0x306b08, 0xdcf: 0x24515c,
    0xddc: 0x24515c, 0xde1: 0x24515c, 0xde7: 0x940b5, 0xdf3: 0x24515c,
    0xdfc: 0x24915c, 0xe13: 0x940b5, 0xe1d: 0x24515c, 0xe4f: 0x24915c,
    0xe55: 0x24b15c, 0xe65: 0x24915c, 0xe74: 0x24715c, 0xe7a: 0x24515c,
    0xe94: 0x940b5, 0xead: 0x306b08, 0xeb4: 0x24715c, 0xeee: 0x940b5,
    0xf03: 0x306b08, 0xf0a: 0x24715c, 0xf20: 0x24515c, 0xf2e: 0x306b20,
    0xf34: 0x306b20, 0xf3c: 0x306b20, 0xf43: 0x306b20, 0xf5c: 0x253160,
    0xf75: 0x24715c, 0xf82: 0x219150, 0xfa4: 0x306b20, 0xfaa: 0x306b20,
    0xfb2: 0x306b20, 0xfb9: 0x306b20, 0xfd2: 0x253160, 0xff3: 0x219150,
    0x100a: 0x219148, 0x1019: 0x219144, 0x102f: 0x21913c, 0x103e: 0x24715c,
    0x1047: 0x219150, 0x1052: 0x219150, 0x1058: 0x24515c, 0x1065: 0x219150,
    0x1070: 0x219150, 0x109d: 0x24715c, 0x10a4: 0x24515c, 0x10b5: 0x219150,
    0x10bf: 0x21914c, 0x10cc: 0x24f15c, 0x10d5: 0x25315c, 0x10de: 0x24d15c,
    0x10e8: 0x24b15c, 0x10ed: 0x25115c, 0x10f2: 0x306b00, 0x1102: 0x24915c,
    0x110b: 0x306b00, 0x111b: 0x24515c, 0x1121: 0x24715c, 0x119f: 0x306a84,
    0x11a5: 0x309144, 0x11b9: 0x309144, 0x11be: 0x306a9c, 0x11c5: 0x306ab8,
    0x11d2: 0x306abc, 0x11d8: 0x306ac0, 0x11ec: 0x306ab8, 0x11f7: 0x306ab8,
    0x11fe: 0x309144, 0x1206: 0x265fe0, 0x1210: 0x309146, 0x1218: 0x274020,
    0x121f: 0x309146, 0x1226: 0x94031, 0x122f: 0x309146, 0x123b: 0x309146,
    0x1243: 0x309146, 0x126e: 0x306ab4, 0x1273: 0x306ad8, 0x1280: 0x306a8c,
    0x1294: 0x306ab4, 0x1299: 0x306ad8, 0x129f: 0x306ab4, 0x12ac: 0x306a8c,
    0x1303: 0x306ad8, 0x130f: 0x21aa60, 0x131a: 0x306ad8, 0x1321: 0x2263e0,
    0x1332: 0x24715c, 0x133f: 0x306b20, 0x1345: 0x306b20, 0x134d: 0x306b20,
    0x1354: 0x306b20, 0x136d: 0x253160, 0x1386: 0x2218e0, 0x1394: 0x24515c,
    0x139b: 0x940b1, 0x13ac: 0x255560, 0x13b9: 0x24515c, 0x13bf: 0x245160,
    0x13cb: 0x24715c, 0x13d1: 0x243160, 0x13dd: 0x245160, 0x13e7: 0x243160,
    0x13ed: 0x247160, 0x13f7: 0x249160, 0x1407: 0x24b15c, 0x140d: 0x24915c,
    0x1428: 0x249160, 0x142e: 0x247160, 0x143e: 0x24b15c, 0x1444: 0x24915c,
    0x1464: 0x242160, 0x146d: 0x2b10a0, 0x1474: 0x2b10a8, 0x147e: 0x2b10a4,
    0x148b: 0x2b10a0, 0x1499: 0x2b10a4, 0x1593: 0x2b10ac, 0x15a8: 0x306ad0,
    0x15cc: 0x306ad4, 0x15ea: 0x306af8, 0x15f2: 0x306ac8, 0x1619: 0x306af8,
    0x1621: 0x306ac8, 0x1638: 0x306b08, 0x1644: 0x306b08, 0x1686: 0x24715c,
    0x1698: 0x24515c, 0x16aa: 0x25b5e0, 0x16f1: 0x24715c, 0x16f9: 0x24515c,
    0x1717: 0x2263e0, 0x1762: 0x25a560, 0x1768: 0x245160, 0x1782: 0x228960,
    0x1789: 0x21aa60, 0x1792: 0x21aa60, 0x17a2: 0x25a560, 0x17a8: 0x245160,
    0x17c6: 0x228960, 0x17cd: 0x2263e0, 0x17d6: 0x2263e0, 0x17f2: 0x30912a,
    0x17fc: 0x94187, 0x1802: 0x24715c, 0x180a: 0x24515c, 0x1815: 0x3063cc,
    0x181c: 0x21aa60, 0x1827: 0x2263e0, 0x1838: 0x309124, 0x184a: 0x309128,
    0x1856: 0x30912a, 0x185c: 0x309122, 0x1868: 0x219150, 0x186d: 0x2263e0,
    0x1872: 0x21aa60, 0x1877: 0x2218e0, 0x187d: 0x24515c, 0x1882: 0x24715c,
    0x1892: 0x24515c, 0x1897: 0x24715c, 0x18b8: 0x306ad8, 0x190c: 0x272020,
    0x1914: 0x274020, 0x191a: 0x306ad0, 0x192b: 0x306ad4, 0x1940: 0x306af8,
    0x1949: 0x306ac8, 0x1966: 0x306af8, 0x196b: 0x219130, 0x1972: 0x306ac8,
    0x198c: 0x2190b0, 0x1997: 0x309148, 0x19bc: 0x2b00a0, 0x19cb: 0x2b00a0,
    0x1a37: 0x219130, 0x1a4a: 0x219130, 0x1a5f: 0x2190b0, 0x1a6b: 0x2190b0,
    0x1a99: 0x219130, 0x1aa8: 0x219134, 0x1abe: 0x2190b0, 0x1ac7: 0x2190b4,
    0x1af0: 0x219134, 0x1af9: 0x219138, 0x1afe: 0x2190b4, 0x1b05: 0x2190b8,
    0x1b0a: 0x219130, 0x1b11: 0x21913c, 0x1b16: 0x2190b0, 0x1b22: 0x2190bc,
    0x1b28: 0x306ad8, 0x1b31: 0x307e7c, 0x1b45: 0x219110, 0x1b56: 0x219114,
    0x1b5b: 0x219118, 0x1b60: 0x21911c, 0x1b90: 0x2190b0, 0x1b98: 0x306abc,
    0x1b9e: 0x219130, 0x1ba6: 0x306ac0, 0x1bac: 0x219110, 0x1bb4: 0x306a8c,
    0x1bc5: 0x219130, 0x1bcc: 0x219130, 0x1bd2: 0x2190b0, 0x1bdb: 0x2190b0,
    0x1c37: 0x306a80, 0x1c4f: 0x306a4c, 0x1c56: 0x2190b0, 0x1c5d: 0x219130,
    0x1c63: 0x219130, 0x1c69: 0x2190b0, 0x1cc5: 0x306a50, 0x1cd6: 0x306a58,
    0x1cdc: 0x219110, 0x1ce4: 0x2190b4, 0x1ced: 0x2190bc, 0x1cf2: 0x2190b4,
    0x1cfb: 0x2190bc, 0x1d00: 0x219134, 0x1d09: 0x21913c, 0x1d0e: 0x219134,
    0x1d17: 0x21913c, 0x1d22: 0x2190b0, 0x1d28: 0x219130, 0x1d4e: 0x2190b0,
    0x1d55: 0x219130, 0x1d79: 0x2190b0, 0x1d7f: 0x219050, 0x1d89: 0x219110,
    0x1d8f: 0x219070, 0x1d99: 0x219130, 0x1da0: 0x219090, 0x1dd7: 0x2190b0,
    0x1de1: 0x2190b0, 0x1df9: 0x2190b0, 0x1e06: 0x219050, 0x1e18: 0x219110,
    0x1e1e: 0x219110, 0x1e36: 0x219110, 0x1e42: 0x219070, 0x1e50: 0x219130,
    0x1e56: 0x219130, 0x1e6e: 0x219130, 0x1e7b: 0x219090, 0x1e93: 0x219050,
    0x1e99: 0x219090, 0x1ebf: 0x219050, 0x1ec6: 0x219090, 0x1eea: 0x219050,
    0x1ef0: 0x2190b0, 0x1efa: 0x219070, 0x1f00: 0x219110, 0x1f0a: 0x219090,
    0x1f11: 0x219130, 0x1f48: 0x219050, 0x1f52: 0x219050, 0x1f6a: 0x219050,
    0x1f77: 0x2190b0, 0x1f89: 0x219070, 0x1f8f: 0x219070, 0x1fa7: 0x219070,
    0x1fb3: 0x219110, 0x1fc1: 0x219090, 0x1fc7: 0x219090, 0x1fdf: 0x219090,
    0x1fec: 0x219130, 0x2003: 0x219110, 0x2009: 0x306b08, 0x2012: 0x306ae4,
    0x2017: 0x219130, 0x203f: 0x306b08, 0x2046: 0x219110, 0x2050: 0x219130,
    0x2057: 0x306ae4, 0x207e: 0x2190b0, 0x2084: 0x219050, 0x208e: 0x219110,
    0x2094: 0x219070, 0x209e: 0x219130, 0x20a5: 0x219090, 0x20dc: 0x2190b0,
    0x20e6: 0x2190b0, 0x20fe: 0x2190b0, 0x210b: 0x219050, 0x211d: 0x219110,
    0x2123: 0x219110, 0x213b: 0x219110, 0x2147: 0x219070, 0x2155: 0x219130,
    0x215b: 0x219130, 0x2173: 0x219130, 0x2180: 0x219090, 0x2197: 0x306ae4,
    0x219d: 0x306af4, 0x21a3: 0x219090, 0x21ac: 0x306b08, 0x21b1: 0x219070,
    0x21d4: 0x306ae4, 0x21dc: 0x306af4, 0x21e9: 0x219090, 0x21f0: 0x219070,
    0x21f7: 0x306b08, 0x221e: 0x219050, 0x2224: 0x2190b0, 0x222e: 0x219070,
    0x2234: 0x219110, 0x223e: 0x219090, 0x2245: 0x219130, 0x227c: 0x219050,
    0x2286: 0x219050, 0x229e: 0x219050, 0x22ab: 0x2190b0, 0x22bd: 0x219070,
    0x22c3: 0x219070, 0x22db: 0x219070, 0x22e7: 0x219110, 0x22f5: 0x219090,
    0x22fb: 0x219090, 0x2313: 0x219090, 0x2320: 0x219130, 0x2360: 0x940b5,
    0x236c: 0x219130, 0x2372: 0x2190b0, 0x237c: 0x940b5, 0x2387: 0x219130,
    0x238d: 0x2190d0, 0x2393: 0x219110, 0x239d: 0x306ae4, 0x23a8: 0x2190d0,
    0x23ae: 0x2190f0, 0x23ba: 0x2190d0, 0x23c2: 0x940b5, 0x23ce: 0x2190d0,
    0x23d6: 0x2190d0, 0x23e1: 0x2190f0, 0x23ec: 0x2190f0, 0x23f4: 0x306af4,
    0x2400: 0x2190f0, 0x2408: 0x2190f0, 0x2417: 0x2190d0, 0x2432: 0x2190d0,
    0x246e: 0x2190d0, 0x2474: 0x2190d0, 0x2498: 0x2190d0, 0x249e: 0x2190d0,
    0x24a4: 0x2190f0, 0x24ac: 0x2190f0, 0x24c4: 0x2190d0, 0x24d7: 0x2190f0,
    0x24ea: 0x21aa60, 0x2569: 0x2190d0, 0x256f: 0x2190d0, 0x2592: 0x2190d0,
    0x2598: 0x2190d0, 0x259e: 0x2190f0, 0x25a6: 0x2190f0, 0x25ba: 0x2190d0,
    0x25cd: 0x2190f0, 0x25dd: 0x2263e0, 0x2654: 0x306b94, 0x265d: 0x306b94,
    0x2670: 0x306b9c, 0x267a: 0x2713a0, 0x2682: 0x21aa60, 0x2690: 0x306b9c,
    0x269a: 0x21aa60, 0x26a2: 0x278020, 0x26aa: 0x2263e0, 0x26bb: 0x2263de,
    0x26c4: 0x940b1, 0x26d5: 0x255560, 0x26e6: 0x245160, 0x26f6: 0x243160,
    0x2706: 0x249160, 0x270e: 0x247160, 0x2720: 0x242160, 0x2729: 0x2b10a0,
    0x2733: 0x2b10a4, 0x273a: 0x2b10a8, 0x2747: 0x2b10a0, 0x2751: 0x2b10a4,
    0x2797: 0x249160, 0x279f: 0x247160, 0x27bc: 0x242160, 0x27ce: 0x2b10ac,
    0x27e5: 0x245160, 0x2804: 0x243160, 0x2818: 0x25b5e0, 0x2883: 0x2263e0,
    0x28cc: 0x25a560, 0x28d2: 0x245160, 0x28ec: 0x228960, 0x28f3: 0x21aa60,
    0x28fc: 0x21aa60, 0x290c: 0x25a560, 0x2912: 0x245160, 0x2930: 0x228960,
    0x2937: 0x2263e0, 0x2940: 0x2263e0, 0x295c: 0x30912a, 0x296a: 0x94187,
    0x297d: 0x3063cc, 0x2984: 0x21aa60, 0x298f: 0x2263e0, 0x29aa: 0x309124,
    0x29b1: 0x309122, 0x29bf: 0x30912a, 0x29c5: 0x309128, 0x29ce: 0x306a84,
    0x29db: 0x309144, 0x29ec: 0x309144, 0x29f3: 0x309144, 0x29fa: 0x27fca0,
    0x2a0a: 0x309144, 0x2a13: 0x278ca0, 0x2a1c: 0x278ca0, 0x2a29: 0x26cda0,
    0x2a2f: 0x94029, 0x2a37: 0x26cda0, 0x2a3e: 0x309144, 0x2a45: 0x27fca0,
    0x2a4a: 0x306a90, 0x2a4f: 0x306a98, 0x2a54: 0x306ab8, 0x2a6f: 0x306ab8,
    0x2a7a: 0x306ab8, 0x2a81: 0x309144, 0x2a88: 0x265fe0, 0x2aa2: 0x94031,
    0x2aae: 0x306a80, 0x2aba: 0x306a80, 0x2abf: 0x306a4c, 0x2ac9: 0x306a4c,
    0x2ace: 0x306abc, 0x2ad4: 0x306ac0, 0x2ada: 0x306a4c, 0x2ae9: 0x306a80,
    0x2afd: 0x306abc, 0x2b08: 0x306a50, 0x2b0e: 0x306abc, 0x2b14: 0x306a58,
    0x2b29: 0x306a4c, 0x2b2e: 0x306ac0, 0x2b35: 0x306a80, 0x2b3e: 0x306b08,
    0x2b47: 0x306a58, 0x2b4c: 0x306a50, 0x2b52: 0x306a80, 0x2b58: 0x306b08,
    0x2b64: 0x306a50, 0x2b6e: 0x306ac0,
}
DRAWMASKS_POINTERS = {
    0x00b: 0x94004, 0x01e: 0x307e84, 0x031: 0x306ad0, 0x037: 0x2f10a0,
    0x03f: 0x306ad4, 0x049: 0x2f10a4, 0x04f: 0x306ac8, 0x057: 0x306af8,
    0x093: 0x306af8, 0x099: 0x306ac8, 0x0b0: 0x940b5, 0x0c5: 0x21c6e0,
    0x0ce: 0x2f10ac, 0x0dd: 0x307e84, 0x0e8: 0x307e84, 0x0f4: 0x2f10a0,
    0x101: 0x2f10a0, 0x115: 0x307e84, 0x11c: 0x21c6e0, 0x123: 0x21d6e0,
    0x129: 0x21c6e0, 0x12f: 0x21d6e0, 0x13f: 0x21d6e0, 0x154: 0x307e84,
    0x159: 0x2fc048, 0x187: 0x21d6e0, 0x18e: 0x21d6e0, 0x1a1: 0x2f10a0,
    0x1a7: 0x2f10a0, 0x1dd: 0x306ad8, 0x238: 0x306ad8, 0x249: 0x306ad8,
    0x2d0: 0x21c6e0, 0x2d7: 0x21c6e0, 0x2de: 0x21c6e0, 0x2e5: 0x21d6e0,
    0x2ec: 0x21c6e0, 0x2f3: 0x21d6e0, 0x2fa: 0x21d6e0, 0x303: 0x21d6e0,
    0x318: 0x307e84, 0x33f: 0x307e84, 0x34d: 0x30914c, 0x35b: 0x307e84,
    0x36a: 0x21b6de, 0x372: 0x242160, 0x377: 0x2f10a0, 0x386: 0x307e84,
    0x38f: 0x307e84, 0x3a0: 0x307e84, 0x3bc: 0x21c6e0, 0x3c8: 0x245160,
    0x3d0: 0x243160, 0x3de: 0x2f10a0, 0x3e6: 0x242160, 0x40d: 0x2f10be,
    0x439: 0x2f10be, 0x452: 0x2f10a0, 0x45f: 0x2f10a0, 0x477: 0x21c6e0,
    0x47e: 0x21d6e0, 0x485: 0x21c6e0, 0x48c: 0x21d6e0, 0x49e: 0x307e84,
    0x4b0: 0x307e84, 0x4b6: 0x30914c, 0x4bd: 0x30914c, 0x4ce: 0x307e84,
    0x4da: 0x307e84, 0x4e8: 0x30914c, 0x4fe: 0x30914c,
}
SCREENCAPTURE_POINTERS = {
    0x011: 0x940d3, 0x036: 0x940d3, 0x05b: 0x940d3, 0x076: 0x940d3,
    0x0a9: 0x940ba, 0x0b8: 0x307e90, 0x0bf: 0x940dd, 0x0c4: 0x307e90,
    0x0d2: 0x940de, 0x0d7: 0x307e8c, 0x0de: 0x940df, 0x0e3: 0x307e8c,
    0x0f1: 0x940e0, 0x0f6: 0x307e90, 0x0fb: 0x940e1, 0x100: 0x307e90,
    0x10d: 0x940e2, 0x112: 0x307e8c, 0x117: 0x940e3, 0x11c: 0x307e8c,
    0x129: 0x940e4, 0x12e: 0x940e1, 0x133: 0x94117, 0x138: 0x940e2,
    0x13d: 0x94118, 0x145: 0x940dd, 0x14b: 0x940ba, 0x152: 0x940df,
    0x157: 0x940ba, 0x163: 0x940de, 0x16f: 0x940e0, 0x174: 0x940ba,
    0x17a: 0x940e1, 0x17f: 0x940e3, 0x184: 0x940ba, 0x18a: 0x940e2,
    0x193: 0x94117, 0x19e: 0x94118, 0x1a3: 0x940e4, 0x1ad: 0x940d5,
    0x1bc: 0x940ba, 0x1ca: 0x94003, 0x1d3: 0x306b4c, 0x1db: 0x306b74,
    0x1e1: 0x307e90, 0x1e6: 0x307e90, 0x1ec: 0x307e8c, 0x220: 0x940ba,
    0x233: 0x94003, 0x2a6: 0x940ba, 0x2b8: 0x94003, 0x32d: 0x940ba,
    0x33f: 0x94003, 0x396: 0x25da5f, 0x3a8: 0x25da60, 0x3d8: 0x25da5f,
    0x3ee: 0x25da60, 0x40d: 0x25da5f, 0x420: 0x25da60, 0x438: 0x940ba,
    0x45a: 0x25da5f, 0x46c: 0x25da60, 0x49f: 0x94155, 0x4a8: 0x25da60,
    0x4b2: 0x25da60, 0x4c6: 0x25da60, 0x4ee: 0x25da60, 0x511: 0x940d3,
    0x51b: 0x940d3,
}
DRAWMAPVIEW_PARTS = (
    ('drawmapview_asm_59d2c', 0x59d2c, 11),
    ('drawmapview_asm_59d6a', 0x59d6a, 6),
    ('drawmapview_asm_59d7b', 0x59d7b, 12),
    ('drawmapview_asm_59da8', 0x59da8, 5),
    ('drawmapview_asm_59dae', 0x59dae, 3),
    ('drawmapview_asm_59dcf', 0x59dcf, 7),
    ('drawmapview_asm_59de2', 0x59de2, 2),
    ('drawmapview_asm_59e09', 0x59e09, 2),
    ('drawmapview_asm_59e17', 0x59e17, 8),
    ('drawmapview_asm_59e2a', 0x59e2a, 7),
    ('drawmapview_asm_59e3f', 0x59e3f, 6),
    ('drawmapview_asm_59e51', 0x59e51, 6),
    ('drawmapview_asm_59e62', 0x59e62, 13),
    ('drawmapview_asm_59e85', 0x59e85, 5),
    ('drawmapview_asm_59ea7', 0x59ea7, 8),
    ('drawmapview_asm_59eee', 0x59eee, 5),
    ('drawmapview_asm_59f27', 0x59f27, 15),
    ('drawmapview_asm_59f60', 0x59f60, 15),
    ('drawmapview_asm_59f80', 0x59f80, 4),
    ('drawmapview_asm_59fa2', 0x59fa2, 2),
    ('drawmapview_asm_59fa6', 0x59fa6, 2),
    ('drawmapview_asm_59faa', 0x59faa, 2),
    ('drawmapview_asm_5a01c', 0x5a01c, 14),
    ('drawmapview_asm_5a03b', 0x5a03b, 6),
    ('drawmapview_asm_5a060', 0x5a060, 8),
    ('drawmapview_asm_5a07f', 0x5a07f, 2),
    ('drawmapview_asm_5a09e', 0x5a09e, 6),
    ('drawmapview_asm_5a0b0', 0x5a0b0, 12),
    ('drawmapview_asm_5a0c7', 0x5a0c7, 9),
    ('drawmapview_asm_5a0d8', 0x5a0d8, 2),
    ('drawmapview_asm_5a0e4', 0x5a0e4, 7),
    ('drawmapview_asm_5a11b', 0x5a11b, 2),
    ('drawmapview_asm_5a14b', 0x5a14b, 6),
    ('drawmapview_asm_5a16b', 0x5a16b, 2),
    ('drawmapview_asm_5a175', 0x5a175, 5),
    ('drawmapview_asm_5a18e', 0x5a18e, 2),
    ('drawmapview_asm_5a1a9', 0x5a1a9, 9),
    ('drawmapview_asm_5a1de', 0x5a1de, 6),
    ('drawmapview_asm_5a1ec', 0x5a1ec, 6),
    ('drawmapview_asm_5a1fa', 0x5a1fa, 7),
    ('drawmapview_asm_5a21c', 0x5a21c, 2),
    ('drawmapview_asm_5a248', 0x5a248, 2),
    ('drawmapview_asm_5a24e', 0x5a24e, 2),
    ('drawmapview_asm_5a262', 0x5a262, 6),
    ('drawmapview_asm_5a279', 0x5a279, 7),
    ('drawmapview_asm_5a282', 0x5a282, 2),
    ('drawmapview_asm_5a291', 0x5a291, 6),
    ('drawmapview_asm_5a2ab', 0x5a2ab, 2),
    ('drawmapview_asm_5a2dd', 0x5a2dd, 5),
    ('drawmapview_asm_5a2e9', 0x5a2e9, 7),
    ('drawmapview_asm_5a2f3', 0x5a2f3, 6),
    ('drawmapview_asm_5a364', 0x5a364, 6),
    ('drawmapview_asm_5a38e', 0x5a38e, 15),
    ('drawmapview_asm_5a3af', 0x5a3af, 6),
    ('drawmapview_asm_5a3c2', 0x5a3c2, 15),
    ('drawmapview_asm_5a3d8', 0x5a3d8, 6),
    ('drawmapview_asm_5a427', 0x5a427, 15),
    ('drawmapview_asm_5a44e', 0x5a44e, 17),
    ('drawmapview_asm_5a4f0', 0x5a4f0, 6),
    ('drawmapview_asm_5a500', 0x5a500, 6),
    ('drawmapview_asm_5a510', 0x5a510, 6),
    ('drawmapview_asm_5a559', 0x5a559, 2),
    ('drawmapview_asm_5a59b', 0x5a59b, 6),
    ('drawmapview_asm_5a636', 0x5a636, 2),
    ('drawmapview_asm_5a66a', 0x5a66a, 4),
    ('drawmapview_asm_5a754', 0x5a754, 6),
    ('drawmapview_asm_5a778', 0x5a778, 2),
    ('drawmapview_asm_5a788', 0x5a788, 7),
    ('drawmapview_asm_5a792', 0x5a792, 7),
    ('drawmapview_asm_5a7a8', 0x5a7a8, 2),
    ('drawmapview_asm_5a7ac', 0x5a7ac, 16),
    ('drawmapview_asm_5a7c0', 0x5a7c0, 7),
    ('drawmapview_asm_5a7c9', 0x5a7c9, 2),
    ('drawmapview_asm_5a7e8', 0x5a7e8, 2),
    ('drawmapview_asm_5a7ed', 0x5a7ed, 6),
    ('drawmapview_asm_5a7ff', 0x5a7ff, 15),
    ('drawmapview_asm_5a816', 0x5a816, 6),
    ('drawmapview_asm_5a821', 0x5a821, 4),
    ('drawmapview_asm_5a828', 0x5a828, 6),
    ('drawmapview_asm_5a87a', 0x5a87a, 2),
    ('drawmapview_asm_5a88a', 0x5a88a, 5),
    ('drawmapview_asm_5a8e1', 0x5a8e1, 8),
    ('drawmapview_asm_5a911', 0x5a911, 5),
    ('drawmapview_asm_5a92d', 0x5a92d, 5),
    ('drawmapview_asm_5a940', 0x5a940, 5),
    ('drawmapview_asm_5a94e', 0x5a94e, 15),
    ('drawmapview_asm_5a980', 0x5a980, 5),
    ('drawmapview_asm_5a993', 0x5a993, 5),
    ('drawmapview_asm_5a9a8', 0x5a9a8, 5),
    ('drawmapview_asm_5a9d3', 0x5a9d3, 5),
    ('drawmapview_asm_5aa49', 0x5aa49, 15),
    ('drawmapview_asm_5aa82', 0x5aa82, 15),
    ('drawmapview_asm_5aa9f', 0x5aa9f, 7),
    ('drawmapview_asm_5aabd', 0x5aabd, 2),
    ('drawmapview_asm_5aac1', 0x5aac1, 2),
    ('drawmapview_asm_5aac5', 0x5aac5, 2),
    ('drawmapview_asm_5ab0b', 0x5ab0b, 15),
    ('drawmapview_asm_5ab3d', 0x5ab3d, 15),
    ('drawmapview_asm_5ab83', 0x5ab83, 2),
    ('drawmapview_asm_5ab87', 0x5ab87, 2),
    ('drawmapview_asm_5ab8b', 0x5ab8b, 2),
    ('drawmapview_asm_5abd6', 0x5abd6, 15),
    ('drawmapview_asm_5ac0f', 0x5ac0f, 15),
    ('drawmapview_asm_5ac2c', 0x5ac2c, 7),
    ('drawmapview_asm_5ac51', 0x5ac51, 2),
    ('drawmapview_asm_5ac55', 0x5ac55, 2),
    ('drawmapview_asm_5ac59', 0x5ac59, 2),
    ('drawmapview_asm_5acd2', 0x5acd2, 2),
    ('drawmapview_asm_5acd6', 0x5acd6, 2),
    ('drawmapview_asm_5acda', 0x5acda, 2),
    ('drawmapview_asm_5ad0c', 0x5ad0c, 6),
    ('drawmapview_asm_5ad2b', 0x5ad2b, 14),
    ('drawmapview_asm_5ad52', 0x5ad52, 2),
    ('drawmapview_asm_5ad6a', 0x5ad6a, 6),
    ('drawmapview_asm_5ad84', 0x5ad84, 2),
    ('drawmapview_asm_5ad9f', 0x5ad9f, 9),
    ('drawmapview_asm_5add4', 0x5add4, 6),
    ('drawmapview_asm_5ade2', 0x5ade2, 6),
    ('drawmapview_asm_5adf0', 0x5adf0, 2),
    ('drawmapview_asm_5ae14', 0x5ae14, 2),
    ('drawmapview_asm_5ae51', 0x5ae51, 2),
    ('drawmapview_asm_5ae5a', 0x5ae5a, 2),
    ('drawmapview_asm_5ae68', 0x5ae68, 4),
    ('drawmapview_asm_5ae85', 0x5ae85, 2),
    ('drawmapview_asm_5ae8b', 0x5ae8b, 2),
    ('drawmapview_asm_5aeaa', 0x5aeaa, 2),
    ('drawmapview_asm_5aeae', 0x5aeae, 2),
    ('drawmapview_asm_5aee5', 0x5aee5, 2),
    ('drawmapview_asm_5aef4', 0x5aef4, 6),
    ('drawmapview_asm_5af40', 0x5af40, 6),
    ('drawmapview_asm_5af57', 0x5af57, 2),
    ('drawmapview_asm_5af61', 0x5af61, 7),
    ('drawmapview_asm_5af71', 0x5af71, 15),
    ('drawmapview_asm_5af92', 0x5af92, 6),
    ('drawmapview_asm_5afa5', 0x5afa5, 15),
    ('drawmapview_asm_5afbf', 0x5afbf, 6),
    ('drawmapview_asm_5afd8', 0x5afd8, 2),
    ('drawmapview_asm_5aff9', 0x5aff9, 6),
    ('drawmapview_asm_5b010', 0x5b010, 2),
    ('drawmapview_asm_5b021', 0x5b021, 24),
    ('drawmapview_asm_5b04b', 0x5b04b, 6),
    ('drawmapview_asm_5b05a', 0x5b05a, 19),
    ('drawmapview_asm_5b074', 0x5b074, 91),
    ('drawmapview_asm_5b112', 0x5b112, 15),
    ('drawmapview_asm_5b138', 0x5b138, 15),
    ('drawmapview_asm_5b15b', 0x5b15b, 2),
    ('drawmapview_asm_5b16b', 0x5b16b, 2),
    ('drawmapview_asm_5b18a', 0x5b18a, 2),
    ('drawmapview_asm_5b220', 0x5b220, 16),
)
DRAWMAPVIEW_POINTERS = {
    0x011: 0x306b9c, 0x016: 0x306b90, 0x01e: 0x306b94, 0x024: 0x94010,
    0x02a: 0x306b98, 0x03a: 0x309154, 0x040: 0x9400c, 0x048: 0x26cd20,
    0x055: 0x9400c, 0x05c: 0x306b9c, 0x068: 0x306b94, 0x074: 0x306b98,
    0x08a: 0x306b90, 0x0a6: 0x2b00a0, 0x0d0: 0x2b00a0, 0x0e6: 0x2b00a0,
    0x0fa: 0x2b00a0, 0x107: 0x307e7c, 0x11b: 0x307e7c, 0x131: 0x94004,
    0x146: 0x2fc3a0, 0x167: 0x26c6a0, 0x172: 0x94029, 0x197: 0x2b10a0,
    0x20c: 0x307e90, 0x249: 0x307e8c, 0x2b4: 0x24d160, 0x2bb: 0x251160,
    0x2ec: 0x245160, 0x316: 0x24d160, 0x31f: 0x307e8c, 0x325: 0x251160,
    0x330: 0x306bac, 0x33e: 0x307e8c, 0x380: 0x30891e, 0x38c: 0x2840ac,
    0x3a0: 0x2840ac, 0x3c2: 0x2f10be, 0x3db: 0x279ca0, 0x401: 0x94029,
    0x407: 0x26cd20, 0x414: 0x306a84, 0x41a: 0x306a84, 0x433: 0x306af0,
    0x439: 0x283ca0, 0x445: 0x306af0, 0x458: 0x309144, 0x469: 0x309144,
    0x46f: 0x309144, 0x478: 0x278ca0, 0x481: 0x278ca0, 0x48e: 0x26cda0,
    0x494: 0x94029, 0x49c: 0x26cda0, 0x4a3: 0x309144, 0x4ad: 0x272020,
    0x4bb: 0x274020, 0x4c9: 0x26d3a0, 0x4dd: 0x309144, 0x4e4: 0x309144,
    0x4eb: 0x27fca0, 0x4fa: 0x309144, 0x501: 0x27fca0, 0x508: 0x309156,
    0x50d: 0x306a90, 0x527: 0x309156, 0x53f: 0x306a88, 0x544: 0x306a98,
    0x549: 0x306ab8, 0x561: 0x306ab8, 0x56c: 0x306ab8, 0x573: 0x306a84,
    0x579: 0x3091d7, 0x586: 0x306ad0, 0x58f: 0x306a80, 0x598: 0x306a50,
    0x5a0: 0x306ad4, 0x5a9: 0x306a4c, 0x5c0: 0x2b10a8, 0x5c9: 0x2b10a0,
    0x5cf: 0x2b10a0, 0x5d7: 0x2b10a4, 0x5e2: 0x2b10a4, 0x5f5: 0x306b20,
    0x5fb: 0x306b20, 0x601: 0x306b20, 0x607: 0x306b23, 0x616: 0x25fa60,
    0x62d: 0x25fa60, 0x68e: 0x306a80, 0x6b8: 0x307e90, 0x6cc: 0x307e8c,
    0x6d7: 0x306a50, 0x6f5: 0x306a80, 0x713: 0x306a50, 0x719: 0x306a80,
    0x71e: 0x306ad0, 0x734: 0x306ad4, 0x739: 0x306a80, 0x73e: 0x306a4c,
    0x745: 0x306a50, 0x74e: 0x306a58, 0x75f: 0x2fc3ba, 0x76a: 0x306a4c,
    0x777: 0x306a58, 0x77c: 0x306b20, 0x782: 0x306b20, 0x788: 0x306b20,
    0x78e: 0x306b23, 0x79d: 0x25fa60, 0x7b4: 0x25fa60, 0x7be: 0x306ad4,
    0x7cb: 0x306ad4, 0x7d0: 0x306a4c, 0x7db: 0x306a4c, 0x7e0: 0x306a58,
    0x7eb: 0x306a58, 0x7f2: 0x309144, 0x7f8: 0x265fe0, 0x805: 0x265fe0,
    0x80b: 0x3091d5, 0x820: 0x306a84, 0x826: 0x3091d6, 0x831: 0x3091d5,
    0x837: 0x3091d6, 0x83e: 0x309144, 0x846: 0x306a90, 0x84c: 0x265fe0,
    0x852: 0x265fe0, 0x866: 0x306a84, 0x876: 0x306ad0, 0x882: 0x306ad4,
    0x887: 0x306ad0, 0x895: 0x306ad4, 0x89c: 0x306a4c, 0x8a8: 0x306a50,
    0x8ad: 0x306a4c, 0x8b9: 0x306a50, 0x8be: 0x306a80, 0x8ca: 0x306a58,
    0x8d1: 0x306a80, 0x8d9: 0x306ad0, 0x8de: 0x306a80, 0x8ee: 0x306a58,
    0x8f6: 0x306ad4, 0x8fc: 0x306a58, 0x901: 0x306a84, 0x90e: 0x306a80,
    0x914: 0x306a50, 0x91a: 0x306ad0, 0x926: 0x306a80, 0x92c: 0x306a50,
    0x932: 0x306ad0, 0x937: 0x306a84, 0x944: 0x306a4c, 0x94a: 0x306a58,
    0x94f: 0x306ad4, 0x95b: 0x306a4c, 0x961: 0x306a58, 0x966: 0x306ad4,
    0x96b: 0x3091d5, 0x971: 0x306a50, 0x97b: 0x306aa4, 0x981: 0x3091d6,
    0x987: 0x306a4c, 0x991: 0x306aa8, 0x999: 0x306a80, 0x9a1: 0x306a58,
    0x9a7: 0x306a80, 0x9b3: 0x306ad0, 0x9bd: 0x306a58, 0x9d6: 0x3091d6,
    0x9dc: 0x306ad0, 0x9ea: 0x306ad4, 0x9fe: 0x306ad4, 0xa22: 0x309154,
    0xa5f: 0x2f10be, 0xa69: 0x2f10be, 0xa72: 0x2840a8, 0xa78: 0x2840a8,
    0xa85: 0x2f10be, 0xa8c: 0x2f10be, 0xa97: 0x2f10be, 0xade: 0x2f10be,
    0xae6: 0x2840a0, 0xb0d: 0x26d3a0, 0xb1b: 0x26d3a0, 0xb7c: 0x2b00a0,
    0xb88: 0x2b00a0, 0xb96: 0x272020, 0xbb9: 0x274020, 0xcc3: 0x245164,
    0xccb: 0x245168, 0xce8: 0x245160, 0xcf2: 0x24516c, 0xd2e: 0x307e90,
    0xd6b: 0x307e8c, 0xdb0: 0x24d160, 0xdce: 0x251160, 0xdf0: 0x307e90,
    0xe22: 0x307e8c, 0xe7a: 0x24d164, 0xe80: 0x251164, 0xebb: 0x307e90,
    0xef8: 0x307e8c, 0xf41: 0x24d164, 0xf47: 0x251160, 0xf4d: 0x251164,
    0xf53: 0x251168, 0xf6e: 0x24d168, 0xf79: 0x24d160, 0xfc3: 0x24d16c,
    0xfcb: 0x25116c, 0xfe7: 0x24d160, 0xff0: 0x307e8c, 0xff6: 0x251160,
    0x1001: 0x306bac, 0x100f: 0x307e8c, 0x104e: 0x309144, 0x105f: 0x309144,
    0x1065: 0x309144, 0x106e: 0x278ca0, 0x1077: 0x278ca0, 0x1084: 0x26cda0,
    0x108a: 0x94029, 0x1092: 0x26cda0, 0x1099: 0x309144, 0x10a3: 0x272020,
    0x10b1: 0x274020, 0x10bf: 0x26d3a0, 0x10d5: 0x309144, 0x10dc: 0x309144,
    0x10e3: 0x27fca0, 0x10f2: 0x309144, 0x10f9: 0x27fca0, 0x1102: 0x306a90,
    0x1117: 0x2fc3ac, 0x112a: 0x2fc3b4, 0x1133: 0x2fc3bc, 0x1138: 0x306a88,
    0x1142: 0x306a88, 0x114d: 0x309156, 0x1167: 0x306a88, 0x1172: 0x309156,
    0x118b: 0x306a88, 0x119a: 0x283ca0, 0x11a1: 0x306a98, 0x11a6: 0x306ab8,
    0x11b0: 0x306aac, 0x11c4: 0x306ab8, 0x11cf: 0x306ab8, 0x11f0: 0x3091d7,
    0x1271: 0x306a80, 0x129e: 0x306a50, 0x132a: 0x306a4c, 0x1351: 0x309144,
    0x1358: 0x265fe0, 0x135d: 0x306a58, 0x137a: 0x94031, 0x1381: 0x306a80,
    0x1390: 0x306a80, 0x1395: 0x306a50, 0x139f: 0x306a50, 0x13a9: 0x307e90,
    0x13be: 0x307e8c, 0x13ca: 0x306a50, 0x13d2: 0x306a80, 0x13f7: 0x306a58,
    0x13fd: 0x306a4c, 0x1402: 0x306ad0, 0x141c: 0x306ad4, 0x1462: 0x306a80,
    0x1467: 0x306a50, 0x146d: 0x306ad0, 0x1479: 0x306a80, 0x147e: 0x306a50,
    0x1484: 0x306ad0, 0x1489: 0x306a50, 0x148f: 0x306a80, 0x1495: 0x306ad0,
    0x149b: 0x306a58, 0x14a1: 0x306ad4, 0x14b5: 0x306aa4, 0x14bb: 0x306a80,
    0x14c0: 0x306a4c, 0x14c6: 0x306ad0, 0x14cf: 0x306a58, 0x14d4: 0x306aa8,
    0x14e1: 0x306ad4,
}
CLIPPOLY_PARTS = (
    ('clippoly_asm_5b230', 0x5b230, 10),
    ('clippoly_asm_5b290', 0x5b290, 6),
    ('clippoly_asm_5b2d6', 0x5b2d6, 2),
    ('clippoly_asm_5b30a', 0x5b30a, 6),
    ('clippoly_asm_5b33c', 0x5b33c, 4),
    ('clippoly_asm_5b36b', 0x5b36b, 6),
    ('clippoly_asm_5b37b', 0x5b37b, 4),
    ('clippoly_asm_5b397', 0x5b397, 2),
    ('clippoly_asm_5b3c9', 0x5b3c9, 2),
    ('clippoly_asm_5b3cd', 0x5b3cd, 6),
    ('clippoly_asm_5b3e0', 0x5b3e0, 2),
    ('clippoly_asm_5b3f3', 0x5b3f3, 2),
    ('clippoly_asm_5b408', 0x5b408, 2),
    ('clippoly_asm_5b412', 0x5b412, 2),
    ('clippoly_asm_5b415', 0x5b415, 2),
    ('clippoly_asm_5b41b', 0x5b41b, 6),
    ('clippoly_asm_5b426', 0x5b426, 2),
    ('clippoly_asm_5b42a', 0x5b42a, 5),
    ('clippoly_asm_5b434', 0x5b434, 5),
    ('clippoly_asm_5b43b', 0x5b43b, 5),
    ('clippoly_asm_5b488', 0x5b488, 2),
    ('clippoly_asm_5b4a1', 0x5b4a1, 4),
    ('clippoly_asm_5b4ca', 0x5b4ca, 2),
    ('clippoly_asm_5b4e4', 0x5b4e4, 12),
    ('clippoly_asm_5b51c', 0x5b51c, 2),
    ('clippoly_asm_5b53a', 0x5b53a, 4),
    ('clippoly_asm_5b55b', 0x5b55b, 8),
    ('clippoly_asm_5b584', 0x5b584, 4),
    ('clippoly_asm_5b590', 0x5b590, 2),
    ('clippoly_asm_5b5c7', 0x5b5c7, 6),
    ('clippoly_asm_5b5d2', 0x5b5d2, 6),
    ('clippoly_asm_5b61a', 0x5b61a, 2),
    ('clippoly_asm_5b64e', 0x5b64e, 6),
    ('clippoly_asm_5b680', 0x5b680, 4),
    ('clippoly_asm_5b6af', 0x5b6af, 6),
    ('clippoly_asm_5b6bf', 0x5b6bf, 4),
    ('clippoly_asm_5b6db', 0x5b6db, 2),
    ('clippoly_asm_5b70d', 0x5b70d, 2),
    ('clippoly_asm_5b711', 0x5b711, 6),
    ('clippoly_asm_5b724', 0x5b724, 2),
    ('clippoly_asm_5b737', 0x5b737, 2),
    ('clippoly_asm_5b74c', 0x5b74c, 2),
    ('clippoly_asm_5b756', 0x5b756, 2),
    ('clippoly_asm_5b759', 0x5b759, 2),
    ('clippoly_asm_5b75f', 0x5b75f, 6),
    ('clippoly_asm_5b76a', 0x5b76a, 6),
    ('clippoly_asm_5b775', 0x5b775, 5),
    ('clippoly_asm_5b77c', 0x5b77c, 5),
    ('clippoly_asm_5b7c9', 0x5b7c9, 2),
    ('clippoly_asm_5b7e2', 0x5b7e2, 4),
    ('clippoly_asm_5b80b', 0x5b80b, 2),
    ('clippoly_asm_5b825', 0x5b825, 12),
    ('clippoly_asm_5b85d', 0x5b85d, 2),
    ('clippoly_asm_5b87b', 0x5b87b, 4),
    ('clippoly_asm_5b89c', 0x5b89c, 8),
    ('clippoly_asm_5b8c5', 0x5b8c5, 4),
    ('clippoly_asm_5b8d1', 0x5b8d1, 2),
    ('clippoly_asm_5b908', 0x5b908, 6),
    ('clippoly_asm_5b90f', 0x5b90f, 20),
    ('clippoly_asm_5b967', 0x5b967, 2),
    ('clippoly_asm_5b99b', 0x5b99b, 6),
    ('clippoly_asm_5b9cd', 0x5b9cd, 4),
    ('clippoly_asm_5b9fc', 0x5b9fc, 6),
    ('clippoly_asm_5ba0c', 0x5ba0c, 4),
    ('clippoly_asm_5ba28', 0x5ba28, 2),
    ('clippoly_asm_5ba5a', 0x5ba5a, 2),
    ('clippoly_asm_5ba5e', 0x5ba5e, 6),
    ('clippoly_asm_5ba71', 0x5ba71, 2),
    ('clippoly_asm_5ba84', 0x5ba84, 2),
    ('clippoly_asm_5ba99', 0x5ba99, 2),
    ('clippoly_asm_5baa3', 0x5baa3, 2),
    ('clippoly_asm_5baa6', 0x5baa6, 2),
    ('clippoly_asm_5baac', 0x5baac, 6),
    ('clippoly_asm_5bab7', 0x5bab7, 16),
    ('clippoly_asm_5bac9', 0x5bac9, 5),
    ('clippoly_asm_5bb16', 0x5bb16, 2),
    ('clippoly_asm_5bb2f', 0x5bb2f, 4),
    ('clippoly_asm_5bb58', 0x5bb58, 2),
    ('clippoly_asm_5bb72', 0x5bb72, 12),
    ('clippoly_asm_5bbaa', 0x5bbaa, 2),
    ('clippoly_asm_5bbc8', 0x5bbc8, 4),
    ('clippoly_asm_5bbe9', 0x5bbe9, 8),
    ('clippoly_asm_5bc12', 0x5bc12, 4),
    ('clippoly_asm_5bc1e', 0x5bc1e, 2),
    ('clippoly_asm_5bc36', 0x5bc36, 7),
    ('clippoly_asm_5bc4b', 0x5bc4b, 7),
    ('clippoly_asm_5bc55', 0x5bc55, 6),
    ('clippoly_asm_5bc5c', 0x5bc5c, 10),
    ('clippoly_asm_5bcaa', 0x5bcaa, 2),
    ('clippoly_asm_5bcde', 0x5bcde, 91),
    ('clippoly_asm_5bd3f', 0x5bd3f, 6),
    ('clippoly_asm_5bd47', 0x5bd47, 34),
    ('clippoly_asm_5bd6b', 0x5bd6b, 2),
    ('clippoly_asm_5bd9d', 0x5bd9d, 2),
    ('clippoly_asm_5bda1', 0x5bda1, 6),
    ('clippoly_asm_5bdb4', 0x5bdb4, 2),
    ('clippoly_asm_5bdc7', 0x5bdc7, 2),
    ('clippoly_asm_5bddc', 0x5bddc, 2),
    ('clippoly_asm_5bde6', 0x5bde6, 2),
    ('clippoly_asm_5bde9', 0x5bde9, 2),
    ('clippoly_asm_5bdef', 0x5bdef, 6),
    ('clippoly_asm_5bdfa', 0x5bdfa, 16),
    ('clippoly_asm_5be0c', 0x5be0c, 5),
    ('clippoly_asm_5be59', 0x5be59, 2),
    ('clippoly_asm_5be72', 0x5be72, 4),
    ('clippoly_asm_5be9b', 0x5be9b, 2),
    ('clippoly_asm_5beb5', 0x5beb5, 12),
    ('clippoly_asm_5beed', 0x5beed, 2),
    ('clippoly_asm_5bf0b', 0x5bf0b, 4),
    ('clippoly_asm_5bf2c', 0x5bf2c, 8),
    ('clippoly_asm_5bf55', 0x5bf55, 4),
    ('clippoly_asm_5bf61', 0x5bf61, 2),
    ('clippoly_asm_5bf98', 0x5bf98, 6),
    ('clippoly_asm_5bf9f', 0x5bf9f, 24),
)
CLIPPOLY_C_OWNED_PARTS = frozenset(('clippoly_asm_5bc36', 'clippoly_asm_5bc4b'))
CLIPPOLY_POINTERS = {
    0x00b: 0x306b9c, 0x014: 0x306b94, 0x028: 0x306b98, 0x03d: 0x306b90,
    0x07d: 0x24d160, 0x08f: 0x245160, 0x099: 0x245160, 0x0a0: 0x24d160,
    0x0ae: 0x24d160, 0x0b5: 0x24b160, 0x0bb: 0x251160, 0x0c2: 0x24f160,
    0x0d0: 0x243160, 0x0f6: 0x24d160, 0x100: 0x24d160, 0x116: 0x24d160,
    0x129: 0x24b160, 0x137: 0x251160, 0x13d: 0x251160, 0x155: 0x251160,
    0x161: 0x24f160, 0x178: 0x258560, 0x18e: 0x243160, 0x195: 0x245160,
    0x1bf: 0x24315c, 0x1dd: 0x245160, 0x221: 0x258560, 0x228: 0x258560,
    0x22f: 0x243160, 0x236: 0x243160, 0x248: 0x24b160, 0x24e: 0x24b160,
    0x265: 0x24f160, 0x26b: 0x24f160, 0x27d: 0x24b160, 0x28c: 0x24b160,
    0x2a5: 0x24f160, 0x2b0: 0x24f160, 0x2d3: 0x24b160, 0x2de: 0x24b160,
    0x2f7: 0x24f160, 0x2fe: 0x24f160, 0x315: 0x24b160, 0x327: 0x24b160,
    0x33a: 0x24f160, 0x34c: 0x24f160, 0x36d: 0x258560, 0x374: 0x258560,
    0x37b: 0x243160, 0x382: 0x243160, 0x389: 0x243160, 0x390: 0x243160,
    0x3bf: 0x24f160, 0x3cf: 0x243160, 0x3dc: 0x24f160, 0x3e2: 0x243160,
    0x3f2: 0x24b160, 0x3f9: 0x24d160, 0x3ff: 0x24f160, 0x406: 0x251160,
    0x414: 0x245160, 0x43a: 0x24b160, 0x444: 0x24b160, 0x45a: 0x24b160,
    0x46d: 0x24d160, 0x47b: 0x24f160, 0x481: 0x24f160, 0x499: 0x24f160,
    0x4a5: 0x251160, 0x4bc: 0x258560, 0x4d2: 0x245160, 0x4d9: 0x243160,
    0x503: 0x24515c, 0x521: 0x243160, 0x562: 0x258560, 0x569: 0x258560,
    0x570: 0x245160, 0x577: 0x245160, 0x589: 0x24d160, 0x58f: 0x24d160,
    0x5a6: 0x251160, 0x5ac: 0x251160, 0x5be: 0x24d160, 0x5cd: 0x24d160,
    0x5e6: 0x251160, 0x5f1: 0x251160, 0x614: 0x24d160, 0x61f: 0x24d160,
    0x638: 0x251160, 0x63f: 0x251160, 0x656: 0x24d160, 0x668: 0x24d160,
    0x67b: 0x251160, 0x68d: 0x251160, 0x6ae: 0x258560, 0x6b5: 0x258560,
    0x6bc: 0x245160, 0x6c3: 0x245160, 0x6ca: 0x245160, 0x6d1: 0x245160,
    0x70a: 0x24d160, 0x71c: 0x245160, 0x729: 0x24d160, 0x72f: 0x245160,
    0x73f: 0x24d160, 0x746: 0x24b160, 0x74c: 0x251160, 0x753: 0x24f160,
    0x761: 0x243160, 0x787: 0x24d160, 0x791: 0x24d160, 0x7a7: 0x24d160,
    0x7ba: 0x24b160, 0x7c8: 0x251160, 0x7ce: 0x251160, 0x7e6: 0x251160,
    0x7f2: 0x24f160, 0x809: 0x258560, 0x81f: 0x243160, 0x826: 0x245160,
    0x850: 0x24315c, 0x86e: 0x245160, 0x8af: 0x258560, 0x8b6: 0x258560,
    0x8bd: 0x243160, 0x8c4: 0x243160, 0x8d6: 0x24b160, 0x8dc: 0x24b160,
    0x8f3: 0x24f160, 0x8f9: 0x24f160, 0x90b: 0x24b160, 0x91a: 0x24b160,
    0x933: 0x24f160, 0x93e: 0x24f160, 0x961: 0x24b160, 0x96c: 0x24b160,
    0x985: 0x24f160, 0x98c: 0x24f160, 0x9a3: 0x24b160, 0x9b5: 0x24b160,
    0x9c8: 0x24f160, 0x9da: 0x24f160, 0x9fb: 0x258560, 0xa02: 0x258560,
    0xa09: 0x243160, 0xa10: 0x243160, 0xa17: 0x243160, 0xa1e: 0x243160,
    0xa4d: 0x24f160, 0xa63: 0x243160, 0xa69: 0x243160, 0xa72: 0x24f160,
    0xa82: 0x24b160, 0xa89: 0x24d160, 0xa8f: 0x24f160, 0xa96: 0x251160,
    0xaa4: 0x245160, 0xaca: 0x24b160, 0xad4: 0x24b160, 0xaea: 0x24b160,
    0xafd: 0x24d160, 0xb0b: 0x24f160, 0xb11: 0x24f160, 0xb29: 0x24f160,
    0xb35: 0x251160, 0xb4c: 0x258560, 0xb62: 0x245160, 0xb69: 0x243160,
    0xb93: 0x24515c, 0xbb1: 0x243160, 0xbf2: 0x258560, 0xbf9: 0x258560,
    0xc00: 0x245160, 0xc07: 0x245160, 0xc19: 0x24d160, 0xc1f: 0x24d160,
    0xc36: 0x251160, 0xc3c: 0x251160, 0xc4e: 0x24d160, 0xc5d: 0x24d160,
    0xc76: 0x251160, 0xc81: 0x251160, 0xca4: 0x24d160, 0xcaf: 0x24d160,
    0xcc8: 0x251160, 0xccf: 0x251160, 0xce6: 0x24d160, 0xcf8: 0x24d160,
    0xd0b: 0x251160, 0xd1d: 0x251160, 0xd3e: 0x258560, 0xd45: 0x258560,
    0xd4c: 0x245160, 0xd53: 0x245160, 0xd5a: 0x245160, 0xd61: 0x245160,
}
DRAW_2D_MAP_PARTS = (
    ('draw_2d_map_asm_55227', 0x55227, 10),
    ('draw_2d_map_asm_5523b', 0x5523b, 6),
    ('draw_2d_map_asm_55249', 0x55249, 2),
    ('draw_2d_map_asm_55250', 0x55250, 5),
    ('draw_2d_map_asm_5525a', 0x5525a, 22),
    ('draw_2d_map_asm_5528c', 0x5528c, 5),
    ('draw_2d_map_asm_55299', 0x55299, 2),
    ('draw_2d_map_asm_552ba', 0x552ba, 6),
    ('draw_2d_map_asm_552c6', 0x552c6, 2),
    ('draw_2d_map_asm_552ca', 0x552ca, 2),
    ('draw_2d_map_asm_552ed', 0x552ed, 8),
    ('draw_2d_map_asm_552fb', 0x552fb, 2),
    ('draw_2d_map_asm_552ff', 0x552ff, 6),
    ('draw_2d_map_asm_55307', 0x55307, 2),
    ('draw_2d_map_asm_5531c', 0x5531c, 2),
    ('draw_2d_map_asm_5532e', 0x5532e, 2),
    ('draw_2d_map_asm_55340', 0x55340, 2),
    ('draw_2d_map_asm_55354', 0x55354, 2),
    ('draw_2d_map_asm_5535e', 0x5535e, 2),
    ('draw_2d_map_asm_5536c', 0x5536c, 2),
    ('draw_2d_map_asm_55391', 0x55391, 6),
    ('draw_2d_map_asm_553a4', 0x553a4, 6),
    ('draw_2d_map_asm_553c3', 0x553c3, 6),
    ('draw_2d_map_asm_553de', 0x553de, 8),
    ('draw_2d_map_asm_553f7', 0x553f7, 6),
    ('draw_2d_map_asm_55409', 0x55409, 2),
    ('draw_2d_map_asm_55415', 0x55415, 2),
    ('draw_2d_map_asm_5541b', 0x5541b, 2),
    ('draw_2d_map_asm_55427', 0x55427, 1),
    ('draw_2d_map_asm_55463', 0x55463, 1),
    ('draw_2d_map_asm_55470', 0x55470, 2),
    ('draw_2d_map_asm_55492', 0x55492, 1),
    ('draw_2d_map_asm_554b0', 0x554b0, 1),
    ('draw_2d_map_asm_554f6', 0x554f6, 1),
    ('draw_2d_map_asm_55507', 0x55507, 6),
    ('draw_2d_map_asm_55517', 0x55517, 6),
    ('draw_2d_map_asm_55520', 0x55520, 6),
    ('draw_2d_map_asm_5552c', 0x5552c, 6),
    ('draw_2d_map_asm_55535', 0x55535, 6),
    ('draw_2d_map_asm_55546', 0x55546, 6),
    ('draw_2d_map_asm_55554', 0x55554, 2),
    ('draw_2d_map_asm_5555f', 0x5555f, 6),
    ('draw_2d_map_asm_5556b', 0x5556b, 2),
    ('draw_2d_map_asm_55575', 0x55575, 6),
    ('draw_2d_map_asm_5559a', 0x5559a, 2),
    ('draw_2d_map_asm_555ad', 0x555ad, 3),
    ('draw_2d_map_asm_555d3', 0x555d3, 4),
    ('draw_2d_map_asm_555e4', 0x555e4, 2),
    ('draw_2d_map_asm_55608', 0x55608, 2),
    ('draw_2d_map_asm_5562c', 0x5562c, 2),
    ('draw_2d_map_asm_55650', 0x55650, 2),
    ('draw_2d_map_asm_55674', 0x55674, 2),
    ('draw_2d_map_asm_55698', 0x55698, 2),
    ('draw_2d_map_asm_556bc', 0x556bc, 2),
    ('draw_2d_map_asm_556e0', 0x556e0, 2),
    ('draw_2d_map_asm_55704', 0x55704, 2),
    ('draw_2d_map_asm_55728', 0x55728, 2),
    ('draw_2d_map_asm_5574c', 0x5574c, 2),
    ('draw_2d_map_asm_5576d', 0x5576d, 2),
    ('draw_2d_map_asm_55791', 0x55791, 2),
    ('draw_2d_map_asm_557b5', 0x557b5, 2),
    ('draw_2d_map_asm_557d6', 0x557d6, 2),
    ('draw_2d_map_asm_557fa', 0x557fa, 2),
    ('draw_2d_map_asm_5581f', 0x5581f, 6),
    ('draw_2d_map_asm_55833', 0x55833, 2),
    ('draw_2d_map_asm_5583d', 0x5583d, 6),
    ('draw_2d_map_asm_55849', 0x55849, 5),
    ('draw_2d_map_asm_55856', 0x55856, 5),
    ('draw_2d_map_asm_55865', 0x55865, 2),
    ('draw_2d_map_asm_55886', 0x55886, 6),
    ('draw_2d_map_asm_5589a', 0x5589a, 2),
    ('draw_2d_map_asm_558a3', 0x558a3, 2),
    ('draw_2d_map_asm_558b4', 0x558b4, 2),
    ('draw_2d_map_asm_558d7', 0x558d7, 2),
    ('draw_2d_map_asm_558e1', 0x558e1, 6),
    ('draw_2d_map_asm_55906', 0x55906, 2),
    ('draw_2d_map_asm_55922', 0x55922, 6),
    ('draw_2d_map_asm_55938', 0x55938, 6),
    ('draw_2d_map_asm_55956', 0x55956, 6),
    ('draw_2d_map_asm_55961', 0x55961, 6),
    ('draw_2d_map_asm_55974', 0x55974, 9),
    ('draw_2d_map_asm_5598b', 0x5598b, 6),
    ('draw_2d_map_asm_55997', 0x55997, 3),
    ('draw_2d_map_asm_559bb', 0x559bb, 4),
    ('draw_2d_map_asm_559cc', 0x559cc, 2),
    ('draw_2d_map_asm_559f0', 0x559f0, 2),
    ('draw_2d_map_asm_55a14', 0x55a14, 2),
    ('draw_2d_map_asm_55a38', 0x55a38, 2),
    ('draw_2d_map_asm_55a5c', 0x55a5c, 2),
    ('draw_2d_map_asm_55a6f', 0x55a6f, 6),
    ('draw_2d_map_asm_55a80', 0x55a80, 2),
    ('draw_2d_map_asm_55aa4', 0x55aa4, 2),
    ('draw_2d_map_asm_55ac5', 0x55ac5, 2),
    ('draw_2d_map_asm_55ae9', 0x55ae9, 2),
    ('draw_2d_map_asm_55b0d', 0x55b0d, 2),
    ('draw_2d_map_asm_55b2e', 0x55b2e, 2),
    ('draw_2d_map_asm_55b52', 0x55b52, 2),
    ('draw_2d_map_asm_55b76', 0x55b76, 2),
    ('draw_2d_map_asm_55b9a', 0x55b9a, 2),
    ('draw_2d_map_asm_55bbe', 0x55bbe, 2),
    ('draw_2d_map_asm_55be2', 0x55be2, 2),
    ('draw_2d_map_asm_55c12', 0x55c12, 6),
    ('draw_2d_map_asm_55c45', 0x55c45, 6),
    ('draw_2d_map_asm_55c6a', 0x55c6a, 6),
    ('draw_2d_map_asm_55c93', 0x55c93, 2),
    ('draw_2d_map_asm_55ca0', 0x55ca0, 1),
    ('draw_2d_map_asm_55cc1', 0x55cc1, 1),
    ('draw_2d_map_asm_55cca', 0x55cca, 2),
    ('draw_2d_map_asm_55cdb', 0x55cdb, 1),
    ('draw_2d_map_asm_55cf3', 0x55cf3, 1),
    ('draw_2d_map_asm_55d1b', 0x55d1b, 1),
    ('draw_2d_map_asm_55d3e', 0x55d3e, 6),
    ('draw_2d_map_asm_55d55', 0x55d55, 6),
    ('draw_2d_map_asm_55d7c', 0x55d7c, 6),
    ('draw_2d_map_asm_55da9', 0x55da9, 6),
    ('draw_2d_map_asm_55dc4', 0x55dc4, 2),
    ('draw_2d_map_asm_55dec', 0x55dec, 2),
    ('draw_2d_map_asm_55e08', 0x55e08, 2),
    ('draw_2d_map_asm_55e24', 0x55e24, 8),
)
DRAW_2D_MAP_POINTERS = {12: 0x940ba, 29: 0x94185, 81: 0x309152, 97: 0x2b10a0, 109: 0x94185, 125: 0x26c920, 136: 0x94029,
      174: 0x26c920, 185: 0x94029, 235: 0x30913c, 248: 0x307e74, 295: 0x30913c, 306: 0x30913c,
      319: 0x2b10aa, 328: 0x307e74, 406: 0x2b10a0, 435: 0x2b10a4, 745: 0x94185, 790: 0x306a5c,
      809: 0x307e74, 818: 0x309142, 841: 0x30913a, 861: 0x26c920, 872: 0x94029, 916: 0x306a74,
      1553: 0x94185, 1579: 0x30891e, 1591: 0x94185, 1609: 0x26cfa0, 1620: 0x94029, 1643: 0x2840ac,
      1670: 0x94185, 1681: 0x307e74, 1694: 0x309142, 1717: 0x30913a, 1737: 0x26cfa0, 1748: 0x94029,
      1774: 0x2840a0, 1803: 0x2840a4, 1879: 0x306a5c, 1912: 0x306a74, 2513: 0x2840bc,
      2531: 0x2b00a0, 2564: 0x2840bc, 2582: 0x2b00a0, 2615: 0x2840ac, 2648: 0x2840bc,
      2833: 0x279ca0, 2856: 0x309154, 2893: 0x2b00a0, 2938: 0x2b00a0}

FILLPOLYGON_PARTS = (
    ('fillpolygon_asm_5bfb7', 0x5bfb7, 9),
    ('fillpolygon_asm_5bfd8', 0x5bfd8, 2),
    ('fillpolygon_asm_5bfee', 0x5bfee, 2),
    ('fillpolygon_asm_5bfff', 0x5bfff, 2),
    ('fillpolygon_asm_5c011', 0x5c011, 2),
    ('fillpolygon_asm_5c029', 0x5c029, 2),
    ('fillpolygon_asm_5c03c', 0x5c03c, 2),
    ('fillpolygon_asm_5c059', 0x5c059, 2),
    ('fillpolygon_asm_5c088', 0x5c088, 2),
    ('fillpolygon_asm_5c08f', 0x5c08f, 5),
    ('fillpolygon_asm_5c0be', 0x5c0be, 6),
    ('fillpolygon_asm_5c0ea', 0x5c0ea, 2),
    ('fillpolygon_asm_5c0f0', 0x5c0f0, 2),
    ('fillpolygon_asm_5c109', 0x5c109, 6),
    ('fillpolygon_asm_5c11d', 0x5c11d, 2),
    ('fillpolygon_asm_5c155', 0x5c155, 4),
    ('fillpolygon_asm_5c16c', 0x5c16c, 6),
    ('fillpolygon_asm_5c180', 0x5c180, 2),
    ('fillpolygon_asm_5c1b8', 0x5c1b8, 2),
    ('fillpolygon_asm_5c1c4', 0x5c1c4, 6),
    ('fillpolygon_asm_5c1d5', 0x5c1d5, 6),
    ('fillpolygon_asm_5c1ee', 0x5c1ee, 6),
    ('fillpolygon_asm_5c23a', 0x5c23a, 2),
    ('fillpolygon_asm_5c24d', 0x5c24d, 2),
    ('fillpolygon_asm_5c26f', 0x5c26f, 5),
    ('fillpolygon_asm_5c28f', 0x5c28f, 5),
    ('fillpolygon_asm_5c29a', 0x5c29a, 2),
    ('fillpolygon_asm_5c2ac', 0x5c2ac, 2),
    ('fillpolygon_asm_5c2c8', 0x5c2c8, 2),
    ('fillpolygon_asm_5c2d8', 0x5c2d8, 2),
    ('fillpolygon_asm_5c2e1', 0x5c2e1, 4),
    ('fillpolygon_asm_5c310', 0x5c310, 6),
    ('fillpolygon_asm_5c36f', 0x5c36f, 6),
    ('fillpolygon_asm_5c37c', 0x5c37c, 6),
    ('fillpolygon_asm_5c3ac', 0x5c3ac, 2),
    ('fillpolygon_asm_5c3d3', 0x5c3d3, 2),
    ('fillpolygon_asm_5c439', 0x5c439, 2),
    ('fillpolygon_asm_5c44d', 0x5c44d, 5),
    ('fillpolygon_asm_5c489', 0x5c489, 5),
    ('fillpolygon_asm_5c495', 0x5c495, 6),
    ('fillpolygon_asm_5c4e0', 0x5c4e0, 2),
    ('fillpolygon_asm_5c531', 0x5c531, 6),
    ('fillpolygon_asm_5c541', 0x5c541, 2),
    ('fillpolygon_asm_5c582', 0x5c582, 6),
    ('fillpolygon_asm_5c5e8', 0x5c5e8, 2),
    ('fillpolygon_asm_5c5f9', 0x5c5f9, 8),
    ('fillpolygon_asm_5c648', 0x5c648, 2),
    ('fillpolygon_asm_5c68d', 0x5c68d, 2),
    ('fillpolygon_asm_5c6b4', 0x5c6b4, 2),
    ('fillpolygon_asm_5c6db', 0x5c6db, 5),
    ('fillpolygon_asm_5c702', 0x5c702, 2),
    ('fillpolygon_asm_5c71a', 0x5c71a, 2),
    ('fillpolygon_asm_5c746', 0x5c746, 6),
    ('fillpolygon_asm_5c78e', 0x5c78e, 19),
)
FILLPOLYGON_POINTERS = {
    0x026: 0x251160, 0x07f: 0x307e8c, 0x08f: 0x228960, 0x0ab: 0x264d20,
    0x0b5: 0x262a60, 0x0e4: 0x245160, 0x0ed: 0x251160, 0x0f3: 0x251160,
    0x10f: 0x24d160, 0x115: 0x24d160, 0x178: 0x262a60, 0x186: 0x262a60,
    0x1d9: 0x264d20, 0x1e3: 0x264d20, 0x215: 0x306bac, 0x21a: 0x306a80,
    0x226: 0x306bac, 0x22b: 0x306a80, 0x230: 0x306a58, 0x23f: 0x307e8c,
    0x249: 0x306a58, 0x252: 0x306a80, 0x25d: 0x306ad0, 0x267: 0x306ad4,
    0x271: 0x94003, 0x277: 0x306ad0, 0x27d: 0x306ad4, 0x287: 0x306aa8,
    0x28c: 0x306aa4, 0x29a: 0x306aa8, 0x29f: 0x306aa4, 0x2a9: 0x228960,
    0x2c4: 0x264d20, 0x361: 0x307e90, 0x36c: 0x306aa4, 0x379: 0x306aa8,
    0x38a: 0x306ad0, 0x390: 0x306ad4, 0x3ae: 0x3091d7, 0x3c0: 0x94003,
    0x3d1: 0x306aa4, 0x3e3: 0x306aa8, 0x403: 0x306b4c, 0x40a: 0x306bb0,
    0x423: 0x94029, 0x452: 0x306a88, 0x489: 0x306aa4, 0x492: 0x306aa8,
    0x4a5: 0x306a88, 0x4ab: 0x306bb0, 0x4b5: 0x306b74, 0x4d9: 0x94003,
    0x4e6: 0x306b4c, 0x4f6: 0x306bb0, 0x501: 0x306aa4, 0x523: 0x306aa8,
    0x543: 0x3091d7, 0x58e: 0x94029, 0x5a4: 0x306a90, 0x5d6: 0x94029,
    0x603: 0x306a90, 0x64c: 0x94029, 0x66a: 0x306a90, 0x69a: 0x94029,
    0x6c9: 0x306a90, 0x709: 0x94008, 0x713: 0x94008, 0x71c: 0x306aa4,
    0x72f: 0x306bb0, 0x737: 0x306b74, 0x756: 0x306a90, 0x76e: 0x306a90,
    0x781: 0x94008, 0x79e: 0x306a80, 0x7a4: 0x306ad0, 0x7aa: 0x306ad4,
    0x7b5: 0x306a58, 0x7bb: 0x306ad0, 0x7cb: 0x306ad4,
}
CLEARALLVIEWS_DISPATCH_POINTERS = {
    0x000: 0x5d135, 0x004: 0x5d14f, 0x008: 0x5d1ae, 0x00c: 0x5d1cb,
    0x010: 0x5d1ed, 0x014: 0x5d216, 0x018: 0x5d23d, 0x01c: 0x5d23d,
}
CSTART_POINTERS = {
    0x070: 0x10003, 0x080: 0x94480, 0x086: 0x9446c, 0x090: 0x94478,
    0x0a0: 0x944a3, 0x0a6: 0x944a4, 0x0c7: 0x94478, 0x0e0: 0x9446c,
    0x102: 0x94194, 0x119: 0x94478, 0x14d: 0x94198, 0x168: 0x94478,
    0x18e: 0x9449a, 0x194: 0x9449b, 0x19e: 0x601dd, 0x1a4: 0x9449d,
    0x1ab: 0x944a1, 0x1b3: 0x94478, 0x1b9: 0x3092f4, 0x1ee: 0x944a1,
    0x224: 0x94498, 0x22a: 0x9447c, 0x230: 0x94468, 0x236: 0x3092f4,
    0x23c: 0x999e4, 0x244: 0x9449a, 0x26a: 0x3092f4, 0x274: 0x94470,
    0x27a: 0x94474, 0x294: 0x5ff7c,
}
AUDIO_SERVICE_POINTERS = {
    0xb5: 0x96c14,
    0xc1: 0x96c10,
    0xca: 0x96c14,
    0xef: 0x96c1c,
    0x104: 0x96c0c,
    0x11d: 0x96c30,
    0x134: 0x96c30,
    0x148: 0x96c30,
    0x15f: 0x96c3c,
    0x16f: 0x96c40,
    0x1a1: 0x96c3c,
    0x1b1: 0x96c40,
    0x1b7: 0x96c3c,
    0x1c3: 0x96c40,
    0x1cf: 0x96c30,
    0x1dc: 0x96c30,
    0x1e9: 0x96c30,
    0x1f6: 0x96c30,
    0x216: 0x96c24,
    0x21f: 0x96c30,
    0x22f: 0x96c30,
    0x243: 0x96c28,
    0x24a: 0x96c2c,
    0x250: 0x96c30,
    0x256: 0x96c30,
    0x25e: 0x6bdb9,
    0x265: 0x96c48,
    0x26f: 0x96c20,
    0x282: 0x96c48,
    0x289: 0x96c18,
    0x291: 0x96c0c,
    0x2a5: 0x96c20,
    0x33e: 0x96c1c,
    0x35b: 0x96c1c,
    0x371: 0x96c18,
    0x38c: 0x96c1c,
    0x3df: 0x96c38,
    0x3e7: 0x6dcfd,
    0x3ee: 0x96c48,
    0x3fa: 0x96c14,
    0x43d: 0x96c48,
    0x45b: 0x96c48,
    0x463: 0x96c48,
}






SAVE_PREVIEW_PARTS = (
    ('render_save_slot_preview', 236034, 24),
    ('save_preview_asm_39a65', 236133, 6),
    ('save_preview_asm_39a95', 236181, 6),
    ('save_preview_asm_39ac1', 236225, 6),
    ('save_preview_asm_39aed', 236269, 6),
    ('save_preview_asm_39b1e', 236318, 6),
    ('save_preview_asm_39b52', 236370, 6),
    ('save_preview_asm_39b8b', 236427, 10),
    ('save_preview_asm_39c3d', 236605, 8),
)
SAVE_PREVIEW_POINTERS = {236047: 2636952, 236081: 539898, 236089: 929580, 236098: 2637997, 236108: 707244, 236114: 2637997, 236121: 896412, 236127: 1011900, 236142: 707244, 236149: 539898, 236158: 896348, 236165: 707308, 236171: 1011900, 236190: 707308, 236197: 539898, 236206: 896284, 236213: 707180, 236219: 1011900, 236234: 707180, 236241: 539898, 236250: 929676, 236257: 707116, 236263: 1011900, 236278: 707116, 236287: 539898, 236297: 896540, 236304: 707372, 236312: 1011900, 236327: 539898, 236335: 929932, 236343: 657916, 236361: 1011900, 236380: 657916, 236389: 539898, 236397: 896252, 236430: 535524, 236440: 1040106, 236448: 1040104, 236455: 539898, 236470: 896143, 236482: 896140, 236492: 896142, 236499: 896141, 236509: 896252, 236528: 3130300, 236535: 535524, 236547: 539898, 236555: 929580, 236564: 2637997, 236580: 2047936, 236594: 2047936}

PATH_TARGET_PARTS = (
    ('path_target_asm_19c92', 105618, 6),
    ('path_target_asm_19cc9', 105673, 9),
    ('path_target_asm_19cd9', 105689, 6),
    ('path_target_asm_19ce3', 105699, 6),
    ('path_target_asm_19d07', 105735, 4),
    ('path_target_asm_19d0e', 105742, 11),
    ('path_target_asm_19d33', 105779, 2),
    ('path_target_asm_19d3f', 105791, 7),
    ('path_target_asm_19d47', 105799, 2),
    ('path_target_asm_19d4a', 105802, 9),
    ('path_target_asm_19d60', 105824, 4),
    ('path_target_asm_19d6f', 105839, 6),
    ('path_target_asm_19d8c', 105868, 6),
    ('path_target_c_waypoint_index_19ed5', 106197, 3),
    ('path_target_asm_19ed8', 106200, 4),
    ('path_target_c_waypoint_scale_19edc', 106204, 3),
    ('path_target_asm_19edf', 106207, 17),
    ('path_target_c_waypoint_sector_19ef0', 106224, 3),
    ('path_target_asm_19ef6', 106230, 2),
    ('path_target_asm_19efd', 106237, 4),
    ('path_target_asm_19f08', 106248, 3),
    ('path_target_c_origin_sector_19f10', 106256, 5),
    ('path_target_asm_19f1b', 106267, 4),
    ('path_target_asm_19f21', 106273, 1),
    ('path_target_asm_19f26', 106278, 7),
    ('path_target_asm_19f31', 106289, 2),
    ('path_target_asm_19f38', 106296, 4),
    ('path_target_asm_19f5b', 106331, 6),
    ('path_target_asm_19f64', 106340, 14),
    ('path_target_asm_19f91', 106385, 2),
    ('path_target_asm_19f97', 106391, 5),
    ('path_target_asm_19fa4', 106404, 13),
)
PATH_TARGET_POINTERS = {105630: 2637984, 105640: 2637988, 105647: 2638008, 105713: 3130276, 105745: 3130276, 105794: 3130280, 105831: 3130280, 105974: 525016, 106000: 525049, 106125: 525093, 106151: 525127, 106244: 3130280, 106281: 3130280}

PATH_MOVEMENT_PARTS = (
    ('path_movement_asm_19809', 104457, 1),
    ('path_movement_asm_1980b', 104459, 1),
    ('path_movement_asm_19810', 104464, 1),
    ('path_movement_asm_19829', 104489, 6),
    ('path_movement_asm_19831', 104497, 11),
    ('path_movement_asm_1988b', 104587, 4),
    ('path_movement_asm_1989f', 104607, 4),
    ('path_movement_asm_198a9', 104617, 2),
    ('path_movement_asm_198ae', 104622, 2),
    ('path_movement_asm_198b7', 104631, 2),
    ('path_movement_asm_198c2', 104642, 2),
    ('path_movement_asm_198c7', 104647, 6),
    ('path_movement_asm_198d9', 104665, 2),
    ('path_movement_asm_198dd', 104669, 2),
    ('path_movement_asm_198e8', 104680, 5),
    ('path_movement_asm_19919', 104729, 4),
    ('path_movement_asm_1991f', 104735, 2),
    ('path_movement_asm_19926', 104742, 9),
    ('path_movement_asm_19933', 104755, 4),
    ('path_movement_asm_1993a', 104762, 2),
    ('path_movement_asm_19941', 104769, 9),
    ('path_movement_asm_19967', 104807, 24),
    ('path_movement_c_offset_1997f', 104831, 6),
    ('path_movement_c_offset_199a1', 104865, 6),
    ('path_movement_asm_199c7', 104903, 7),
    ('path_movement_asm_199d2', 104914, 2),
    ('path_movement_asm_199e1', 104929, 16),
    ('path_movement_asm_199f2', 104946, 3),
    ('path_movement_asm_19a0d', 104973, 4),
    ('path_movement_c_offset_19a11', 104977, 6),
    ('path_movement_c_offset_19a33', 105011, 6),
    ('path_movement_asm_19a47', 105031, 2),
    ('path_movement_asm_19a59', 105049, 9),
    ('path_movement_asm_19a64', 105060, 2),
    ('path_movement_asm_19a7c', 105084, 2),
    ('path_movement_asm_19a82', 105090, 3),
    ('path_movement_asm_19a86', 105094, 8),
    ('path_movement_asm_19a92', 105106, 2),
    ('path_movement_asm_19aa0', 105120, 2),
    ('path_movement_asm_19aad', 105133, 2),
    ('path_movement_asm_19aba', 105146, 2),
    ('path_movement_asm_19ac6', 105158, 10),
    ('path_movement_asm_19b0a', 105226, 7),
    ('path_movement_asm_19b16', 105238, 17),
    ('path_movement_asm_19b29', 105257, 1),
    ('path_movement_asm_19b2f', 105263, 2),
    ('path_movement_asm_19b40', 105280, 4),
    ('path_movement_asm_19b58', 105304, 17),
    ('path_movement_asm_19beb', 105451, 8),
    ('path_movement_c_guard_19bf3', 105459, 3),
    ('path_movement_asm_19bf8', 105464, 7),
)
PATH_MOVEMENT_POINTERS = {104465: 985564, 104476: 1057472, 104482: 2637984, 104535: 1026452, 104543: 2818208, 104566: 2818208, 104573: 1026452, 104744: 1026452, 104771: 1026452, 104787: 1058474, 104800: 1058474, 104809: 1058474, 104848: 2818208, 104881: 2818208, 104994: 2818208, 105027: 2818208, 105190: 1057472, 105203: 1058975, 105215: 1057472, 105229: 1058975, 105241: 1026452, 105251: 1058975, 105272: 1057472, 105315: 1057472, 105337: 1026452, 105344: 2818208, 105375: 1026452, 105382: 2818208, 105508: 2572320, 105540: 3130280, 105547: 1020436}

INITIALIZE_VESA_PREFIX_POINTERS = {
        0x11: 0x93ff4,
        0x24: 0x26c2a0,
        0x2a: 0x93ff4,
        0x2f: 0x819e2,
        0x52: 0x26c2a0,
        0x70: 0x819e7,
        0x75: 0x26c2a0,
        0x83: 0x819ec,
        0x95: 0x26c2ae,
        0x9b: 0x26c2ae,
        0xae: 0x26c720,
    }
INITIALIZE_VESA_SUFFIX_POINTERS = {
        0x1: 0x26c720,
        0x7: 0x306b68,
        0xd: 0x306b7c,
        0x72: 0x306b64,
        0x88: 0x306b78,
        0x13c: 0x93ff5,
        0x147: 0x93ff9,
        0x16b: 0x306b78,
        0x172: 0x30811a,
        0x177: 0x308116,
        0x17d: 0x306b60,
        0x18d: 0x306b7c,
        0x192: 0x306b84,
        0x197: 0x306b64,
        0x1a1: 0x306b70,
        0x1a6: 0x306b58,
        0x1ad: 0x306b74,
        0x1b2: 0x306b78,
        0x1ba: 0x306b58,
        0x1c3: 0x26c5a0,
        0x1c9: 0x306b70,
        0x223: 0x306b5c,
        0x22b: 0x306b5c,
        0x237: 0x306b5c,
        0x243: 0x306b5c,
        0x24f: 0x306b5c,
        0x25b: 0x306b5c,
        0x267: 0x306b5c,
        0x273: 0x306b60,
        0x289: 0x306b78,
        0x29c: 0x306b84,
        0x2a2: 0x306b70,
        0x2a8: 0x306b74,
        0x2af: 0x306b64,
        0x2b6: 0x306b7c,
        0x2c0: 0x306b70,
        0x2c5: 0x93ff0,
        0x2cb: 0x306b84,
        0x2d0: 0x306b74,
        0x2d6: 0x306b78,
        0x2df: 0x306b84,
        0x2e8: 0x306b54,
        0x2f7: 0x306b64,
        0x30c: 0x306b70,
        0x314: 0x26c49c,
        0x325: 0x26c49e,
        0x32b: 0x306b78,
        0x345: 0x819fd,
    }
_vesa_c_start, _vesa_c_end = 0x2ae, 0x2d4
_vesa_c_fixups = {0x2af, 0x2b6, 0x2c0, 0x2c5, 0x2cb, 0x2d0}
if {site for site in INITIALIZE_VESA_SUFFIX_POINTERS
        if _vesa_c_start <= site < _vesa_c_end} != _vesa_c_fixups:
    raise ValueError('Unexpected VESA software-framebuffer fixups')
INITIALIZE_VESA_MIDDLE_POINTERS = {
    site: target for site, target in INITIALIZE_VESA_SUFFIX_POINTERS.items()
    if site < _vesa_c_start
}
INITIALIZE_VESA_SUFFIX_POINTERS = {
    site - _vesa_c_end: target
    for site, target in INITIALIZE_VESA_SUFFIX_POINTERS.items()
    if site >= _vesa_c_end
}
INITIALIZE_VESA_PARTS = (
    ('initialize_vesa_mode_prefix', 0x43d0c, 0xb2, INITIALIZE_VESA_PREFIX_POINTERS),
    ('initialize_vesa_mode_middle', 0x43dd9, 0x2ae, INITIALIZE_VESA_MIDDLE_POINTERS),
    ('initialize_vesa_mode_suffix', 0x440ad, 0x8f, INITIALIZE_VESA_SUFFIX_POINTERS),
)
INITIALIZE_VESA_GROUP_PARTS = tuple(
    (name, address, size) for name, address, size, _ in INITIALIZE_VESA_PARTS)

ROUTINES = [
    ('allocate_video_dos_memory_tail', 'fate/allocate_video_dos_memory.asm', 'allocate_video_dos_memory_tail.bin', 0x43ad5, 83,
     {27: 0x93fec, 61: 0x93fec}),
    ('map_video_memory', 'fate/map_video_memory.asm', 'map_video_memory.bin', 0x43b71, 411,
     {53: 0x8195f, 194: 0x8197d, 245: 0x306b58, 254: 0x306b58, 299: 0x819a1, 380: 0x819c1}),
    *((name, 'fate/initialize_vesa_mode.asm', 'initialize_vesa_mode.bin', address, size, expected)
      for name, address, size, expected in INITIALIZE_VESA_PARTS),
    ('initialize_ipx', 'fate/initialize_ipx.asm', 'initialize_ipx.bin', 0x41694, 945,
     {61: 0x20fdc0, 70: 0x818fe, 84: 0x20fdc0, 90: 0x20fde4, 99: 0x20fde0, 108: 0x20fdd4, 117: 0x20fdac, 126:
      0x20fda0, 138: 0x20fd98, 150: 0x20fda4, 164: 0x20fd9c, 172: 0x20fdc0, 178: 0x20fdb0, 193: 0x20fdb8, 201:
      0x20fdec, 207: 0x20fda8, 215: 0x20fdb0, 221: 0x20fdb4, 226: 0x93e66, 245: 0x93e64, 261: 0x93e64, 289:
      0x20fd9c, 321: 0x20fdc4, 327: 0x20fd9c, 337: 0x93e64, 342: 0x20fdce, 349: 0x93e64, 357: 0x20fdcf, 362:
      0x20fd9c, 404: 0x20fe0c, 414: 0x20fdc4, 422: 0x20fe30, 432: 0x20fde4, 441: 0x20fde0, 450: 0x20fdb8, 460:
      0x20fda8, 481: 0x206d39, 487: 0x206e49, 507: 0x20f6d8, 528: 0x20f6f8, 536: 0x206cb8, 555: 0x20fdd4, 574:
      0x20fde4, 590: 0x20fdb0, 596: 0x20fdc0, 601: 0x20fde4, 611: 0x20fdb0, 617: 0x20fdc0, 627: 0x20fde4, 635:
      0x20fde4, 641: 0x20fdec, 650: 0x20fdec, 655: 0x20fde4, 666: 0x20fde4, 672: 0x93e64, 682: 0x93e64, 692:
      0x20fde4, 700: 0x20fde4, 709: 0x20fde4, 719: 0x20fdd4, 725: 0x20fdc0, 730: 0x20fde4, 741: 0x20fdd4, 747:
      0x20fdc0, 752: 0x20fde4, 763: 0x20fde4, 769: 0x20fdec, 777: 0x20fdec, 787: 0x20fde4, 795: 0x20fde4, 804:
      0x20fde4, 814: 0x20fda0, 820: 0x20fdc0, 825: 0x20fde4, 835: 0x20fda0, 841: 0x20fdc0, 851: 0x20fde4, 859:
      0x20fde4, 865: 0x20fdec, 874: 0x20fdec, 879: 0x20fde4, 890: 0x20fde4, 899: 0x20fde4, 911: 0x20fde4}),
    ('main_menu_resume_jump', 'fate/main_menu_resume.asm', 'main_menu_resume.bin', 0x3a300, 2,
     {}),
    *((name, 'fate/render_save_slot_preview.asm', 'render_save_slot_preview.bin', address, size,
       {site-address: target for site,target in SAVE_PREVIEW_POINTERS.items() if address <= site < address+size})
      for name,address,size in SAVE_PREVIEW_PARTS),
    ('run_menu_loop_entry', 'fate/run_menu_loop.asm', 'run_menu_loop.bin', 0x3963b, 17, {}),
    ('menu_entries_entry', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232131, 3, {}),
    ('menu_entries_asm_38bdb', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232411, 2, {}),


    ('menu_entries_asm_38c21', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232481, 4, {}),
    ('draw_menu_entries_asm_38c30', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232496, 2, {}),
    ('draw_menu_entries_asm_38c34', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232500, 6, {}),
    ('menu_entries_asm_38c40', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232512, 2, {}),
    ('menu_entries_asm_38c47', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232519, 2, {}),
    ('menu_entries_asm_38c4f', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232527, 2, {}),
    ('menu_entries_asm_38c60', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232544, 2, {}),
    ('draw_menu_entries_asm_38c7c', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232572, 2, {}),
    ('menu_entries_asm_38c92', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232594, 2, {}),
    ('menu_entries_asm_38c99', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232601, 22, {4: 601564}),
    ('draw_menu_entries_asm_38cb3', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232627, 8, {}),
    ('draw_menu_entries_asm_38cc3', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232643, 65, {53: 602446}),
    ('draw_menu_entries_asm_38d0c', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232716, 2, {}),
    ('draw_menu_entries_asm_38d15', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232725, 2, {}),
    ('draw_menu_entries_asm_38d34', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232756, 3, {}),
    ('draw_menu_entries_asm_38d58', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232792, 2, {}),
    ('draw_menu_entries_asm_38d5e', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232798, 24, {20: 232100}),
    ('menu_entries_asm_38d95', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232853, 4, {}),
    ('menu_entries_asm_38dd7', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232919, 4, {}),
    ('menu_entries_asm_38de6', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232934, 2, {}),
    ('menu_entries_asm_38df9', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232953, 18, {}),
    ('menu_entries_asm_38e11', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 232977, 14, {3: 601612}),
    ('draw_menu_entries_asm_38e2a', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233002, 4, {}),
    ('draw_menu_entries_asm_38e31', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233009, 25, {16: 601588}),
    ('draw_menu_entries_asm_38e4c', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233036, 6, {}),
    ('draw_menu_entries_asm_38e58', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233048, 6, {}),
    ('draw_menu_entries_asm_38e62', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233058, 2, {}),
    ('draw_menu_entries_asm_38e65', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233061, 2, {}),
    ('draw_menu_entries_asm_38e72', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233074, 16, {12: 601588}),
    ('draw_menu_entries_asm_38e85', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233093, 4, {}),
    ('draw_menu_entries_asm_38e8f', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233103, 4, {}),
    ('draw_menu_entries_asm_38e97', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233111, 2, {}),
    ('draw_menu_entries_asm_38e9a', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233114, 2, {}),
    ('draw_menu_entries_asm_38ea7', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233127, 5, {}),
    ('menu_entries_asm_38eb5', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233141, 4, {}),
    ('menu_entries_asm_38ed0', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233168, 4, {}),
    ('menu_entries_asm_38ee0', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233184, 4, {}),
    ('menu_entries_asm_38ef8', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233208, 7, {3: 601600}),
    ('menu_entries_asm_38f3f', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233279, 4, {}),
    ('menu_entries_asm_38f48', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233288, 3, {}),


    ('draw_menu_entries_asm_38fa4', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233380, 4, {}),
    ('menu_entries_asm_3900c', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233484, 4, {}),
    ('menu_entries_asm_39020', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233504, 4, {}),
    ('menu_entries_asm_39026', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233510, 4, {}),
    ('menu_entries_asm_3902c', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233516, 5, {1: 527599}),
    ('menu_entries_asm_39033', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233523, 5, {1: 527603}),








    ('draw_menu_entries_asm_390a8', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 233640, 20, {}),
    *((name, 'fate/draw_map_overlays.asm', 'draw_map_overlays.bin', address, size,
       {site + 0x3279b - address: target for site, target in MAP_OVERLAY_POINTERS.items()
        if address <= site + 0x3279b < address + size})
      for name, address, size in MAP_OVERLAY_PARTS),
    ('keyboard_interrupt', 'fate/keyboard_interrupt.asm', 'keyboard_interrupt.bin', 0x2f27e, 336,
     {24: 0xff876, 29: 0xff87a, 40: 0xff876, 51: 0xff875, 56: 0xff875, 69: 0xff875, 82: 0xff876, 102: 0xff879,
      113: 0xff87a, 119: 0xff876, 130: 0xff876, 144: 0xff876, 150: 0xff879, 157: 0xff875, 164: 0xff875, 170:
      0xe793c, 184: 0xff875, 192: 0xe793c, 199: 0xff878, 205: 0xff875, 211: 0xe78fc, 218: 0xff878, 228: 0xe78fc,
      235: 0xff876, 243: 0xff879, 250: 0xff875, 257: 0xff875, 265: 0xe793c, 272: 0xff878, 278: 0xff875, 284:
      0xe78fc, 291: 0xff878, 303: 0xe78fc, 308: 0xff878, 317: 0xff878, 324: 0xff879}),
    ('render_gameplay_frame', 'fate/gameplay_frame.asm', 'gameplay_frame.bin', 0x2c48d, 3376,
     {53: 0xf70bc, 70: 0xdad9c, 77: 0xacaac, 83: 0xf70bc, 98: 0xacaac, 105: 0xacaec, 114: 0xdad5c, 120: 0xf70bc,
      139: 0xacaec, 146: 0xaca6c, 155: 0xdad1c, 161: 0xf70bc, 180: 0xaca6c, 193: 0xe2f8c, 200: 0xaca2c, 206:
      0xf70bc, 221: 0xaca2c, 228: 0xacb2c, 237: 0xdae1c, 243: 0xf70bc, 262: 0xacb2c, 272: 0xe308c, 289: 0xa09fc,
      302: 0xf70bc, 321: 0xa09fc, 331: 0xe2f1c, 351: 0x93ce0, 366: 0x83c98, 380: 0x3091db, 396: 0x21028a, 406:
      0xe772c, 414: 0x20fd78, 428: 0xe772c, 436: 0xdad9c, 443: 0xdad5c, 454: 0x93ce0, 483: 0x21028a, 494:
      0xe772c, 516: 0xdad5c, 523: 0xdad9c, 600: 0xe78bc, 606: 0xdad9c, 612: 0xacaac, 620: 0xdad5c, 626: 0xacaec,
      634: 0xdad1c, 640: 0xaca6c, 650: 0xe308c, 658: 0xa09fc, 666: 0xe2f8c, 672: 0xaca2c, 694: 0x20fd78, 709:
      0x21028a, 718: 0xe78bc, 728: 0xe78bc, 738: 0xe78bc, 746: 0x20fd78, 768: 0xe78bc, 780: 0xe772c, 802:
      0x21028a, 810: 0xe772c, 818: 0x20fd78, 831: 0x21028a, 846: 0xe772c, 864: 0x93ce0, 869: 0x307e90, 875:
      0x307e8c, 881: 0x307e8c, 897: 0x307e90, 936: 0x2c43d, 994: 0x307e90, 1007: 0x307e8c, 1038: 0x307e90, 1052:
      0x307e8c, 1089: 0x2c44d, 1316: 0xdacfc, 1361: 0xdacfc, 1368: 0xe308c, 1376: 0xe2f8c, 1383: 0xdad1c, 1391:
      0xdad9c, 1398: 0xdad5c, 1410: 0xdad5c, 1417: 0xdad9c, 1440: 0x20fd78, 1463: 0x83be8, 1473: 0x83ce8, 1488:
      0x283c98, 1494: 0x279c9e, 1503: 0x279c9e, 1513: 0x283c98, 1541: 0x83ce8, 1563: 0x83ce8, 1607: 0x83ce8,
      1637: 0x2713a0, 1647: 0x278020, 1656: 0x2713a0, 1664: 0x278020, 1675: 0x83cfa, 1683: 0xe304c, 1696:
      0x306b9c, 1709: 0x306b98, 1725: 0x307e7c, 1742: 0x2720ec, 1758: 0x2740ec, 1791: 0x306b90, 1797: 0xe31dc,
      1823: 0x278020, 1830: 0x2720ec, 1846: 0xdacfc, 1902: 0x83ce8, 1916: 0x306b90, 1922: 0x306b98, 1929:
      0x306b94, 1936: 0x306b9c, 1946: 0x83ce8, 1991: 0x279c9e, 1999: 0x83cfa, 2007: 0xe304c, 2020: 0x306b9c,
      2029: 0x306b98, 2041: 0x307e7c, 2058: 0x2720ec, 2072: 0x306b90, 2104: 0x278020, 2111: 0x2720ec, 2120:
      0x306b90, 2127: 0x306b98, 2133: 0x306b94, 2141: 0x83cfa, 2150: 0xdacfc, 2156: 0x306b9c, 2176: 0x2fc3bc,
      2208: 0x82be6, 2221: 0x92c2e, 2229: 0x307e88, 2234: 0x92c2e, 2257: 0x92c32, 2268: 0x306b90, 2275:
      0x306b98, 2282: 0x306b94, 2289: 0x306b9c, 2301: 0x82be6, 2333: 0x307e88, 2339: 0x92c2e, 2351: 0x92c32,
      2356: 0x307e88, 2361: 0x92c2e, 2372: 0x82be6, 2379: 0x92c32, 2385: 0x92c2e, 2396: 0x82be4, 2406: 0xfdeea,
      2414: 0xfdee8, 2421: 0x83cfa, 2436: 0xdac8f, 2448: 0xdac8c, 2458: 0xdac8e, 2466: 0xdacfc, 2475: 0xdac8d,
      2492: 0x2fc3bc, 2499: 0x82be4, 2511: 0x93651, 2517: 0xe793c, 2528: 0xe793c, 2534: 0x83be5, 2540: 0x83be5,
      2555: 0x82265, 2580: 0xe7e3c, 2598: 0x93bc0, 2607: 0x306b90, 2613: 0x306b98, 2620: 0x306b94, 2627:
      0x306b9c, 2669: 0x93bc0, 2674: 0x26cdc4, 2690: 0x26cdc4, 2698: 0x280128, 2703: 0x26cdc4, 2726: 0xdacfc,
      2737: 0x26c6a0, 2745: 0xdacfc, 2788: 0xe2f1c, 2799: 0xfded8, 2827: 0xe2f1c, 2883: 0xff874, 2922: 0xfaa70,
      2932: 0x9df6c, 2950: 0xff874, 2964: 0x9df6c, 2974: 0x9df6c, 2982: 0xff874, 3025: 0x9df6c, 3048: 0xff874,
      3061: 0x307e88, 3067: 0xf709c, 3077: 0xff874, 3084: 0x93ce0, 3099: 0x83cfa, 3106: 0x93ce2, 3124: 0x21028a,
      3131: 0x83cfa, 3154: 0x20fd78, 3172: 0x80570, 3177: 0x9df6c, 3192: 0x9df6c, 3197: 0x9df6c, 3208: 0x307e90,
      3241: 0x83cda, 3261: 0x80584, 3279: 0x93cdc, 3299: 0x80591, 3316: 0xf7108, 3322: 0x307e88, 3340: 0xe797b,
      3351: 0xe797b, 3357: 0x83ce8}),
    ('update_player_motion', 'fate/player_motion.asm', 'player_motion.bin', 0x2b3ed, 4176,
     {24: 0xdac8f, 38: 0xf09bc, 59: 0xdacfc, 80: 0xf093c, 88: 0xdad1c, 94: 0xf097c, 106: 0xdad5c, 117: 0xdad9c,
      129: 0xef87c, 135: 0xe30ac, 143: 0xe2f2c, 155: 0x2840c0, 162: 0x2840c2, 169: 0x2840c4, 181: 0xdac8d, 188:
      0xdac8c, 203: 0x8203e, 254: 0xdac8c, 270: 0xe308c, 290: 0x2b00a0, 297: 0xdac8c, 313: 0xe308c, 327:
      0x2b00a0, 352: 0xdac8d, 375: 0xe308c, 389: 0x2b00a0, 403: 0xe308c, 421: 0x2b00a0, 449: 0xdad1c, 462:
      0xdad5c, 468: 0xdacfc, 487: 0xdad9c, 513: 0xe2f2c, 523: 0x2840c0, 535: 0x2840c2, 544: 0xe2f2c, 556:
      0x2840c0, 563: 0x2840c2, 570: 0x2840c4, 605: 0xe30ac, 616: 0xe30ac, 633: 0xe2f2c, 648: 0xdacfc, 658:
      0xdad1c, 676: 0x2840ac, 689: 0x2840ac, 694: 0xdad5c, 699: 0xdad9c, 717: 0xf70b0, 722: 0xf70b4, 727:
      0xf70a8, 734: 0xdacfc, 740: 0xdad1c, 745: 0xf70a4, 751: 0xdad5c, 757: 0xdad9c, 769: 0xe2f2c, 778:
      0x2840ac, 796: 0xdac8e, 853: 0x105258, 864: 0x105258, 878: 0x105258, 885: 0x105258, 895: 0x10525a, 907:
      0x10525a, 943: 0xe308c, 953: 0xe308c, 960: 0xe308d, 978: 0x105258, 990: 0xfdef2, 1010: 0xe308c, 1020:
      0xe308c, 1027: 0xe308d, 1042: 0xe308d, 1048: 0xe319c, 1061: 0xf7118, 1066: 0xe793d, 1093: 0xe2f8c, 1106:
      0xe2f8c, 1131: 0xe2f8c, 1148: 0xe2f8c, 1160: 0xf70b4, 1167: 0xef89c, 1183: 0xdacfc, 1200: 0x2fc3c2, 1214:
      0xf70b0, 1236: 0xf70b4, 1244: 0xf70b4, 1259: 0xdad1c, 1285: 0xdacfc, 1295: 0xdad1c, 1318: 0xdad5c, 1334:
      0xdad9c, 1346: 0x9ba64, 1363: 0x9ba64, 1376: 0x9ba64, 1396: 0x9ba64, 1401: 0xdad5c, 1411: 0xdad9c, 1437:
      0x80548, 1449: 0xf70a4, 1463: 0xf70b4, 1469: 0xf70a4, 1485: 0xe319c, 1518: 0xf70b8, 1526: 0xe2edc, 1539:
      0xf70b4, 1545: 0xdad1c, 1582: 0xe2f4c, 1597: 0xe2f4c, 1613: 0xe2f4c, 1639: 0xf70b8, 1650: 0xe2edc, 1684:
      0xe2f4c, 1699: 0xe2f4c, 1715: 0xe2f4c, 1727: 0xf70b8, 1733: 0xe2edc, 1741: 0xdad1c, 1751: 0xe2f4c, 1774:
      0xe2f4c, 1782: 0xe2f4c, 1788: 0xe2f4c, 1799: 0xe2f4c, 1813: 0xe2f4c, 1827: 0xe2f4c, 1833: 0xdad1c, 1843:
      0xdacfc, 1859: 0x2fc3a8, 1865: 0xdad1c, 1881: 0xdad1c, 1887: 0xf097c, 1896: 0xf093c, 1909: 0xf097c, 1916:
      0xf09bc, 1925: 0xf097c, 1932: 0xf093c, 1938: 0xf093c, 1947: 0xf097c, 1957: 0xf093c, 1977: 0xf097c, 1982:
      0xf093c, 2002: 0xf093c, 2011: 0xef89c, 2018: 0xe2f4c, 2039: 0xf09bc, 2045: 0xef89c, 2054: 0xf70b4, 2069:
      0xdad1c, 2077: 0xdad1c, 2085: 0xe2f4c, 2094: 0xf70a4, 2109: 0xdad1c, 2119: 0xdad1c, 2125: 0xe2f4c, 2136:
      0xdacfc, 2150: 0x2fc3a8, 2167: 0xdad1c, 2175: 0xdad1c, 2186: 0xe2f1c, 2216: 0xdae1c, 2236: 0xdae1c, 2261:
      0xdae1c, 2283: 0xdae1c, 2304: 0xdad1c, 2310: 0xdad5c, 2316: 0xdad9c, 2323: 0xe2f2c, 2341: 0xe2f2c, 2351:
      0xe308c, 2358: 0x2840bc, 2364: 0xe319c, 2378: 0xdacfc, 2390: 0x309154, 2402: 0xdad5c, 2414: 0xdad9c, 2441:
      0x80552, 2460: 0xf70a4, 2466: 0xf70b4, 2480: 0xdad5c, 2490: 0xdad9c, 2516: 0x80552, 2546: 0x999e4, 2560:
      0xe319c, 2574: 0xfded6, 2584: 0x2b10ba, 2614: 0x999e4, 2624: 0x2b10b2, 2636: 0x2b10b2, 2647: 0x2b10b0,
      2659: 0x2b10b0, 2672: 0x999e4, 2704: 0xf70a0, 2712: 0xfded4, 2722: 0xdad1c, 2727: 0xfded6, 2734: 0xe308c,
      2739: 0xfded2, 2746: 0xdacfc, 2754: 0xdad5c, 2761: 0xdad9c, 2773: 0xfded2, 2785: 0xdacfc, 2800: 0x2fc3c4,
      2810: 0x2fc3c2, 2823: 0xfded2, 2830: 0xfded6, 2840: 0x2b10ba, 2856: 0x2b10b2, 2871: 0xdad5c, 2883:
      0xdad9c, 2910: 0x8055b, 2927: 0xfded6, 2934: 0xfded6, 2945: 0x999e4, 2952: 0x2b10b2, 2961: 0x2b10b0, 2976:
      0xdad5c, 2988: 0xdad9c, 3015: 0x8055b, 3032: 0xfded6, 3039: 0xfded6, 3050: 0x999e4, 3057: 0x2b10b0, 3069:
      0x999e4, 3079: 0x9ba44, 3092: 0x9ba44, 3102: 0x9ba44, 3124: 0x9ba44, 3129: 0xdad5c, 3139: 0xdad9c, 3165:
      0x8055b, 3195: 0xe306c, 3216: 0xfded2, 3239: 0x2fc3c4, 3259: 0xfded6, 3279: 0x2b10ba, 3295: 0x2b10bc,
      3319: 0xfded6, 3329: 0x2b10b2, 3348: 0xfded6, 3358: 0x2b10b2, 3367: 0xfded6, 3379: 0x2b10a8, 3385:
      0x2b10a0, 3394: 0x2b10a4, 3400: 0x2b10a0, 3406: 0x2b10a4, 3457: 0x80565, 3469: 0xfded4, 3491: 0x2840c6,
      3512: 0x2840c8, 3527: 0xfded4, 3537: 0x2840ae, 3556: 0x2840ae, 3575: 0xfded4, 3585: 0x2840ae, 3620:
      0xfded4, 3637: 0x2840ae, 3643: 0x2840c6, 3649: 0x2840c8, 3656: 0xfded4, 3665: 0x2840a0, 3675: 0x2840a4,
      3716: 0x80565, 3728: 0x93643, 3734: 0xe793c, 3748: 0x82be2, 3759: 0xe793c, 3766: 0x82be2, 3779: 0x82277,
      3789: 0x82bdc, 3798: 0x82bfc, 3808: 0x82be2, 3821: 0x82277, 3831: 0x82bdc, 3840: 0x82be2, 3849: 0x82277,
      3859: 0x82287, 3876: 0x82bdc, 3885: 0x9364f, 3891: 0xe793c, 3902: 0xe793c, 3909: 0x82be2, 3922: 0x82287,
      3932: 0x82bdc, 3941: 0x82be2, 3950: 0x82277, 3960: 0x82287, 3977: 0x82bdc, 3986: 0x93652, 3992: 0xe793c,
      4002: 0x92c28, 4013: 0x92c28, 4029: 0x8225f, 4037: 0x8225f, 4049: 0x8225f, 4068: 0x92c28, 4074: 0x82bdc,
      4085: 0xe306c, 4116: 0x82261, 4127: 0xe2f1c, 4135: 0xe2f1c, 4146: 0xe2f1c, 4162: 0xe306c}),
    ('update_board_environment', 'fate/board_environment_update.asm',
     'board_environment_update.bin', 0x2a56e, 3579,
     {11: 0x21028a, 28: 0xdacfc, 45: 0x2fc3c2, 57: 0x2fc3c4, 72: 0xdacfc, 91: 0x2fc3c2, 98: 0x2fc3c4, 112:
      0xdacfc, 129: 0x2fc3c2, 141: 0xdacfc, 148: 0xdacdc, 157: 0x2fc3c4, 179: 0xdacfc, 186: 0xdacdc, 206:
      0xff87e, 213: 0xdacfc, 231: 0x20fd78, 263: 0x9ccac, 272: 0xf70b8, 325: 0x2fc3b4, 332: 0x2fc3bc, 340:
      0x2fc3a0, 348: 0x2fc3a2, 381: 0x2b10b4, 398: 0xfdece, 412: 0x21028a, 430: 0xdacfc, 445: 0x2fc3c2, 457:
      0xdacfc, 464: 0xdacdc, 473: 0xe2f2c, 485: 0xe2f2c, 496: 0x2840a0, 503: 0xdad9c, 509: 0x2840a4, 516:
      0xdad5c, 522: 0x2840a8, 529: 0xdad1c, 536: 0x2840bc, 549: 0xe308c, 556: 0x2840b8, 562: 0x2840a8, 569:
      0xdacfc, 582: 0x20fd78, 611: 0x9cc8c, 633: 0x2fc3a0, 641: 0x2fc3a2, 663: 0xf70b8, 685: 0x2b10b8, 702:
      0xfdec4, 716: 0xf70b8, 724: 0x9ceec, 736: 0x2b10b9, 743: 0xfdecc, 759: 0x9cf6c, 769: 0x2840bc, 776:
      0x2840bd, 786: 0x2840bd, 793: 0xfdeca, 806: 0xf70b8, 822: 0x9d08c, 838: 0x2fc3be, 846: 0x2fc3bf, 853:
      0xfdec2, 874: 0x9d10c, 896: 0x2fc3a0, 904: 0x2fc3a2, 929: 0x9cc4c, 935: 0x2b10a0, 942: 0x9ce2c, 955:
      0x9cc4c, 975: 0x9cc6c, 981: 0x2b10a4, 988: 0x9ceac, 1001: 0x9cc6c, 1021: 0x9cc4c, 1027: 0x2b10a0, 1034:
      0x9cdec, 1047: 0x9cc4c, 1067: 0x9cc6c, 1073: 0x2b10a4, 1080: 0x9ce6c, 1093: 0x9cc6c, 1121: 0x9cc6c, 1129:
      0x9cc4c, 1135: 0x2b10a4, 1141: 0x2b10a0, 1189: 0xf70b8, 1204: 0x9cd2c, 1212: 0x2b00a0, 1224: 0x21028a,
      1236: 0x2fc3a8, 1258: 0xdacfc, 1268: 0x9cc4c, 1276: 0x9cc6c, 1283: 0xdad5c, 1290: 0xdad9c, 1303: 0xdad9c,
      1310: 0xdad5c, 1317: 0xdad1c, 1324: 0xdad9c, 1337: 0xe2f2c, 1349: 0xe2f2c, 1359: 0xe308c, 1366: 0x2840bc,
      1379: 0x20fd78, 1404: 0xfdec6, 1429: 0x9bafc, 1443: 0x9c12c, 1468: 0x9c12c, 1475: 0x9bafc, 1485: 0x9bcbc,
      1492: 0x9c12c, 1504: 0x9c83c, 1539: 0x9c43c, 1544: 0x80538, 1558: 0x9bafc, 1568: 0x9c12c, 1575: 0x9babc,
      1589: 0x9bafc, 1631: 0x9bb3c, 1639: 0x2b10a0, 1651: 0x9c12c, 1666: 0x9c83c, 1673: 0x9c43c, 1679: 0x9c83c,
      1685: 0x9c43c, 1706: 0x9bafc, 1719: 0x21028a, 1739: 0x9bc7c, 1746: 0xdacfc, 1795: 0x9c3fc, 1827: 0x9bb3c,
      1844: 0xdad5c, 1851: 0xdad9c, 1906: 0x9bafc, 1915: 0x9bafc, 1928: 0x9c12c, 1935: 0x9bafc, 1945: 0x9c12c,
      1972: 0x9bb3c, 1980: 0x2b10a0, 1992: 0x9c12c, 2002: 0x9c83c, 2009: 0x9c43c, 2015: 0x9c83c, 2021: 0x9c43c,
      2051: 0x9c12c, 2058: 0x9bcbc, 2065: 0x9c83c, 2075: 0x9c43c, 2103: 0x80538, 2117: 0x9bafc, 2126: 0x9babc,
      2140: 0x9bafc, 2177: 0x20fd78, 2202: 0x9bafc, 2239: 0x9bb3c, 2247: 0x2b10a0, 2259: 0x9bb3c, 2267:
      0x2b10a0, 2299: 0xfdebe, 2322: 0x9bab4, 2337: 0x2fc3a0, 2345: 0x2fc3a2, 2357: 0x9cc44, 2382: 0x9cc44,
      2400: 0x9cc44, 2424: 0x9c1fc, 2431: 0x9c2fc, 2438: 0x9ba94, 2445: 0x9baa4, 2482: 0xfdec0, 2508: 0x9a204,
      2534: 0x9bd1c, 2556: 0x2fc3a0, 2564: 0x2fc3a2, 2597: 0x2b10a0, 2603: 0x9bd0c, 2611: 0x2b10a4, 2617:
      0x9c11c, 2625: 0x2b10a0, 2631: 0x9bcfc, 2639: 0x2b10a4, 2645: 0x9a214, 2653: 0x9a204, 2659: 0x2b10a0,
      2697: 0x9bd1c, 2719: 0x2fc3a0, 2727: 0x2fc3a2, 2756: 0x9a204, 2762: 0x2b10a0, 2771: 0x2b10a0, 2793:
      0x30891e, 2805: 0x9a204, 2811: 0x2840a0, 2821: 0x279ca0, 2827: 0x2840a0, 2847: 0x9cc3c, 2861: 0x21028a,
      2881: 0xdacfc, 2891: 0x9bd1c, 2916: 0x9bd1c, 2934: 0x2fc3a8, 2941: 0x2fc3a8, 2958: 0x9bd0c, 2964: 0xdad9c,
      2976: 0xdad5c, 2982: 0x9c11c, 2990: 0xdad9c, 2996: 0x9bcfc, 3004: 0xdad5c, 3010: 0x9a214, 3018: 0x9a204,
      3024: 0xdad9c, 3030: 0xdad1c, 3044: 0xdad9c, 3050: 0xdad5c, 3056: 0xdad9c, 3063: 0xe2f2c, 3075: 0xe2f2c,
      3085: 0xe308c, 3092: 0x2840bc, 3105: 0x20fd78, 3133: 0x9a204, 3139: 0x9ba34, 3150: 0x9a204, 3162: 0x9a224,
      3172: 0x9c17c, 3178: 0x9ba34, 3251: 0x9a204, 3269: 0x9a204, 3278: 0x9a204, 3300: 0x9a204, 3309: 0x9a204,
      3324: 0x9a204, 3367: 0x9ba84, 3400: 0x9bd1c, 3415: 0x2fc3c4, 3434: 0x9ba84, 3443: 0x9ba84, 3458: 0x9a204,
      3464: 0x9ba84, 3474: 0x9a224, 3481: 0x9a224, 3496: 0x9a224, 3502: 0x9a204, 3512: 0x9a224, 3519: 0x9c16c,
      3525: 0x9a224, 3543: 0x9a224, 3549: 0x9a204, 3557: 0xfdebc}),
    ('initialize_environment', 'runtime/environment_init.asm', 'environment_init.bin', 0x6e6b9, 27,
     {0xa: 0x973d8, 0x17: 0x944a1}),
    ('square_root_extended', 'runtime/fpu_sqrt.asm', 'fpu_sqrt.bin', 0x6aae4, 204, {}),
    ('evaluate_polynomial_in_place', 'runtime/fpu_sqrt.asm', 'fpu_sqrt.bin', 0x6abb0, 32, {}),
    ('exp2_minus_one', 'runtime/fpu_exponential.asm', 'fpu_exponential.bin', 0x6a910, 468, {0x177: 0x6a8e8}),
    ('trig_reduce_and_evaluate', 'runtime/fpu_trig.asm', 'fpu_trig.bin', 0x6a6cc, 503, {0xe2: 0x6a6ba, 0x121: 0x6a660, 0x153: 0x6a606}),
    ('sine_extended', 'runtime/fpu_trig.asm', 'fpu_trig.bin', 0x6a8c3, 10, {}),
    ('cosine_extended', 'runtime/fpu_trig.asm', 'fpu_trig.bin', 0x6a8cd, 13, {}),
    ('tangent_extended', 'runtime/fpu_trig.asm', 'fpu_trig.bin', 0x6a8da, 13, {}),
    ('log2_one_plus', 'runtime/fpu_logarithm.asm', 'fpu_logarithm.bin', 0x6a3d8, 25, {}),
    ('log2_multiply', 'runtime/fpu_logarithm.asm', 'fpu_logarithm.bin', 0x6a3f1, 67, {}),
    ('log2_extended', 'runtime/fpu_logarithm.asm', 'fpu_logarithm.bin', 0x6a434, 465, {0xd5: 0x6a3b0, 0xec: 0x6a392}),
    ('dispatch_interrupt_registers', 'runtime/dos_interrupt_frames.asm', 'dos_interrupt_frames.bin', 0x67096, 56, {}),
    ('load_interrupt_registers', 'runtime/dos_interrupt_frames.asm', 'dos_interrupt_frames.bin', 0x670ce, 37, {0x6: 0x67174}),
    ('dispatch_interrupt_extended', 'runtime/dos_interrupt_frames.asm', 'dos_interrupt_frames.bin', 0x670f3, 77, {}),
    ('load_interrupt_extended', 'runtime/dos_interrupt_frames.asm', 'dos_interrupt_frames.bin', 0x67140, 52, {0xb: 0x67174}),
    ('service_audio_driver', 'runtime/audio_service.asm', 'audio_service.bin', 0x66b75, 1168, AUDIO_SERVICE_POINTERS),
    ('start_real_mode_audio_service', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66a2c, 108, {0xd: 0x96ba0, 0x3a: 0x96ba0, 0x43: 0x96ba0}),
    ('stop_real_mode_audio_service', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66a98, 77, {0xd: 0x96ba0, 0x3a: 0x96ba0}),
    ('map_audio_physical_region', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66ae5, 54, {}),
    ('free_audio_selector', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66b1b, 42, {}),
    ('driver_command_11', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66b45, 38, {}),
    ('copy_driver_record', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x668f5, 74, {0x10: 0x96b10, 0x19: 0x96b60, 0x3b: 0x96b10}),
    ('allocate_dos_paragraphs', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x669bd, 65, {}),
    ('probe_windows_driver_value', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x66822, 42, {}),
    ('read_driver_command_table', 'runtime/audio_driver_commands.asm', 'audio_driver_commands.bin', 0x666cb, 89, {}),
    ('release_dos_buffer', 'runtime/dpmi_audio_buffer.asm', 'dpmi_audio_buffer.bin', 0x66580, 43, {}),
    ('copy_far_driver_interface_raw', 'runtime/dpmi_audio_buffer.asm', 'dpmi_audio_buffer.bin', 0x665ab, 58, {}),
    ('copy_far_driver_interface', 'runtime/audio_far_interface.asm', 'audio_far_interface.bin', 0x665e5, 92, {}),
    ('read_driver_image', 'runtime/dos_segment_io.asm', 'dos_segment_io.bin', 0x6e666, 42, {}),
    ('write_segment_buffer', 'runtime/dos_segment_io.asm', 'dos_segment_io.bin', 0x6e690, 7, {}),
    ('allocate_driver_memory', 'runtime/dpmi_driver_memory.asm', 'dpmi_driver_memory.bin', 0x6640b, 172, {0x19: 0x96c00, 0x7d: 0x96c00, 0x8f: 0x96c00}),
    ('release_driver_memory', 'runtime/dpmi_driver_memory.asm', 'dpmi_driver_memory.bin', 0x664b7, 54, {}),
    ('get_driver_alias', 'runtime/dpmi_driver_memory.asm', 'dpmi_driver_memory.bin', 0x664ed, 93, {}),
    ('lock_memory_region', 'runtime/dpmi_region.asm', 'dpmi_region.bin', 0x66391, 61, {}),
    ('unlock_memory_region', 'runtime/dpmi_region.asm', 'dpmi_region.bin', 0x663ce, 61, {}),
    ('expand_dgroup', 'runtime/near_heap_growth.asm', 'near_heap_growth.bin', 0x65535, 324, {0x8: 0x9449a, 0x11: 0x9449b, 0x1a: 0x9449a, 0x30: 0x97494, 0x40: 0x9446c, 0x58: 0x9449a, 0x68: 0x9449c, 0x78: 0x9446c, 0x81: 0x9446c, 0xb5: 0x941b8}),
    ('resize_data_segment', 'runtime/dos_break.asm', 'dos_break.bin', 0x6b028, 194, {0xa: 0x94480, 0x12: 0x9449a, 0x90: 0x9449a, 0x9b: 0x9449b, 0xae: 0x9446c, 0xb4: 0x9446c}),
    ('sbrk_prefix', 'runtime/dos_break.asm', 'dos_break.bin', 0x6af69, 69,
     {0x9: 0x9449a, 0x12: 0x9449b, 0x1b: 0x9449a, 0x33: 0x9449a}),
    ('sbrk_suffix', 'runtime/dos_break.asm', 'dos_break.bin', 0x6afcb, 93,
     {0x47: 0x9446c, 0x4c: 0x9446c}),
    ('reduced_arctangent', 'runtime/fpu_reduced_atan.asm', 'fpu_reduced_atan.bin', 0x6a0a6, 355, {0x10a: 0x69f96}),
    ('evaluate_polynomial', 'runtime/fpu_polynomial.asm', 'fpu_polynomial.bin', 0x6abd0, 82, {}),
    ('evaluate_odd_polynomial', 'runtime/fpu_polynomial.asm', 'fpu_polynomial.bin', 0x6ac22, 72, {}),
    ('arctangent', 'runtime/fpu_atan.asm', 'fpu_atan.bin', 0x69ff0, 182, {}),
    ('pack_integer_with_sign_flag', 'runtime/fpu_integer_floor.asm', 'fpu_integer_floor.bin', 0x69ace, 5, {}),
    ('floor_extended_to_int32', 'runtime/fpu_integer_floor.asm', 'fpu_integer_floor.bin', 0x69ad3, 80, {}),
    ('partial_remainder', 'runtime/fpu_remainder.asm', 'fpu_remainder.bin', 0x6a209, 102, {}),
    ('reduce_significands', 'runtime/fpu_remainder.asm', 'fpu_remainder.bin', 0x6a26f, 123, {}),
    ('faddp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69182, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('fmulp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x691cd, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('dispatch_fcompp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69218, 8, {0x4: 0x69220}),
    ('fcompp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69240, 97, {0x1e: 0x67a9e, 0x2b: 0x67aa6, 0x38: 0x67a4e, 0x40: 0x67a52}),
    ('fsubrp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x692a1, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('fsubp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x692ec, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('fdivrp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69337, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('fdivp', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69382, 75, {0x15: 0x67a9e, 0x22: 0x67aa6, 0x2f: 0x67a4e, 0x37: 0x67a52}),
    ('dispatch_fnstsw', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x693cd, 8, {0x4: 0x693d5}),
    ('fpatan', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x693f5, 73, {0x8: 0x67a9e, 0x15: 0x67aa6, 0x22: 0x67a4e, 0x2a: 0x67a52}),
    ('fxtract', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x6943e, 101, {0x8: 0x67a50, 0x10: 0x67a52, 0x24: 0x67a9e}),
    ('fprem1', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x694a3, 42, {0x1d: 0x67af2}),
    ('frndint', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x694cd, 24, {}),
    ('fscale', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x694e5, 113, {0x6: 0x67a4e}),
    ('fnstsw_ax', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69556, 16, {}),
    ('dispatch_fucompp', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x68f86, 8, {0x4: 0x68f8e}),
    ('fucompp', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x68fae, 97, {0x1e: 0x67a9e, 0x2b: 0x67aa6, 0x38: 0x67a4e, 0x40: 0x67a52}),
    ('dispatch_fpu_control', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x6900f, 8, {0x4: 0x69017}),
    ('fnclex', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x69037, 12, {}),
    ('fadd_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69069, 21, {}),
    ('fmul_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x6907e, 21, {}),
    ('fsubr_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69093, 21, {}),
    ('fsub_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x690a8, 21, {}),
    ('fdivr_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x690bd, 21, {}),
    ('fdiv_sti_st0', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x690d2, 21, {}),
    ('ffree_sti', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x690e7, 31, {0x4: 0x67a9e, 0x11: 0x67aa6}),
    ('fst_sti', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69106, 44, {0x1e: 0x67a9e}),
    ('fucom_sti', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69132, 18, {}),
    ('fucomp_sti', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69144, 18, {}),
    ('fstp_sti', 'runtime/fpu_register_sti.asm', 'fpu_register_sti.bin', 0x69156, 44, {0x1e: 0x67a9e}),
    ('divide_extended', 'runtime/fpu_mul_div.asm', 'fpu_mul_div.bin', 0x697d3, 42, {}),
    ('divide_significands', 'runtime/fpu_mul_div.asm', 'fpu_mul_div.bin', 0x697fd, 427, {}),
    ('multiply_extended', 'runtime/fpu_mul_div.asm', 'fpu_mul_div.bin', 0x699a8, 42, {}),
    ('multiply_significands', 'runtime/fpu_mul_div.asm', 'fpu_mul_div.bin', 0x699d2, 252, {}),
    ('subtract_extended', 'runtime/fpu_add.asm', 'fpu_add.bin', 0x69566, 14, {}),
    ('add_extended', 'runtime/fpu_add.asm', 'fpu_add.bin', 0x69574, 42, {}),
    ('add_extended_stack', 'runtime/fpu_add.asm', 'fpu_add.bin', 0x6959e, 48, {}),
    ('add_significands', 'runtime/fpu_add.asm', 'fpu_add.bin', 0x695ce, 364, {}),
    ('dispatch_d9_math', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68e6e, 8, {0x4: 0x68e76}),
    ('fprem', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68e96, 42, {0x1d: 0x67af2}),
    ('fyl2xp1', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68ec0, 71, {0x8: 0x67a9e, 0x15: 0x67aa6, 0x22: 0x67a4e, 0x2a: 0x67a52}),
    ('fsqrt', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68f07, 13, {}),
    ('fsincos', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68f14, 88, {0x19: 0x67a50, 0x21: 0x67a52, 0x35: 0x67a9e}),
    ('fsin', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68f6c, 13, {}),
    ('fcos', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68f79, 13, {}),
    ('compare_extended', 'runtime/fpu_compare.asm', 'fpu_compare.bin', 0x6973a, 153, {}),
    ('dispatch_d9_stack', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68d64, 8, {0x4: 0x68d6c}),
    ('f2xm1', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68d8c, 13, {}),
    ('fyl2x', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68d99, 71, {0x8: 0x67a9e, 0x15: 0x67aa6, 0x22: 0x67a4e, 0x2a: 0x67a52}),
    ('fptan', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68de0, 76, {0xd: 0x67a50, 0x15: 0x67a52, 0x29: 0x67a9e}),
    ('fdecstp', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68e2c, 33, {0x4: 0x67a50, 0xc: 0x67a52}),
    ('fincstp', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68e4d, 33, {0x4: 0x67a4e, 0xc: 0x67a52}),
    ('classify_x87', 'runtime/fpu_classify.asm', 'fpu_classify.bin', 0x6a2ea, 167, {0x8: 0x67aa6, 0x45: 0x67aa0, 0x5c: 0x67aa4, 0x86: 0x67aa4}),
    ('dispatch_sign_test', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68ac8, 8, {0x4: 0x68ad0}),
    ('fchs', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68af0, 13, {}),
    ('fabs', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68afd, 13, {}),
    ('ftst', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68b0a, 49, {0x2: 0x67a44, 0xc: 0x67a48, 0x17: 0x67a4c}),
    ('fxam', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68b3b, 14, {}),
    ('dispatch_constant', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68b49, 8, {0x4: 0x68b51}),
    ('fld1', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68b71, 67, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldl2t', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68bb4, 45, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldl2t_suffix', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68bf4, 5, {}),
    ('fldl2e', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68bf9, 45, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldl2e_suffix', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68c39, 5, {}),
    ('fldpi', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68c3e, 45, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldpi_suffix', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68c7e, 5, {}),
    ('fldlg2', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68c83, 45, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldlg2_suffix', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68cc3, 5, {}),
    ('fldln2', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68cc8, 45, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fldln2_suffix', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68d08, 5, {}),
    ('fldz', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68d0d, 87, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e, 0x3c: 0x67a9e, 0x49: 0x67aa0}),
    ('skip_register_operation', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68984, 5, {}),
    ('dispatch_fnop', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68989, 8, {0x4: 0x68991}),
    ('fnop', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x689b1, 5, {}),
    ('fadd_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x689b6, 21, {}),
    ('fmul_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x689cb, 21, {}),
    ('fcom_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x689e0, 18, {}),
    ('fcomp_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x689f2, 18, {}),
    ('fsub_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68a04, 21, {}),
    ('fsubr_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68a19, 21, {}),
    ('fdiv_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68a2e, 21, {}),
    ('fdivr_st0_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68a43, 21, {}),
    ('fld_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68a58, 72, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fxch_sti', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68aa0, 40, {}),
    ('fiadd_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x68766, 33, {}),
    ('fimul_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x68787, 33, {}),
    ('ficom_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x687a8, 30, {}),
    ('ficomp_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x687c6, 30, {}),
    ('fisub_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x687e4, 33, {}),
    ('fisubr_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x68805, 33, {}),
    ('fidiv_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x68826, 33, {}),
    ('fidivr_m16int', 'runtime/fpu_word_memory.asm', 'fpu_word_memory.bin', 0x68847, 33, {}),
    ('reset_emulator', 'runtime/fpu_reset.asm', 'fpu_reset.bin', 0x69043, 38, {0x17: 0x67e50}),
    ('fadd_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x68507, 35, {}),
    ('fmul_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6852a, 35, {}),
    ('fcom_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6854d, 32, {}),
    ('fcomp_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6856d, 32, {}),
    ('fsub_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6858d, 35, {}),
    ('fsubr_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x685b0, 35, {}),
    ('fdiv_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x685d3, 35, {}),
    ('fdivr_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x685f6, 35, {}),
    ('fld_m80real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x68619, 71, {0x4: 0x67a50, 0xc: 0x67a52, 0x20: 0x67a9e}),
    ('fst_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6869e, 21, {}),
    ('fstp_m80real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x686b3, 30, {}),
    ('fstp_m64real', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x686d1, 21, {}),
    ('frstor', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x686e6, 71, {0x3a: 0x67a4e}),
    ('fnsave', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x6872d, 43, {0x1e: 0x67a4e}),
    ('fnstsw_m16', 'runtime/fpu_double_memory.asm', 'fpu_double_memory.bin', 0x68758, 14, {}),
    ('fiadd_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x6837b, 31, {}),
    ('fimul_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x6839a, 31, {}),
    ('ficom_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x683b9, 28, {}),
    ('ficomp_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x683d5, 28, {}),
    ('fisub_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x683f1, 31, {}),
    ('fisubr_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x68410, 31, {}),
    ('fidiv_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x6842f, 31, {}),
    ('fidivr_m32int', 'runtime/fpu_integer_memory.asm', 'fpu_integer_memory.bin', 0x6844e, 31, {}),
    ('extend_integer', 'runtime/fpu_extend_values.asm', 'fpu_extend_values.bin', 0x69b92, 70, {}),
    ('extend_double', 'runtime/fpu_extend_values.asm', 'fpu_extend_values.bin', 0x69bd8, 128, {}),
    ('pack_signed_integer', 'runtime/fpu_pack_integer.asm', 'fpu_pack_integer.bin', 0x69b23, 5, {}),
    ('pack_unsigned_integer', 'runtime/fpu_pack_integer.asm', 'fpu_pack_integer.bin', 0x69b28, 106, {}),
    ('round_to_integer', 'runtime/fpu_round_integer.asm', 'fpu_round_integer.bin', 0x69e63, 307, {0x45: 0x69de3, 0xa3: 0x69de3}),
    ('pack_single', 'runtime/fpu_pack_real.asm', 'fpu_pack_real.bin', 0x69c58, 127, {}),
    ('pack_double', 'runtime/fpu_pack_real.asm', 'fpu_pack_real.bin', 0x69cd7, 199, {}),
    ('fst_m32real', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x682d9, 17, {}),
    ('fstp_m32real', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x682ea, 17, {}),
    ('fldenv', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x682fb, 30, {}),
    ('fldcw', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x68319, 64, {0x15: 0x67e50, 0x27: 0x67fc0, 0x33: 0x67f84}),
    ('fnstenv', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x68359, 20, {}),
    ('fnstcw', 'runtime/fpu_single_memory.asm', 'fpu_single_memory.bin', 0x6836d, 14, {}),
    ('extend_single', 'runtime/fpu_extend_single.asm', 'fpu_extend_single.bin', 0x69d9e, 69, {}),
    ('round_single_significand', 'runtime/fpu_state.asm', 'fpu_state.bin', 0x67f84, 60, {}),
    ('round_double_significand', 'runtime/fpu_state.asm', 'fpu_state.bin', 0x67fc0, 50, {}),
    ('update_flags_and_pop', 'runtime/fpu_state.asm', 'fpu_state.bin', 0x67ff2, 82,
     {0xe: 0x67aee, 0x1b: 0x67a9e, 0x28: 0x67aa6, 0x35: 0x67a4e, 0x3d: 0x67a52}),
    ('update_condition_flags', 'runtime/fpu_state.asm', 'fpu_state.bin', 0x68044, 28, {0xe: 0x67aee}),
    ('signal_x87_exception', 'runtime/fpu_state.asm', 'fpu_state.bin', 0x68060, 78, {0x29: 0x944a5}),
    ('address_eax', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680ae, 6, {}),
    ('address_ecx', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680b4, 6, {}),
    ('address_edx', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680ba, 6, {}),
    ('address_ebx', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680c0, 6, {}),
    ('address_esp', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680c6, 8, {}),
    ('address_absolute', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680ce, 6, {}),
    ('address_esi', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680d4, 6, {}),
    ('address_edi', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x680da, 6, {}),
    ('address_esp_disp8', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x68100, 10, {}),
    ('address_ebp_disp8', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x6810a, 10, {}),
    ('address_esp_disp32', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x68148, 11, {}),
    ('address_ebp_disp32', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x68153, 11, {}),
    ('address_sib', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x68170, 56, {0x17: 0x67b5c}),
    ('skip_memory_operation', 'runtime/fpu_addressing.asm', 'fpu_addressing.bin', 0x681a8, 5, {}),
    ('emulate_x87_instruction', 'runtime/fpu_decoder.asm', 'fpu_decoder.bin', 0x67e50, 308,
     {0x4e: 0x67afc, 0x68: 0x97410, 0x82: 0x67bbc, 0xf3: 0x97410, 0x12f: 0x67cbc}),
    ('extender_exception_entry', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67dbc, 33, {}),
    ('alternate_exception_entry', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67de0, 74, {}),
    ('emulator_exception_entry', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67e2c, 35, {}),
    ('install_dpmi_emulator', 'runtime/fpu_extender.asm', 'fpu_extender.bin', 0x6ac6a, 202,
     {0x44: 0x9748d, 0x51: 0x30925c, 0x73: 0x81eb0, 0x8c: 0x67e2c, 0xba: 0x9748c}),
    ('remove_dpmi_emulator', 'runtime/fpu_extender.asm', 'fpu_extender.bin', 0x6ad34, 89,
     {7: 0x9748d, 0x31: 0x9748c}),
    ('probe_fpu', 'runtime/fpu_probe.asm', 'fpu_probe.bin', 0x6463b, 64,
     {3: 0x941a8, 0xd: 0x941a9, 0x2b: 0x94498, 0x34: 0x941a8, 0x3a: 0x941a9}),
    ('runtime_init', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x6439c, 48, {0x1f: 0x97490}),
    ('install_fpu_handler', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x643cc, 203,
     {0x2: 0x941a8, 0x9: 0x944f4, 0x12: 0x944f2, 0x19: 0x944f2, 0x31: 0x9449c,
      0x40: 0x9419a, 0x54: 0x9449a, 0x67: 0x67e2c, 0x78: 0x9449a, 0x95: 0x94194,
      0xa0: 0x9449a, 0xaa: 0x94198}),
    ('build_interrupt_gate', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x64497, 29, {2: 0x67e2c}),
    ('install_extender_vector', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x644b4, 77,
     {0xa: 0x944ec, 0x11: 0x944f0, 0x17: 0x9449a, 0x29: 0x67dbc, 0x39: 0x67e2c}),
    ('enable_extender_emulation', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x64501, 32,
     {4: 0x944ac, 0x10: 0x944ac, 0x17: 0x944ac}),
    ('runtime_fini', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x64521, 122,
     {2: 0x944f4, 0xe: 0x9449a, 0x14: 0x9449c, 0x32: 0x94194, 0x41: 0x944f2,
      0x52: 0x94198, 0x71: 0x944f4}),
    ('restore_extender_vector', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x6459b, 59,
     {8: 0x944ec, 0x10: 0x944f0, 0x19: 0x9449a, 0x30: 0x944f2}),
    ('restore_extender_emulation', 'runtime/fpu_startup.asm', 'fpu_startup.bin', 0x645d6, 33,
     {4: 0x944ac, 0x13: 0x944f2, 0x19: 0x944ac}),
    ('save_stack_selector', 'runtime/stack_checks.asm', 'stack_checks.bin', 0x67010, 8, {3: 0x96c50}),
    ('check_stack', 'runtime/stack_checks.asm', 'stack_checks.bin', 0x67018, 16, {}),
    ('check_stack_space', 'runtime/stack_checks.asm', 'stack_checks.bin', 0x6702b, 30,
     {0xa: 0x9447c, 0x17: 0x96c50}),
    ('report_stack_overflow', 'runtime/stack_checks.asm', 'stack_checks.bin', 0x67049, 15, {1: 0x96c52}),
    ('draw_graphics_span', 'runtime/graphics_span.asm', 'graphics_span.bin', 0x735c4, 182,
     {20: 0x309212, 27: 0x96c80, 46: 0x96c94, 56: 0x3091f6, 80: 0x96c97, 100: 0x96c99, 142: 0x3091f6, 149: 0x96c84, 163: 0x96c80, 169: 0x3091ec}),
    ('clip_graphics_line', 'runtime/graphics_line_clip.asm', 'graphics_line_clip.bin', 0x7376b, 349,
     {92: 0x30921a, 120: 0x30921c, 138: 0x309218, 166: 0x309216, 215: 0x30921a, 245: 0x30921c, 264: 0x309218, 294: 0x309216}),
    ('execute_graphics_line_kernel', 'runtime/graphics_line_kernel.asm', 'graphics_line_kernel.bin', 0x73988, 448,
     {101: 0x96c66}),
    ('replace_masked_byte', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73b60, 15, {}),
    ('replace_byte_run', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73b6f, 26, {}),
    ('and_masked_byte', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73b89, 12, {}),
    ('and_byte_run', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73b95, 16, {}),
    ('or_byte_run', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73bab, 16, {}),
    ('xor_byte_run', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73bc1, 16, {}),
    ('select_bitmap_replace', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73bd1, 23,
     {3: 0x999ac, 7: 0x73b60, 14: 0x999b0, 18: 0x73b6f}),
    ('select_bitmap_and', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73be8, 23,
     {3: 0x999ac, 7: 0x73b89, 14: 0x999b0, 18: 0x73b95}),
    ('select_bitmap_or', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73bff, 23,
     {3: 0x999ac, 7: 0x73ba5, 14: 0x999b0, 18: 0x73bab}),
    ('select_bitmap_xor', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73c16, 23,
     {3: 0x999ac, 7: 0x73bbb, 14: 0x999b0, 18: 0x73bc1}),
    ('blit_bitmap_bits', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73c2d, 157,
     {7: 0x73b48, 61: 0x73b4f, 68: 0x999ac, 89: 0x999ac, 111: 0x999b0, 125: 0x73b4f, 140: 0x999ac}),
    ('draw_clipped_patterned_line', 'runtime/graphics_draw_line.asm', 'graphics_draw_line.bin', 0x71c64, 171,
     {30: 0x96c9b, 138: 0x96c80}),
    ('dispatch_device_line_tail', 'runtime/graphics_draw_line.asm', 'graphics_draw_line.bin', 0x71d4d, 5, {}),
    ('dispatch_device_line_tail_after_c_branch', 'runtime/graphics_draw_line.asm', 'graphics_draw_line.bin',
     0x71d57, 69, {64: 0x3091f2}),
    ('dispatch_device_line_tail_after_pixel_shift', 'runtime/graphics_draw_line.asm', 'graphics_draw_line.bin',
     0x71da3, 33, {3: 0x3091f0, 13: 0x3091ec}),
    ('plot_xor', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dc4, 5, {}),
    ('plot_and', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dc9, 9, {}),
    ('plot_replace', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dd2, 12, {}),
    ('plot_or', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dde, 5, {}),
    ('shift_right_variable', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71de3, 9, {}),
    ('shift_right_one', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dec, 9, {}),
    ('shift_left_variable', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71df5, 9, {}),
    ('shift_left_one', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71dfe, 9, {}),
    ('step_cga_up', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e07, 32, {}),
    ('step_cga_up_alternate', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e27, 32, {}),
    ('read_mono_pixel', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e47, 15, {}),
    ('read_two_bit_pixel', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e56, 15, {}),
    ('blit_two_bit_with_action', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e65, 24, {}),
    ('blit_two_bit', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e7d, 14, {}),
    ('select_bitmap_action', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e9b, 16,
     {4: 0x96c9f, 12: 0x71e8b}),
    ('draw_mono_span', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x71ebb, 16, {}),
    ('draw_patterned_mono_span', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x71ecb, 148,
     {6: 0x96c95, 29: 0x96c9f, 37: 0x71eab, 93: 0x96c9f}),
    ('draw_two_bit_span', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x71f63, 27,
     {7: 0x71f5f}),
    ('draw_patterned_two_bit_span', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x71f7e, 219,
     {31: 0x71f5f, 47: 0x96c95, 76: 0x96c9f, 84: 0x71eab, 143: 0x96c9f}),
    ('scan_packed_pixels_left', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x72059, 44, {}),
    ('scan_mono_pixels_right', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x72085, 86, {}),
    ('scan_two_bit_pixels_right', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x720db, 91, {}),
    ('plot_planar_pixel', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x72241, 22, {}),
    ('read_even_planes', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x72257, 8, {}),
    ('read_interleaved_planes', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x7225f, 18, {}),
    ('read_four_planes', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x72271, 46, {}),
    ('write_interleaved_planes', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x7229f, 104, {}),
    ('write_even_planes', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x72307, 23, {}),
    ('write_four_planes', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x7231e, 22, {}),
    ('prepare_planar_write', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x72334, 33, {}),
    ('write_plane', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x72355, 96, {33: 0x96c9f}),
    ('write_plane_head', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x723b5, 86, {}),
    ('write_plane_tail', 'runtime/graphics_planar_write.asm', 'graphics_planar_write.bin', 0x7240b, 23, {}),
    ('capture_interleaved_planes', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x72422, 60, {}),
    ('capture_even_planes', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x7245e, 24, {}),
    ('capture_four_planes', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x72476, 23, {}),
    ('prepare_planar_capture', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x7248d, 18, {}),
    ('capture_plane', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x7249f, 46, {}),
    ('draw_planar_span', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x724cd, 113, {1: 0x7221b, 68: 0x96c9f}),
    ('draw_patterned_planar_span', 'runtime/graphics_planar_capture.asm', 'graphics_planar_capture.bin', 0x7253e, 185, {2: 0x7221b, 59: 0x96c95, 100: 0x96c95, 165: 0x96c95}),
    ('scan_interleaved_left', 'runtime/graphics_planar_scan.asm', 'graphics_planar_scan.bin', 0x725f7, 75, {}),
    ('scan_four_planes_left', 'runtime/graphics_planar_scan.asm', 'graphics_planar_scan.bin', 0x72646, 61, {}),
    ('scan_interleaved_right', 'runtime/graphics_planar_scan.asm', 'graphics_planar_scan.bin', 0x72683, 114, {}),
    ('scan_four_planes_right', 'runtime/graphics_planar_scan.asm', 'graphics_planar_scan.bin', 0x726f9, 107, {}),
    ('and_byte_pixel', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72764, 5, {}),
    ('replace_byte_pixel', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72769, 5, {}),
    ('read_byte_pixel', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72784, 6, {}),
    ('draw_byte_span', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x7279a, 30,
     {4: 0x96c9f, 20: 0x7278a}),
    ('draw_patterned_byte_span', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x727b8, 66,
     {14: 0x96c9f, 22: 0x7278a, 30: 0x96c95}),
    ('blit_byte_pixels', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x727fa, 46,
     {9: 0x96c9f, 25: 0x96c9f, 33: 0x7278a}),
    ('copy_byte_pixels', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72828, 9, {}),
    ('scan_byte_pixels_left', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72831, 35, {}),
    ('scan_byte_pixels_right', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72854, 22, {}),
    ('select_vbe_bank', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x7286a, 45,
     {3: 0x309249, 11: 0x309249, 21: 0x309248}),
    ('select_sequencer_bank', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72897, 123,
     {3: 0x309249, 11: 0x309249, 21: 0x309248, 85: 0x309249, 105: 0x309249}),
    ('select_graphics_controller_bank', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72912, 36,
     {3: 0x309249, 11: 0x309249}),
    ('select_indexed_b2_bank', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72936, 45,
     {3: 0x309249, 11: 0x309249}),
    ('select_segment_bank_3cd_shift3', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72963, 35,
     {3: 0x309249, 11: 0x309249}),
    ('select_segment_bank_3cd', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72986, 35,
     {3: 0x309249, 11: 0x309249}),
    ('select_segment_bank_3df', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x729a9, 35,
     {3: 0x309249, 11: 0x309249}),
    ('select_sequencer_0e_bank', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x729cc, 38,
     {3: 0x309249, 11: 0x309249}),
    ('select_extended_10_bank', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x729f2, 46,
     {3: 0x309249, 11: 0x309249, 19: 0x309248}),
    ('select_sequencer_06_bank', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72a20, 45,
     {3: 0x309249, 11: 0x309249}),
    ('select_crtc_35_bank', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72a4d, 51,
     {3: 0x309249, 11: 0x309249, 20: 0x309248}),
    ('step_banked_up_128', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72a8a, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_down_128', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72aa3, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_left', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72abc, 24,
     {10: 0x309249, 18: 0x3091e8}),
    ('step_banked_right', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72ad4, 24,
     {10: 0x309249, 18: 0x3091e8}),
    ('step_banked_up_640', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72aec, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_down_640', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72b05, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_up_800', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72b1e, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_down_800', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72b37, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_up_1024', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72b50, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('step_banked_down_1024', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72b69, 25,
     {11: 0x309249, 19: 0x3091e8}),
    ('draw_banked_span', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72b82, 49,
     {31: 0x309249, 39: 0x3091e8}),
    ('draw_patterned_banked_span', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72bb3, 56,
     {36: 0x309249, 44: 0x3091e8}),
    ('blit_banked_pixels', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72beb, 56,
     {36: 0x309249, 44: 0x3091e8}),
    ('capture_banked_pixels', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72c23, 54,
     {34: 0x309249, 42: 0x3091e8}),
    ('scan_banked_pixels_left', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72c59, 46,
     {30: 0x309249, 38: 0x3091e8}),
    ('scan_banked_pixels_right', 'runtime/graphics_banked_spans.asm', 'graphics_banked_spans.bin', 0x72c87, 54,
     {38: 0x309249, 46: 0x3091e8}),
    ('probe_video_adapter', 'runtime/graphics_adapter_probe.asm', 'graphics_adapter_probe.bin', 0x72ed2, 920,
     {13: 0x309236, 22: 0x309236, 57: 0x81efc, 68: 0x96d11, 75: 0x96cff, 119: 0x81f01, 130: 0x96d11, 137: 0x96cff,
      189: 0x96d11, 195: 0x96cff, 247: 0x81f0b, 328: 0x96d11, 335: 0x96cff, 385: 0x81f0f, 459: 0x96d11, 465: 0x96cff, 479: 0x96d11}),
    ('address_cga_two_bit_pixel', 'runtime/graphics_cga_pixels.asm', 'graphics_cga_pixels.bin', 0x7015e, 109,
     {44: 0x309226, 56: 0x3091f6, 63: 0x3091f0, 69: 0x3091f6, 75: 0x309228, 82: 0x3091ec}),
    ('set_extended_graphics_mode', 'runtime/graphics_extended_mode.asm', 'graphics_extended_mode.bin', 0x70774, 914,
     {29: 0x70744, 210: 0x309248, 229: 0x309248, 329: 0x309248, 341: 0x309248, 817: 0x309248, 826: 0x309248}),
    ('set_banked_graphics_mode', 'runtime/graphics_banked_mode.asm', 'graphics_banked_mode.bin', 0x70b1e, 497,
     {47: 0x96f48, 85: 0x971c8, 90: 0x3091e8, 104: 0x309249, 126: 0x70b06, 136: 0x96d0d, 143: 0x96cfd,
      178: 0x309200, 187: 0x309202, 204: 0x96d0d, 211: 0x96cfd, 246: 0x309200, 255: 0x309202, 272: 0x96d0d,
      279: 0x96cfd, 314: 0x309200, 323: 0x309202, 340: 0x96d0d, 347: 0x96cfd, 377: 0x96d0d, 384: 0x96cfd,
      414: 0x96d0d, 421: 0x96cfd, 456: 0x309200, 465: 0x309202, 474: 0x30920c, 488: 0x30920a}),
    ('write_text_window', 'runtime/graphics_text_output.asm', 'graphics_text_output.bin', 0x6e912, 412,
     {49: 0x309242, 55: 0x3091fa, 61: 0x3091f8, 68: 0x309240, 91: 0x3091f8, 119: 0x309242,
      156: 0x3091fa, 166: 0x3091f8, 178: 0x3091fa, 193: 0x30923e, 200: 0x3091fa, 233: 0x3091f8,
      245: 0x3091fa, 255: 0x3091fa, 266: 0x3091fa, 273: 0x30923e, 282: 0x96c72, 291: 0x309242,
      297: 0x3091fa, 303: 0x3091f8, 310: 0x309240, 333: 0x3091f8, 341: 0x30923e, 349: 0x3091fa,
      375: 0x3091f8, 382: 0x96c78, 397: 0x3091fa}),
    ('scroll_text_window', 'runtime/graphics_text_scroll.asm', 'graphics_text_scroll.bin', 0x6f5cf, 455,
     {14: 0x96c65, 28: 0x309240, 35: 0x309244, 54: 0x30923e, 64: 0x309240, 72: 0x309242, 98: 0x30923e,
      111: 0x309242, 125: 0x309244, 146: 0x309244, 155: 0x30923e, 163: 0x309242, 173: 0x309244, 190: 0x30923e,
      196: 0x309240, 204: 0x309240, 213: 0x309242, 223: 0x3091fe, 230: 0x309202, 242: 0x3091fc, 249: 0x309200,
      262: 0x309244, 275: 0x309240, 291: 0x309242, 304: 0x30923e}),
    ('move_graphics_rows', 'runtime/graphics_move_rows.asm', 'graphics_move_rows.bin', 0x6f796, 305,
     {63: 0x96c66, 103: 0x309212, 131: 0x309206, 184: 0x3091f6, 191: 0x3091f0, 204: 0x3091ec, 245: 0x3091f6,
      251: 0x3091f0, 260: 0x3091ec}),
    ('move_text_rows_prefix', 'runtime/graphics_move_rows.asm', 'graphics_move_rows.bin', 0x6f8c7, 185,
     {21: 0x30920a, 29: 0x96d05, 36: 0x96cf9, 43: 0x96d09, 50: 0x96cfb, 56: 0x96d01, 62: 0x96cf7,
      76: 0x96c78, 91: 0x309200, 131: 0x309200}),
    ('move_text_rows_suffix', 'runtime/graphics_move_rows.asm', 'graphics_move_rows.bin', 0x6f999, 16, {}),
    ('draw_text_character', 'runtime/graphics_text_character.asm', 'graphics_text_character.bin', 0x6f9a9, 559,
     {15: 0x96c65, 25: 0x30920a, 33: 0x96d05, 40: 0x96cf9, 47: 0x96d09, 54: 0x96cfb, 60: 0x96d01,
      66: 0x96cf7, 83: 0x96c78, 94: 0x309200, 112: 0x96c71, 140: 0x3091fe, 147: 0x309202, 166: 0x97ec4,
      191: 0x98b5c, 253: 0x96c71, 263: 0x309204, 324: 0x309212, 336: 0x309204, 344: 0x96c71, 395: 0x3091ec,
      451: 0x3091ec, 512: 0x3091ec, 526: 0x96c71, 536: 0x309204}),
    ('update_mouse_held_sprite', 'fate/mouse_held_sprite.asm', 'mouse_held_sprite.bin', 0x111a1, 1159,
     {12: 0x82bf6, 25: 0x83be5, 38: 0xfdee2, 58: 0x82bfa, 79: 0x82bf6, 86: 0x82bfa, 97: 0x82bf0,
      104: 0x82bf2, 111: 0x82bf4, 118: 0xff8c4, 125: 0x82bfa, 137: 0xdad9c, 145: 0xdad5c, 154: 0xdad1c,
      161: 0xdacfc, 182: 0xe308c, 202: 0x2b00a0, 217: 0xe308c, 228: 0x82bf8, 244: 0x2b00a0, 275: 0x82bf8,
      284: 0x2840a0, 290: 0xff8c8, 296: 0x2840a4, 302: 0x2840a8, 307: 0xff8d0, 313: 0xfdee2, 324: 0xff8cc,
      335: 0x82bf4, 343: 0xff8c4, 350: 0xe308c, 369: 0x2b00a0, 376: 0x82bf2, 393: 0xe308c, 407: 0x2b00a0,
      435: 0x2b00a0, 442: 0x82bf0, 461: 0x82bf8, 474: 0xdad9c, 512: 0xdad5c, 528: 0x2840a0, 534: 0x2840a4,
      562: 0x82bf8, 572: 0x2840ac, 591: 0x2840ae, 599: 0x274020, 605: 0x2840b5, 656: 0x82bf8, 666: 0x2840b8,
      672: 0x2840a8, 678: 0x2840a4, 684: 0x2840a0, 696: 0x82bf8, 705: 0xdad1c, 711: 0x2840a8, 717: 0xff8c4,
      743: 0xff8c4, 757: 0xff8c4, 763: 0x2840a8, 780: 0x82bf8, 789: 0xdad1c, 795: 0x2840a8, 811: 0xff8c4,
      819: 0x2840a8, 825: 0xff8c4, 832: 0x82bf8, 841: 0xdad1c, 847: 0x2840a8, 853: 0xff8c4, 869: 0x2840a8,
      881: 0x82bf8, 893: 0xff8c8, 900: 0x82bf6, 907: 0x2840a0, 919: 0x2840c0, 926: 0xff8cc, 933: 0x2840a4,
      945: 0x2840c2, 959: 0x2840c4, 968: 0x82bfa, 982: 0x82bfa, 992: 0x82bf6, 1004: 0x82bf8, 1011: 0x82bfa,
      1031: 0x82bf8, 1040: 0x82bfc, 1050: 0x82bfa, 1060: 0x83e0c, 1070: 0x83e0c, 1079: 0x83e0c, 1091: 0x8229b,
      1103: 0x83e0c, 1110: 0x83e0c, 1124: 0x82bfc, 1131: 0x83e0c, 1139: 0x82bfa, 1145: 0x82bfc}),
    *((name, 'fate/inventory_panel.asm', 'inventory_panel.bin', address, size,
       {site + 0x11628 - address: target for site, target in INVENTORY_PANEL_POINTERS.items()
        if address <= site + 0x11628 < address + size})
      for name, address, size in INVENTORY_PANEL_PARTS),
    ('update_actor_profile_one_mode_one', 'fate/actor_profile_one_mode_one.asm', 'actor_profile_one_mode_one.bin', 0x15411, 2550,
     {385: 0xe308c, 497: 0xef87c, 814: 0xf70b8, 820: 0x100efc, 843: 0xf70b8, 849: 0x100efc,
      856: 0x2840ae, 867: 0x2840ae, 885: 0xf70b8, 891: 0x100efc, 910: 0xf70b8, 916: 0x100efc,
      923: 0x2840ae, 931: 0x2840ae, 960: 0xfa994, 1139: 0x2fc3c4, 1330: 0x2840ae, 1341: 0x2840ae,
      1359: 0x2840ae, 1437: 0x2840ae, 1448: 0x2840ae, 1758: 0x2840bc, 1776: 0xfa994, 1784: 0x2b00a0,
      2137: 0x101ea4, 2219: 0x101ea4, 2336: 0x2840ae}),
    ('update_actor_profile_two_mode_three', 'fate/actor_profile_two_mode_three.asm', 'actor_profile_two_mode_three.bin', 0x16aa8, 1651,
     {15: 0xfdab8, 27: 0xfe0f8, 53: 0xfabc4, 59: 0xdad5c, 67: 0xdacfc, 73: 0xfe4e2, 80: 0xdad1c,
      86: 0xdad9c, 103: 0xdacfc, 118: 0xdad1c, 125: 0xdad5c, 132: 0xdad9c, 140: 0x2840b8, 146: 0x2840a8,
      152: 0x2840a4, 158: 0x2840a0, 175: 0xff48a, 185: 0x8229b, 194: 0xff48a, 204: 0xff48a, 219: 0xfe0f8,
      230: 0xfe4e2, 239: 0xff0a0, 276: 0x2840ae, 303: 0x2840ae, 315: 0xf8a42, 325: 0x8229d, 331: 0xf99e8,
      343: 0xf8a40, 350: 0xf8a42, 357: 0xfd2e4, 363: 0x822a1, 376: 0xfa1bc, 382: 0xf99e8, 394: 0xfd2e4,
      407: 0xff0a0, 424: 0xfa1bc, 430: 0xf99e8, 441: 0xff0a0, 451: 0xf8a42, 466: 0xdacfc, 472: 0xdad1c,
      479: 0xdad5c, 486: 0xdad9c, 494: 0x2840b8, 500: 0x2840a8, 506: 0x2840a4, 512: 0x2840a0, 523: 0xdad5c,
      531: 0x2840a4, 537: 0x2840a0, 542: 0xdad9c, 558: 0x2840bc, 629: 0xfe0f8, 636: 0xff48a, 652: 0xfabca,
      727: 0x2840a4, 733: 0x2840a0, 772: 0x2840a4, 778: 0x2840a0, 814: 0x2840a4, 820: 0x2840a0, 856: 0x2840a4,
      862: 0x2840a0, 912: 0x2840a0, 919: 0xf99e8, 925: 0x2840a4, 932: 0xfa1bc, 943: 0x2840b8, 949: 0xfdf03,
      959: 0xfd2e4, 965: 0xff0a0, 972: 0x82297, 994: 0xdad9c, 1000: 0x2840a0, 1021: 0xdad5c, 1027: 0x2840a4,
      1053: 0xfe0f8, 1060: 0xff48a, 1076: 0xfabca, 1147: 0x2840a4, 1153: 0x2840a0, 1181: 0x2840a4, 1187: 0x2840a0,
      1215: 0x2840a4, 1221: 0x2840a0, 1249: 0x2840a4, 1255: 0x2840a0, 1299: 0xfdf03, 1326: 0xdad9c, 1332: 0x2840a0,
      1353: 0xdad5c, 1359: 0x2840a4, 1385: 0xfe0f8, 1396: 0xff48a, 1409: 0xfabca, 1480: 0x2840a4, 1486: 0x2840a0,
      1514: 0x2840a4, 1520: 0x2840a0, 1548: 0x2840a4, 1554: 0x2840a0, 1582: 0x2840a4, 1588: 0x2840a0, 1632: 0xfdf03,
      1638: 0xff0a0}),
    ('update_actor_profile_two_mode_four', 'fate/actor_profile_two_mode_four.asm', 'actor_profile_two_mode_four.bin', 0x1711b, 1641,
     {19: 0xfe0f8, 27: 0xfdab8, 51: 0xfe4e2, 59: 0xfabc4, 67: 0xdacfc, 73: 0xdad1c, 80: 0xdad5c,
      86: 0xdad9c, 103: 0xdacfc, 109: 0xdad1c, 116: 0xdad5c, 129: 0xdad9c, 137: 0x2840b8, 143: 0x2840a8,
      149: 0x2840a4, 155: 0x2840a0, 176: 0xff48a, 186: 0x8229b, 195: 0xff48a, 205: 0xff48a, 220: 0xfe0f8,
      231: 0xfe4e2, 240: 0xff0a0, 277: 0x2840ae, 299: 0x2840ae, 319: 0x2840ae, 339: 0xf29fc, 345: 0xf99e8,
      351: 0xf2a00, 356: 0xfd2e4, 362: 0xfa1bc, 368: 0xf2a04, 382: 0xf2a08, 394: 0xfa1bc, 400: 0xf99e8,
      412: 0xfd2e4, 425: 0xff0a0, 448: 0xf99e8, 454: 0xfa1bc, 466: 0xdacfc, 473: 0xdad1c, 480: 0xdad5c,
      493: 0xdad9c, 501: 0x2840b8, 507: 0x2840a8, 513: 0x2840a4, 519: 0x2840a0, 532: 0x2840a4, 537: 0xdad5c,
      545: 0x2840a0, 552: 0xdad9c, 566: 0x2840bc, 633: 0xfe0f8, 644: 0xff48a, 657: 0xfabca, 730: 0x2840a4,
      736: 0x2840a0, 770: 0x2840a4, 776: 0x2840a0, 810: 0x2840a4, 816: 0x2840a0, 850: 0x2840a4, 856: 0x2840a0,
      906: 0x2840a0, 912: 0xfdf03, 919: 0xf99e8, 925: 0x2840a4, 934: 0xfa1bc, 941: 0x2840b8, 947: 0xff0a0,
      955: 0xfd2e4, 962: 0x82297, 982: 0xdad9c, 988: 0x2840a0, 1009: 0xdad5c, 1015: 0x2840a4, 1041: 0xfe0f8,
      1052: 0xff48a, 1065: 0xfabca, 1134: 0x2840a4, 1140: 0x2840a0, 1168: 0x2840a4, 1174: 0x2840a0, 1202: 0x2840a4,
      1208: 0x2840a0, 1236: 0x2840a4, 1242: 0x2840a0, 1286: 0xfdf03, 1292: 0xff0a0, 1318: 0xdad9c, 1324: 0x2840a0,
      1345: 0xdad5c, 1351: 0x2840a4, 1377: 0xfe0f8, 1384: 0xff48a, 1400: 0xfabca, 1469: 0x2840a4, 1475: 0x2840a0,
      1503: 0x2840a4, 1509: 0x2840a0, 1537: 0x2840a4, 1543: 0x2840a0, 1571: 0x2840a4, 1577: 0x2840a0, 1621: 0xfdf03,
      1627: 0xff0a0}),
    ('update_actor_profile_two_mode_five', 'fate/actor_profile_two_mode_five.asm', 'actor_profile_two_mode_five.bin', 0x17784, 1573,
     {19: 0xfe0f8, 27: 0xfdab8, 55: 0xfabca, 61: 0xfe4e2, 79: 0xdacfc, 86: 0xdad1c, 93: 0xdad5c,
      99: 0xdad9c, 107: 0x2840b8, 113: 0x2840a8, 119: 0x2840a4, 125: 0x2840a0, 146: 0xff48a, 156: 0x8229b,
      165: 0xff48a, 175: 0xff48a, 190: 0xfe0f8, 201: 0xfe4e2, 210: 0xff0a0, 247: 0x2840ae, 269: 0x2840ae,
      289: 0x2840ae, 309: 0xf29fc, 315: 0xf99e8, 321: 0xf2a00, 326: 0xfd2e4, 332: 0xfa1bc, 338: 0xf2a04,
      352: 0xf2a08, 364: 0xfa1bc, 370: 0xf99e8, 382: 0xfd2e4, 395: 0xff0a0, 418: 0xf99e8, 424: 0xfa1bc,
      436: 0xdacfc, 443: 0xdad1c, 450: 0xdad5c, 463: 0xdad9c, 471: 0x2840b8, 477: 0x2840a8, 483: 0x2840a4,
      489: 0x2840a0, 502: 0x2840a4, 507: 0xdad5c, 515: 0x2840a0, 522: 0xdad9c, 536: 0x2840bc, 607: 0xfe0f8,
      618: 0xff48a, 631: 0xfabca, 704: 0x2840a4, 710: 0x2840a0, 744: 0x2840a4, 750: 0x2840a0, 784: 0x2840a4,
      790: 0x2840a0, 824: 0x2840a4, 830: 0x2840a0, 874: 0xff0a0, 881: 0x82297, 901: 0xdad9c, 907: 0x2840a0,
      928: 0xdad5c, 934: 0x2840a4, 960: 0xfe0f8, 971: 0xff48a, 984: 0xfabca, 1053: 0x2840a4, 1059: 0x2840a0,
      1087: 0x2840a4, 1093: 0x2840a0, 1121: 0x2840a4, 1127: 0x2840a0, 1155: 0x2840a4, 1161: 0x2840a0, 1205: 0xfd2e4,
      1215: 0xff0a0, 1240: 0xdad9c, 1246: 0x2840a0, 1267: 0xdad5c, 1273: 0x2840a4, 1303: 0xfe0f8, 1309: 0xff48a,
      1324: 0xfabca, 1393: 0x2840a4, 1399: 0x2840a0, 1427: 0x2840a4, 1433: 0x2840a0, 1461: 0x2840a4, 1467: 0x2840a0,
      1495: 0x2840a4, 1501: 0x2840a0, 1554: 0xfd2e4, 1560: 0xff0a0}),
    ('update_actor_profile_one_mode_five', 'fate/actor_profile_one_mode_five.asm', 'actor_profile_one_mode_five.bin', 0x17da9, 1573,
     {19: 0xfe0f8, 27: 0xfdab8, 55: 0xfabca, 61: 0xfe4e2, 79: 0xdacfc, 86: 0xdad1c, 93: 0xdad5c,
      99: 0xdad9c, 107: 0x2840b8, 113: 0x2840a8, 119: 0x2840a4, 125: 0x2840a0, 146: 0xff48a, 156: 0x8229b,
      165: 0xff48a, 175: 0xff48a, 190: 0xfe0f8, 201: 0xfe4e2, 210: 0xff0a0, 247: 0x2840ae, 269: 0x2840ae,
      289: 0x2840ae, 309: 0xf29fc, 315: 0xf99e8, 321: 0xf2a00, 326: 0xfd2e4, 332: 0xfa1bc, 338: 0xf2a04,
      352: 0xf2a08, 364: 0xfa1bc, 370: 0xf99e8, 382: 0xfd2e4, 395: 0xff0a0, 418: 0xf99e8, 424: 0xfa1bc,
      436: 0xdacfc, 443: 0xdad1c, 450: 0xdad5c, 463: 0xdad9c, 471: 0x2840b8, 477: 0x2840a8, 483: 0x2840a4,
      489: 0x2840a0, 502: 0x2840a4, 507: 0xdad5c, 515: 0x2840a0, 522: 0xdad9c, 536: 0x2840bc, 607: 0xfe0f8,
      618: 0xff48a, 631: 0xfabca, 704: 0x2840a4, 710: 0x2840a0, 744: 0x2840a4, 750: 0x2840a0, 784: 0x2840a4,
      790: 0x2840a0, 824: 0x2840a4, 830: 0x2840a0, 874: 0xff0a0, 881: 0x82297, 901: 0xdad9c, 907: 0x2840a0,
      928: 0xdad5c, 934: 0x2840a4, 960: 0xfe0f8, 971: 0xff48a, 984: 0xfabca, 1053: 0x2840a4, 1059: 0x2840a0,
      1087: 0x2840a4, 1093: 0x2840a0, 1121: 0x2840a4, 1127: 0x2840a0, 1155: 0x2840a4, 1161: 0x2840a0, 1205: 0xfd2e4,
      1215: 0xff0a0, 1240: 0xdad9c, 1246: 0x2840a0, 1267: 0xdad5c, 1273: 0x2840a4, 1303: 0xfe0f8, 1309: 0xff48a,
      1324: 0xfabca, 1393: 0x2840a4, 1399: 0x2840a0, 1427: 0x2840a4, 1433: 0x2840a0, 1461: 0x2840a4, 1467: 0x2840a0,
      1495: 0x2840a4, 1501: 0x2840a0, 1554: 0xfd2e4, 1560: 0xff0a0}),
    ('update_actor_profile_one_mode_four', 'fate/actor_profile_one_mode_four.asm', 'actor_profile_one_mode_four.bin', 0x183ce, 1641,
     {19: 0xfe0f8, 27: 0xfdab8, 51: 0xfe4e2, 59: 0xfabc4, 67: 0xdacfc, 73: 0xdad1c, 80: 0xdad5c,
      86: 0xdad9c, 103: 0xdacfc, 109: 0xdad1c, 116: 0xdad5c, 129: 0xdad9c, 137: 0x2840b8, 143: 0x2840a8,
      149: 0x2840a4, 155: 0x2840a0, 176: 0xff48a, 186: 0x8229b, 195: 0xff48a, 205: 0xff48a, 220: 0xfe0f8,
      231: 0xfe4e2, 240: 0xff0a0, 277: 0x2840ae, 299: 0x2840ae, 319: 0x2840ae, 339: 0xf29fc, 345: 0xf99e8,
      351: 0xf2a00, 356: 0xfd2e4, 362: 0xfa1bc, 368: 0xf2a04, 382: 0xf2a08, 394: 0xfa1bc, 400: 0xf99e8,
      412: 0xfd2e4, 425: 0xff0a0, 448: 0xf99e8, 454: 0xfa1bc, 466: 0xdacfc, 473: 0xdad1c, 480: 0xdad5c,
      493: 0xdad9c, 501: 0x2840b8, 507: 0x2840a8, 513: 0x2840a4, 519: 0x2840a0, 532: 0x2840a4, 537: 0xdad5c,
      545: 0x2840a0, 552: 0xdad9c, 566: 0x2840bc, 633: 0xfe0f8, 644: 0xff48a, 657: 0xfabca, 730: 0x2840a4,
      736: 0x2840a0, 770: 0x2840a4, 776: 0x2840a0, 810: 0x2840a4, 816: 0x2840a0, 850: 0x2840a4, 856: 0x2840a0,
      906: 0x2840a0, 912: 0xfdf03, 919: 0xf99e8, 925: 0x2840a4, 934: 0xfa1bc, 941: 0x2840b8, 947: 0xff0a0,
      955: 0xfd2e4, 962: 0x82297, 982: 0xdad9c, 988: 0x2840a0, 1009: 0xdad5c, 1015: 0x2840a4, 1041: 0xfe0f8,
      1052: 0xff48a, 1065: 0xfabca, 1134: 0x2840a4, 1140: 0x2840a0, 1168: 0x2840a4, 1174: 0x2840a0, 1202: 0x2840a4,
      1208: 0x2840a0, 1236: 0x2840a4, 1242: 0x2840a0, 1286: 0xfdf03, 1292: 0xff0a0, 1318: 0xdad9c, 1324: 0x2840a0,
      1345: 0xdad5c, 1351: 0x2840a4, 1377: 0xfe0f8, 1384: 0xff48a, 1400: 0xfabca, 1469: 0x2840a4, 1475: 0x2840a0,
      1503: 0x2840a4, 1509: 0x2840a0, 1537: 0x2840a4, 1543: 0x2840a0, 1571: 0x2840a4, 1577: 0x2840a0, 1621: 0xfdf03,
      1627: 0xff0a0}),
    ('update_actor_profile_one_mode_three', 'fate/actor_profile_one_mode_three.asm', 'actor_profile_one_mode_three.bin', 0x18a37, 1651,
     {15: 0xfdab8, 27: 0xfe0f8, 53: 0xfabc4, 59: 0xdad5c, 67: 0xdacfc, 73: 0xfe4e2, 80: 0xdad1c,
      86: 0xdad9c, 103: 0xdacfc, 118: 0xdad1c, 125: 0xdad5c, 132: 0xdad9c, 140: 0x2840b8, 146: 0x2840a8,
      152: 0x2840a4, 158: 0x2840a0, 175: 0xff48a, 185: 0x8229b, 194: 0xff48a, 204: 0xff48a, 219: 0xfe0f8,
      230: 0xfe4e2, 239: 0xff0a0, 276: 0x2840ae, 303: 0x2840ae, 315: 0xf8a42, 325: 0x8229d, 331: 0xf99e8,
      343: 0xf8a40, 350: 0xf8a42, 357: 0xfd2e4, 363: 0x822a1, 376: 0xfa1bc, 382: 0xf99e8, 394: 0xfd2e4,
      407: 0xff0a0, 424: 0xfa1bc, 430: 0xf99e8, 441: 0xff0a0, 451: 0xf8a42, 466: 0xdacfc, 472: 0xdad1c,
      479: 0xdad5c, 486: 0xdad9c, 494: 0x2840b8, 500: 0x2840a8, 506: 0x2840a4, 512: 0x2840a0, 523: 0xdad5c,
      531: 0x2840a4, 537: 0x2840a0, 542: 0xdad9c, 558: 0x2840bc, 629: 0xfe0f8, 636: 0xff48a, 652: 0xfabca,
      727: 0x2840a4, 733: 0x2840a0, 772: 0x2840a4, 778: 0x2840a0, 814: 0x2840a4, 820: 0x2840a0, 856: 0x2840a4,
      862: 0x2840a0, 912: 0x2840a0, 919: 0xf99e8, 925: 0x2840a4, 932: 0xfa1bc, 943: 0x2840b8, 949: 0xfdf03,
      959: 0xfd2e4, 965: 0xff0a0, 972: 0x82297, 994: 0xdad9c, 1000: 0x2840a0, 1021: 0xdad5c, 1027: 0x2840a4,
      1053: 0xfe0f8, 1060: 0xff48a, 1076: 0xfabca, 1147: 0x2840a4, 1153: 0x2840a0, 1181: 0x2840a4, 1187: 0x2840a0,
      1215: 0x2840a4, 1221: 0x2840a0, 1249: 0x2840a4, 1255: 0x2840a0, 1299: 0xfdf03, 1326: 0xdad9c, 1332: 0x2840a0,
      1353: 0xdad5c, 1359: 0x2840a4, 1385: 0xfe0f8, 1396: 0xff48a, 1409: 0xfabca, 1480: 0x2840a4, 1486: 0x2840a0,
      1514: 0x2840a4, 1520: 0x2840a0, 1548: 0x2840a4, 1554: 0x2840a0, 1582: 0x2840a4, 1588: 0x2840a0, 1632: 0xfdf03,
      1638: 0xff0a0}),
    ('update_actor_profile_one_mode_six', 'fate/actor_profile_one_mode_six.asm', 'actor_profile_one_mode_six.bin', 0x190aa, 1544,
     {15: 0xfdab8, 27: 0xfe0f8, 51: 0xfe4e2, 59: 0xfabc2, 73: 0xdacfc, 88: 0xdad1c, 95: 0xdad5c,
      102: 0xdad9c, 110: 0x2840b8, 116: 0x2840a8, 122: 0x2840a4, 128: 0x2840a0, 145: 0xff48a, 155: 0x8229b,
      164: 0xff48a, 174: 0xff48a, 189: 0xfe0f8, 200: 0xfe4e2, 209: 0xff0a0, 246: 0x2840ae, 273: 0x2840ae,
      285: 0xf8a42, 295: 0x8229d, 301: 0xf99e8, 313: 0xf8a40, 320: 0xf8a42, 327: 0xfd2e4, 333: 0x822a1,
      346: 0xfa1bc, 352: 0xf99e8, 364: 0xfd2e4, 377: 0xff0a0, 394: 0xfa1bc, 400: 0xf99e8, 411: 0xff0a0,
      421: 0xf8a42, 436: 0xdacfc, 442: 0xdad1c, 449: 0xdad5c, 456: 0xdad9c, 464: 0x2840b8, 470: 0x2840a8,
      476: 0x2840a4, 482: 0x2840a0, 493: 0xdad5c, 501: 0x2840a4, 507: 0x2840a0, 512: 0xdad9c, 528: 0x2840bc,
      599: 0xfe0f8, 606: 0xff48a, 622: 0xfabca, 697: 0x2840a4, 703: 0x2840a0, 742: 0x2840a4, 748: 0x2840a0,
      784: 0x2840a4, 790: 0x2840a0, 826: 0x2840a4, 832: 0x2840a0, 871: 0x82297, 893: 0xdad9c, 899: 0x2840a0,
      920: 0xdad5c, 926: 0x2840a4, 956: 0xfe0f8, 962: 0xff48a, 977: 0xfabca, 1048: 0x2840a4, 1054: 0x2840a0,
      1082: 0x2840a4, 1088: 0x2840a0, 1116: 0x2840a4, 1122: 0x2840a0, 1150: 0x2840a4, 1156: 0x2840a0, 1200: 0xff0a0,
      1227: 0xdad9c, 1233: 0x2840a0, 1254: 0xdad5c, 1260: 0x2840a4, 1286: 0xfe0f8, 1293: 0xff48a, 1309: 0xfabca,
      1380: 0x2840a4, 1386: 0x2840a0, 1414: 0x2840a4, 1420: 0x2840a0, 1448: 0x2840a4, 1454: 0x2840a0, 1482: 0x2840a4,
      1488: 0x2840a0, 1532: 0xff0a0}),
    *((name, 'fate/sprite_path_motion.asm', 'sprite_path_motion.bin', address, size,
       {site-address: target for site,target in PATH_MOVEMENT_POINTERS.items() if address <= site < address+size})
      for name,address,size in PATH_MOVEMENT_PARTS),
    *((name, 'fate/sprite_path_target.asm', 'sprite_path_target.bin', address, size,
       {site-address: target for site,target in PATH_TARGET_POINTERS.items() if address <= site < address+size})
      for name,address,size in PATH_TARGET_PARTS),
    ('encounter_spawn_prefix', 'fate/level_encounter.asm', 'level_encounter.bin', 0x1df5b, 597,
     {3: 0x92814, 19: 0x92814, 47: 0xf7124, 58: 0x2840c8, 76: 0x2840a0,
      106: 0x2840a4, 143: 0x92814, 175: 0xfdec0, 199: 0x2fc3c2, 213: 0x2fc3c2,
      221: 0x309154, 231: 0x83be6, 244: 0x92814, 260: 0x8229b, 273: 0x92814,
      417: 0x2840ae, 487: 0x2840b4, 508: 0x2840b5, 515: 0x2840ae, 523: 0x272020,
      529: 0x2840b4, 555: 0x2840b2, 575: 0xfa994}),
    ('configure_text_rows_in_text_mode', 'runtime/graphics_text_rows.asm', 'graphics_text_rows.bin', 0x70f1d, 324,
     {12: 0x30920c, 53: 0x30920e, 89: 0x30920c, 203: 0x96c66, 215: 0x30920e, 315: 0x96c66}),
    ('configure_text_rows_in_graphics_mode', 'runtime/graphics_text_rows.asm', 'graphics_text_rows.bin', 0x71061, 238,
     {10: 0x30920a, 87: 0x96c66, 147: 0x96c66, 191: 0x30920c, 226: 0x96c76}),
    ('configure_other_text_font_prefix', 'runtime/graphics_text_rows.asm', 'graphics_text_rows.bin', 0x712b3, 9, {}),
    ('configure_other_text_font_suffix', 'runtime/graphics_text_rows.asm', 'graphics_text_rows.bin', 0x712f0, 151,
     {98: 0x96d01, 104: 0x96cf7, 136: 0x96c76}),
    ('double_to_float', 'runtime/software_float_arithmetic.asm', 'software_float_arithmetic.bin', 0x73cca, 76, {}),
    ('float_subtract', 'runtime/software_float_arithmetic.asm', 'software_float_arithmetic.bin', 0x73d16, 10, {}),
    ('float_add', 'runtime/software_float_arithmetic.asm', 'software_float_arithmetic.bin', 0x73d20, 173, {}),
    ('float_multiply', 'runtime/software_float_arithmetic.asm', 'software_float_arithmetic.bin', 0x73dcd, 119, {}),
    ('float_divide', 'runtime/software_float_arithmetic.asm', 'software_float_arithmetic.bin', 0x73e44, 128, {}),
    ('dos_exec', 'runtime/spawn_backend.asm', 'spawn_backend.bin', 0x67790, 206,
     {0x13: 0x973e0, 0x1a: 0x973e4, 0x21: 0x973ec, 0x26: 0x973f2, 0x2c: 0x973f0,
      0x32: 0x973f6, 0x37: 0x973f8, 0x3c: 0x973fc, 0x44: 0x973e6, 0x4b: 0x973ea,
      0x57: 0x97404, 0x5d: 0x97400, 0x64: 0x97406, 0x6a: 0x973e0, 0x85: 0x94494,
      0x97: 0x97404, 0x9d: 0x97400, 0xa4: 0x97406, 0xab: 0x94494}),
    ('initialize_arguments', 'runtime/crt_arguments.asm', 'crt_arguments.bin', 0x63415, 189, {0xc: 0x94470, 0x1f: 0x94470, 0x41: 0x94470, 0x4a: 0x941a0, 0x66: 0x941a0, 0x6b: 0x94474, 0x85: 0x941a0, 0x8d: 0x9419c, 0x9a: 0x941a0, 0x9f: 0x9419c, 0xa4: 0x941a0, 0xaa: 0x30924c, 0xaf: 0x309250}),
    ('far_memmove', 'runtime/dos_interrupt_wrappers.asm', 'dos_interrupt_wrappers.bin', 0x630ce, 98, {}),
    ('fill_byte_pattern', 'runtime/runtime_text_and_fill.asm', 'runtime_text_and_fill.bin', 0x62de0, 49, {}),
    ('fill_dword_pattern', 'runtime/runtime_text_and_fill.asm', 'runtime_text_and_fill.bin', 0x62e17, 108, {}),
    ('write_', 'runtime/dos_write_and_convert.asm', 'dos_write_and_convert.bin', 0x62a97, 465, {}),
    ('read_', 'runtime/dos_read_free.asm', 'dos_read_free.bin', 0x615f7, 275, {}),
    ('sopen_', 'runtime/dos_file_open.asm', 'dos_file_open.bin', 0x6138c, 453, {0xee: 0x96ab0, 0x1a7: 0x9445d}),
    ('__MemAllocator', 'runtime/memallocator.asm', 'memallocator.bin', 0x64f9e, 168, {}),
    ('__MemFree', 'runtime/memallocator.asm', 'memallocator.bin', 0x65046, 267, {}),
    ('malloc_', 'runtime/near_heap_wrappers.asm', 'near_heap_wrappers.bin', 0x6126d, 227, {0x21: 0x941b8, 0x41: 0x941c0, 0x49: 0x941bc, 0x53: 0x941c0, 0x59: 0x941b8, 0x69: 0x941bc, 0x83: 0x941c0, 0x90: 0x941c0, 0xd0: 0x3091e5}),
    ('timer_irq', 'runtime/timer_hardware.asm', 'timer_hardware.bin', 0x64cfd, 114, {0x13: 0x96526, 0x2c: 0x96526, 0x34: 0x94516, 0x3b: 0x9451a, 0x42: 0x9450e, 0x50: 0x9651e, 0x56: 0x94508, 0x63: 0x94516, 0x6a: 0x96526}),
    ('install_timer_vector', 'runtime/timer_hardware.asm', 'timer_hardware.bin', 0x64db5, 187, {0x11: 0x94508, 0x18: 0x9450c, 0x1f: 0x94512, 0x25: 0x96528, 0x3a: 0x9652c, 0x4f: 0x944fc, 0x56: 0x94500, 0x61: 0x64cfd, 0x77: 0x944fc, 0x7e: 0x94500, 0x8d: 0x64cfd}),
    ('restore_timer_vector', 'runtime/timer_hardware.asm', 'timer_hardware.bin', 0x64ec8, 124, {0xe: 0x96528, 0x23: 0x9652c, 0x37: 0x94500, 0x3d: 0x944fc, 0x50: 0x94500, 0x56: 0x944fc}),
    ('chain_original_timer', 'runtime/timer_hardware.asm', 'timer_hardware.bin', 0x64f44, 89, {0x2: 0x96528, 0x10: 0x96526, 0x18: 0x9651e, 0x25: 0x94516, 0x2a: 0x96522, 0x31: 0x9651e, 0x38: 0x944fc, 0x40: 0x94500, 0x49: 0x96522, 0x50: 0x9651e}),
    ('fwrite_', 'runtime/stdio_write.asm', 'stdio_write.bin', 0x60944, 487, {}),
    ('fread_', 'runtime/stdio_read_close.asm', 'stdio_read_close.bin', 0x60638, 458, {}),
    ('strcpy_', 'runtime/dos_helpers.asm', 'dos_helpers.bin', 0x60333, 31, {}),
    ('_cstart_', 'runtime/cstart.asm', 'cstart.bin', 0x5ff08, 716, CSTART_POINTERS),
    *((name, 'engine/fillpolygon.asm', 'fillpolygon.bin', address, size,
       {site + 0x5bfb7 - address: target for site, target in FILLPOLYGON_POINTERS.items()
        if address <= site + 0x5bfb7 < address + size})
      for name, address, size in FILLPOLYGON_PARTS),
    *((name, 'engine/clippoly.asm', 'clippoly.bin', address, size,
       {site + 0x5b230 - address: target for site, target in CLIPPOLY_POINTERS.items()
        if address <= site + 0x5b230 < address + size})
      for name, address, size in CLIPPOLY_PARTS if name not in CLIPPOLY_C_OWNED_PARTS),
    *((name, 'engine/drawmapview.asm', 'drawmapview.bin', address, size,
       {site + 0x59d2c - address: target for site, target in DRAWMAPVIEW_POINTERS.items()
        if address <= site + 0x59d2c < address + size})
      for name, address, size in DRAWMAPVIEW_PARTS),
    ('screencapture_', 'engine/screencapture.asm', 'screencapture.bin', 0x4c368, 14, {}),
    ('capture_pixels_asm_4c528', 'engine/screencapture.asm', 'screencapture.bin', 0x4c528, 37,
     {site - 0x1c0: target for site, target in SCREENCAPTURE_POINTERS.items() if 0x1c0 <= site < 0x1e5}),
    ('capture_pixels_display_tail', 'engine/screencapture.asm', 'screencapture.bin', 0x4c558, 8, {}),
    ('capture_pixels_geometry_tail', 'engine/screencapture.asm', 'screencapture.bin', 0x4c56a, 8, {}),
    ('capture_pixels_asm_4c576', 'engine/screencapture.asm', 'screencapture.bin', 0x4c576, 436,
     {site - 0x20e: target for site, target in SCREENCAPTURE_POINTERS.items() if 0x20e <= site < 0x3c2}),
    ('capture_pixels_tail', 'engine/screencapture.asm', 'screencapture.bin', 0x4c734, 201,
     {site - 0x3cc: target for site, target in SCREENCAPTURE_POINTERS.items() if 0x3cc <= site < 0x495}),
    ('capture_palette_flush', 'engine/screencapture.asm', 'screencapture.bin', 0x4c81e, 51,
     {site - 0x4b6: target for site, target in SCREENCAPTURE_POINTERS.items() if 0x4b6 <= site < 0x4e9}),
    ('drawmasks_sort_and_draw', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4cdf1, 0x12a,
     {site - 0x167: target for site, target in DRAWMASKS_POINTERS.items()
      if 0x167 <= site < 0x291}),
    ('drawmasks_sort_and_draw_retained_12f', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4cf20, 0x13, {}),
    ('drawmasks_sort_and_draw_retained_14b', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4cf3c, 0x80,
     {site - 0x2b2: target for site, target in DRAWMASKS_POINTERS.items()
      if 0x2b2 <= site < 0x332}),
    ('drawmasks_sort_and_draw_retained_332', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4cfed, 0x5d,
     {site - 0x363: target for site, target in DRAWMASKS_POINTERS.items()
      if 0x363 <= site < 0x3c0}),
    ('drawmasks_sort_and_draw_retained_3d6', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4d060, 0xbe,
     {site - 0x3d6: target for site, target in DRAWMASKS_POINTERS.items()
      if 0x3d6 <= site < 0x494}),
    ('drawmasks_sort_and_draw_retained_365', 'engine/drawmasks.asm', 'drawmasks.bin', 0x4d156, 0x3d,
     {site - 0x4cc: target for site, target in DRAWMASKS_POINTERS.items()
      if 0x4cc <= site < 0x509}),
    *((name, 'engine/drawsprite.asm', 'drawsprite.bin', address, size,
       {site + 0x4d6ca - address: target for site, target in DRAWSPRITE_POINTERS.items()
        if address <= site + 0x4d6ca < address + size})
      for name, address, size in DRAWSPRITE_PARTS),
    *((name, 'engine/drawmaskwall.asm', 'drawmaskwall.bin', address, size,
       {site + 0x4d193 - address: target for site, target in DRAWMASKWALL_POINTERS.items()
        if address <= site + 0x4d193 < address + size})
      for name, address, size in DRAWMASKWALL_PARTS),
    *((name, 'engine/draw_rotated_sprite.asm', 'draw_rotated_sprite.bin', address, size,
       {site + 0x573ac - address: target for site, target in ROTATED_SPRITE_POINTERS.items()
        if address <= site + 0x573ac < address + size})
      for name, address, size in ROTATED_SPRITE_PARTS),
    *((name, 'engine/draw_2d_map.asm', 'draw_2d_map.bin', address, size,
       {site + 0x55227 - address: target for site, target in DRAW_2D_MAP_POINTERS.items()
        if address <= site + 0x55227 < address + size})
      for name, address, size in DRAW_2D_MAP_PARTS),
    ('draw_sprite_horizontal_unrolled_', 'engine/draw_sprite_horizontal_unrolled.asm', 'draw_sprite_horizontal_unrolled.bin', 0x75120, 271,
     {17: 0x75220, 26: 0x75174}),
    ('draw_sprite_horizontal_masked_', 'engine/draw_sprite_horizontal_masked.asm', 'draw_sprite_horizontal_masked.bin', 0x75250, 84,
     {13: 0x75299}),
    ('draw_sprite_horizontal_reverse_', 'engine/draw_sprite_horizontal_reverse.asm', 'draw_sprite_horizontal_reverse.bin', 0x75310, 159,
     {}),
    ('code_base_trap', 'engine/code_entry_helpers.asm', 'code_entry_helpers.bin', 0x10000, 16, {}),
    *((name, 'engine/drawrooms.asm', 'drawrooms.bin', address, size,
       {site + 0x44796 - address: target for site, target in DRAWROOMS_POINTERS.items()
        if address <= site + 0x44796 < address + size})
      for name, address, size in DRAWROOMS_PARTS),
    ('present_regions_', 'engine/present_regions.asm', 'present_regions.bin', 0x44220, 1356, PRESENT_REGIONS_POINTERS),
    *((name, 'engine/scansector.asm', 'scansector.bin', address, size,
       {site + 0x44bd6 - address: target for site, target in SCANSECTOR_POINTERS.items()
        if address <= site + 0x44bd6 < address + size})
      for name, address, size in SCANSECTOR_PARTS),
    ('slopevlin_', 'engine/grou_raster.asm', 'grou_raster.bin', 0x74f70, 261, SLOPEVLIN_POINTERS),
    *((name, 'engine/grouscan.asm', 'grouscan.bin', address, size,
       {site + 0x5f1f8 - address: target for site, target in GROUSCAN_POINTERS.items()
        if address <= site + 0x5f1f8 < address + size})
      for name, address, size in GROUSCAN_PARTS),
    ('transmaskvline2_', 'engine/transmaskvline2.asm', 'transmaskvline2.bin', 0x4abc5, 1129, TRANSMASKVLINE2_POINTERS),
    *((name, 'engine/maskwallscan.asm', 'maskwallscan.bin', address, size, {})
      for name, address, size in MASKWALLSCAN_PARTS),
    *((name, 'engine/wallscan.asm', 'wallscan.bin', address, size,
       {site + 0x48586 - address: target for site, target in WALLSCAN_POINTERS.items()
        if address <= site + 0x48586 < address + size})
      for name, address, size in WALLSCAN_PARTS),
    *((name, 'engine/drawalls.asm', 'drawalls.bin', address, size,
       {site + 0x45610 - address: target for site, target in DRAWALLS_POINTERS.items()
        if address <= site + 0x45610 < address + size})
      for name, address, size in DRAWALLS_PARTS),
    ('initialize_video_mode_', 'engine/initialize_video_mode.asm', 'initialize_video_mode.bin', 0x4a480, 883,
     {8: 0x940ba, 28: 0x25b560, 33: 0x81a53, 38: 0x25b560, 78: 0x81a31, 99: 0x306b24, 122: 0x306b24,
      137: 0x307e90, 143: 0x306b38, 156: 0x3091db, 162: 0x306b50, 183: 0x307e8c, 188: 0x307e90,
      210: 0x307e8c, 217: 0x307e90, 223: 0x81ad3, 253: 0x306b4c, 265: 0x94003, 273: 0x307e90,
      283: 0x307e90, 288: 0x306b64, 295: 0x3091db, 306: 0x307e8c, 311: 0x307e90, 323: 0x3091db,
      349: 0x307e90, 355: 0x307e8c, 362: 0x307e90, 367: 0x306b64, 374: 0x3091db, 400: 0x307e90,
      406: 0x307e8c, 413: 0x306b50, 419: 0x306b50, 435: 0x307e90, 440: 0x306b64, 447: 0x3091db,
      472: 0x307e8c, 483: 0x307e90, 533: 0x306b50, 551: 0x307e90, 556: 0x306b64, 563: 0x3091db,
      589: 0x307e90, 595: 0x307e8c, 636: 0x306b50, 654: 0x307e90, 659: 0x306b64, 664: 0x306b64,
      677: 0x306b64, 683: 0x307e8c, 694: 0x306bb0, 712: 0x94003, 718: 0x307e80, 727: 0x94004,
      732: 0x307e80, 739: 0x3091db, 749: 0x306b78, 764: 0x307e80, 771: 0x3091db, 782: 0x307e80,
      792: 0x307e8c, 798: 0x307e90, 823: 0x2fc0a0, 828: 0x94018, 839: 0x94187, 847: 0x306b08,
      852: 0x94187, 857: 0x306af4, 864: 0x3063cc, 870: 0x940ba}),
    *((name, 'engine/hitscan.asm', 'hitscan.bin', address, size,
       {site + 0x50f15 - address: target for site, target in HITSCAN_POINTERS.items()
        if address <= site + 0x50f15 < address + size})
      for name, address, size in HITSCAN_PARTS),
    *((name, 'engine/neartag.asm', 'neartag.bin', address, size,
       {site + 0x51fc1 - address: target for site, target in NEARTAG_POINTERS.items()
        if address <= site + 0x51fc1 < address + size})
      for name, address, size in NEARTAG_PARTS),
    *((name, 'engine/getzrange.asm', 'getzrange.bin', address, size,
       {site + 0x562f9 - address: target for site, target in GETZRANGE_POINTERS.items()
        if address <= site + 0x562f9 < address + size})
      for name, address, size in GETZRANGE_PARTS),
    *((name, 'engine/getcliplines.asm', 'getcliplines.bin', address, size,
       {site + 0x52c88 - address: target for site, target in GETCLIPLINES_POINTERS.items()
        if address <= site + 0x52c88 < address + size})
      for name, address, size in GETCLIPLINES_PARTS),
    ('__CHP', 'runtime/chp.asm', 'chp.bin', 0x60304, 29, {}),
    ('nextpage_', 'engine/nextpage.asm', 'nextpage.bin', 0x4b496, 1655,
     {10: 0x940ba, 23: 0x306a74, 76: 0x94014, 85: 0x306b24, 94: 0x93ff0, 99: 0x306b38, 110: 0x306b38,
      122: 0x306b38, 131: 0x93ff0, 137: 0x306b44, 182: 0x940cf, 203: 0x211763, 224: 0x211763,
      233: 0x307e80, 253: 0x211770, 260: 0x21176c, 267: 0x211768, 274: 0x211764, 283: 0x211762,
      292: 0x211761, 300: 0x211760, 306: 0x211758, 314: 0x21175e, 321: 0x21175c, 328: 0x211754,
      334: 0x211750, 352: 0x940cb, 363: 0x3091db, 380: 0x306b50, 394: 0x4b47e, 400: 0x94003,
      408: 0x306b4c, 428: 0x306b48, 434: 0x306b4c, 444: 0x306b4c, 457: 0x306b4c, 467: 0x94004,
      526: 0x306b74, 553: 0x307e90, 653: 0x307e90, 750: 0x307e90, 849: 0x307e90, 934: 0x307e90,
      950: 0x307e90, 975: 0x307e8c, 991: 0x306b50, 1002: 0x306b54, 1011: 0x94008, 1017: 0x9400c,
      1036: 0x94008, 1042: 0x9400c, 1047: 0x306b84, 1053: 0x306b50, 1060: 0x307e80, 1066: 0x306b50,
      1078: 0x306b50, 1083: 0x306b50, 1109: 0x306b74, 1125: 0x306b50, 1134: 0x306b50,
      1140: 0x306b50, 1165: 0x306b50, 1174: 0x306b50, 1199: 0x306b50, 1208: 0x306b50,
      1222: 0x940cf, 1243: 0x211763, 1260: 0x211763, 1280: 0x211770, 1287: 0x21176c,
      1294: 0x211768, 1301: 0x211764, 1310: 0x211762, 1319: 0x211761, 1327: 0x211760,
      1333: 0x211758, 1341: 0x21175e, 1348: 0x21175c, 1355: 0x211754, 1361: 0x211750,
      1379: 0x940cb, 1391: 0x940cf, 1397: 0x940cb, 1415: 0x211763, 1434: 0x211763, 1448: 0x211763,
      1462: 0x940cf, 1477: 0x940cf, 1524: 0x306a74, 1562: 0x306a74, 1569: 0x306a74, 1579: 0x306b34,
      1588: 0x307e88, 1595: 0x307e88, 1601: 0x306b34, 1608: 0x307e88, 1613: 0x306b34,
      1629: 0x307e74, 1637: 0x94010, 1643: 0x307e74}),
    ('sequence_start_retained_355', 'fate/start_sequence.asm', 'startseq.bin', 0x12332, 6, {}),
    *((name, 'engine/clipmove.asm', 'clipmove.bin', address, size,
       {site + 0x5291f - address: target for site, target in CLIPMOVE_POINTERS.items()
        if address <= site + 0x5291f < address + size})
      for name, address, size in CLIPMOVE_PARTS),
    ('setupslopevlin2_', 'engine/slope2set.asm', 'slope2set.bin', 0x74e70, 71, {2: 478940, 8: 478969, 14: 478948, 20: 478981, 26: 478925, 32: 478960, 38: 478992, 60: 478919, 66: 478954}),
    ('slopevlin2_', 'engine/slope2.asm', 'slope2.bin', 0x74ec0, 90, {16: 3173028, 22: 3173032, 51: 3173036, 63: 3173040}),
    ('sethlinesizes_', 'engine/hspan.asm', 'hspan.bin', 0x73ff0, 157, {1: 475604, 6: 475630, 11: 475410, 18: 475484, 23: 475524, 28: 475557, 33: 475607, 39: 475488, 45: 475528, 51: 475561, 57: 475698, 63: 475729, 69: 475763, 75: 475800, 81: 475491, 87: 475531, 93: 475564, 99: 475721, 105: 475755, 111: 475792, 117: 475826, 134: 475700, 140: 475731, 146: 475771, 152: 475802}),
    ('hlineasm4_', 'engine/hspan.asm', 'hspan.bin', 0x74150, 380, {31: 3173028, 37: 3173032, 71: 3173028, 77: 3173032, 104: 3173028, 110: 3173032, 152: 3173028, 160: 475706, 165: 475737, 170: 475780, 175: 475808, 182: 3173032, 189: 475712, 194: 475743, 199: 475786, 204: 475814}),
    ('strcat_', 'runtime/strcat.asm', 'strcat.bin', 0x60223, 55, {}),
    ('mvlineasm4_', 'engine/mvcol4.asm', 'mvcol4.bin', 0x74660, 631, {2: 2199616, 8: 2199620, 13: 477066, 19: 477033, 24: 2199624, 30: 2199628, 35: 476998, 41: 476992, 46: 2199568, 52: 2199572, 57: 477076, 63: 477049, 68: 2199576, 74: 2199580, 79: 477013, 85: 477019, 90: 2199584, 96: 2199588, 105: 477060, 111: 477043, 116: 2199592, 122: 2199596, 127: 476986, 133: 476980, 141: 2199600, 147: 2199604, 153: 2199608, 159: 2199612, 171: 3173036, 326: 477152, 338: 3173036, 350: 2199600, 356: 2199604, 362: 2199608, 368: 2199612}),
    ('vlineasm4_', 'engine/vcol4.asm', 'vcol4.bin', 0x74510, 331, {2: 2199584, 8: 2199588, 13: 476634, 19: 476646, 24: 2199592, 30: 2199596, 35: 476692, 41: 476686, 46: 2199616, 52: 2199620, 57: 476652, 63: 476640, 68: 2199624, 74: 2199628, 79: 476698, 85: 476680, 90: 2199568, 96: 2199572, 101: 476669, 107: 476658, 112: 2199576, 118: 2199580, 123: 476710, 129: 476704, 140: 3173296, 147: 476723, 153: 2199600, 159: 2199604, 165: 2199608, 171: 2199612, 307: 2199600, 313: 2199604, 319: 2199608, 325: 2199612}),
    ('prevlineasm1_', 'engine/pvcol1.asm', 'pvcol1.bin', 0x74320, 22, {}),
    ('vlineasm1_', 'engine/vcol1.asm', 'vcol1.bin', 0x74340, 39, {}),
    ('mvlineasm1_', 'engine/mvcol1.asm', 'mvcol1.bin', 0x74370, 39, {}),
    ('spritevline_', 'engine/sprcol.asm', 'sprcol.bin', 0x74910, 56, {}),
    ('mspritevline_', 'engine/msprcol.asm', 'msprcol.bin', 0x74980, 60, {}),
    ('tspritevline_', 'engine/tsprcol.asm', 'tsprcol.bin', 0x749f0, 85, {}),
    ('tvlineasm2_', 'engine/tvline2.asm', 'tvline2.bin', 0x74d50, 286, {5: 478702, 10: 3173028, 15: 478708, 21: 478714, 27: 478723, 32: 3173032, 39: 478737, 44: 478642, 50: 478786, 60: 478810, 66: 478776, 71: 478666, 274: 3173028, 280: 3173032}),
    ('__GETDS', 'runtime/getds.asm', 'getds.bin', 0x601d4, 9, {4: 0x601dd}),
    ('tvlineasm1_', 'engine/tvline.asm', 'tvline.bin', 0x744d0, 60, {8: 0x744ef}),
    ('mhline_', 'engine/mhline.asm', 'mhline.bin', 0x74a80, 80,
     {1: 0x74b4a, 6: 0x74b63, 11: 0x74aec, 16: 0x306aac, 21: 0x74b24,
      26: 0x74b75, 31: 0x74b7d, 36: 0x74b9d, 41: 0x74b00, 46: 0x306aa4,
      51: 0x74b37, 56: 0x74b50, 61: 0x306aa8, 66: 0x74b44, 71: 0x74b5d}),
    ('mhlineskipmodify_', 'engine/mhline.asm', 'mhline.bin', 0x74ad0, 225,
     {22: 0x306aa4, 34: 0x306aa8}),
    ('thline_', 'engine/thline.asm', 'thline.bin', 0x74bf0, 80,
     {1: 0x74cb0, 6: 0x74cc9, 11: 0x74c5e, 16: 0x306aac, 21: 0x74cdf,
      26: 0x74cf6, 31: 0x74c72, 36: 0x306aa4, 41: 0x74c9d, 46: 0x74cb6,
      51: 0x306aa8, 56: 0x74caa, 61: 0x74cc3}),
    ('thlineskipmodify_', 'engine/thline.asm', 'thline.bin', 0x74c40, 210,
     {24: 0x306aa4, 36: 0x306aa8}),
]
NON_ROUTINE_UNITS = [
    ('capture_after_open', 'engine/screencapture.asm', 'screencapture.bin', 0x4c402, 13, {}),
    ('capture_header_join', 'engine/screencapture.asm', 'screencapture.bin', 0x4c4a9, 2, {}),
    ('capture_palette_choose', 'engine/screencapture.asm', 'screencapture.bin', 0x4c803, 2, {}),
    ('capture_palette_join', 'engine/screencapture.asm', 'screencapture.bin', 0x4c814, 2, {}),
    ('capture_flush_nonempty', 'engine/screencapture.asm', 'screencapture.bin', 0x4c853, 2, {}),
    ('capture_flush_descriptor', 'engine/screencapture.asm', 'screencapture.bin', 0x4c85a, 4, {}),
    ('capture_flush_status', 'engine/screencapture.asm', 'screencapture.bin', 0x4c867, 10, {}),
    ('capture_return', 'engine/screencapture.asm', 'screencapture.bin', 0x4c887, 8, {}),
    ('code_padding_5d088', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x5d088, 2, {}),
    ('code_padding_5ff05', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x5ff05, 3, {}),
    ('code_padding_60321', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x60321, 1, {}),
    ('code_padding_6439b', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6439b, 1, {}),
    ('code_padding_64cfb', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x64cfb, 1, {}),
    ('code_padding_67571', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x67571, 1, {}),
    ('code_padding_67a41', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x67a41, 3, {}),
    ('code_padding_67afa', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x67afa, 2, {}),
    ('code_padding_6a391', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6a391, 1, {}),
    ('code_padding_6a605', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6a605, 1, {}),
    ('code_padding_6a8e7', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6a8e7, 1, {}),
    ('code_padding_6ad8d', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6ad8d, 1, {}),
    ('code_padding_6bdb7', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6bdb7, 1, {}),
    ('code_padding_6dcfa', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6dcfa, 2, {}),
    ('code_padding_6e78d', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x6e78d, 1, {}),
    ('code_padding_73fe8', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x73fe8, 8, {}),
    ('code_padding_7408d', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7408d, 3, {}),
    ('code_padding_740dc', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x740dc, 4, {}),
    ('code_padding_74104', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74104, 12, {}),
    ('code_padding_74142', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74142, 14, {}),
    ('code_padding_742cc', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x742cc, 4, {}),
    ('code_padding_742ef', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x742ef, 1, {}),
    ('code_padding_7430a', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7430a, 6, {}),
    ('code_padding_74316', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74316, 10, {}),
    ('code_padding_74336', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74336, 10, {}),
    ('code_padding_74367', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74367, 9, {}),
    ('code_padding_74397', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74397, 9, {}),
    ('code_padding_743ce', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x743ce, 2, {}),
    ('code_padding_7444f', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7444f, 1, {}),
    ('code_padding_744cf', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x744cf, 1, {}),
    ('code_padding_7450c', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7450c, 4, {}),
    ('code_padding_7465b', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7465b, 5, {}),
    ('code_padding_748d7', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x748d7, 9, {}),
    ('code_padding_7490e', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7490e, 2, {}),
    ('code_padding_74948', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74948, 8, {}),
    ('code_padding_7497e', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x7497e, 2, {}),
    ('code_padding_749bc', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x749bc, 4, {}),
    ('code_padding_749ee', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x749ee, 2, {}),
    ('code_padding_74a45', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74a45, 11, {}),
    ('code_padding_74a74', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74a74, 12, {}),
    ('code_padding_74bb1', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74bb1, 15, {}),
    ('code_padding_74be4', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74be4, 12, {}),
    ('code_padding_74d12', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74d12, 14, {}),
    ('code_padding_74d43', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74d43, 13, {}),
    ('code_padding_74e6e', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74e6e, 2, {}),
    ('code_padding_74eb7', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74eb7, 9, {}),
    ('code_padding_74f1a', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74f1a, 6, {}),
    ('code_padding_74f65', 'runtime/remaining_code_padding.asm', 'remaining_code_padding.bin', 0x74f65, 11, {}),
    ('raster_alignment_75075', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x75075, 11, {}),
    ('raster_alignment_75112', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x75112, 14, {}),
    ('raster_alignment_7522f', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x7522f, 1, {}),
    ('raster_alignment_7524e', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x7524e, 2, {}),
    ('raster_alignment_752a4', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x752a4, 12, {}),
    ('raster_alignment_75307', 'engine/sprite_raster_alignment.asm', 'sprite_raster_alignment.bin', 0x75307, 9, {}),
    ('audio_input_dispatch_zero_tail', 'runtime/audio_input_dispatch_zero_tail.asm',
     'audio_input_dispatch_zero_tail.bin', 0x6bfb9, 512, {}),
    ('audio_output_dispatch_zero_tail', 'runtime/audio_output_dispatch_zero_tail.asm',
     'audio_output_dispatch_zero_tail.bin', 0x6dd7d, 896, {}),
    ('page_present_dispatch', 'engine/page_present_dispatch.asm', 'page_present_dispatch.bin', 0x4b47e, 24,
     {0: 0x4b624, 4: 0x4b874, 8: 0x4b8df, 12: 0x4b8f3, 16: 0x4b91b, 20: 0x4b93d}),
    ('page_present_alignment', 'engine/page_present_alignment.asm', 'page_present_alignment.bin',
     0x4b47c, 2, {}),
    ('serial_dispatch_alignment', 'fate/initialize_serial_network.asm', 'initialize_serial_network.bin', 0x41a45, 1,
     {}),
    ('retrace_alignment', 'fate/wait_vertical_retrace.asm', 'wait_vertical_retrace.bin', 0x40b81, 1, {}),
    ('difficulty_dispatch_alignment', 'fate/run_difficulty_menu.asm', 'run_difficulty_menu.bin', 0x3ae6b, 1,
     {}),
    ('audio_dispatch_alignment', 'fate/run_audio_menu.asm', 'run_audio_menu.bin', 0x3af2b, 1,
     {}),
    ('help_dispatch_alignment', 'fate/run_help_menu.asm', 'run_help_menu.bin', 0x3a8ab, 1,
     {}),
    ('main_menu_alignment', 'fate/dispatch_main_menu.asm', 'main_menu_table.bin', 0x3a127, 1,
     {}),
    ('main_menu_dispatch', 'fate/dispatch_main_menu.asm', 'main_menu_table.bin', 0x3a128, 32,
     {0: 0x3a1dd, 4: 0x3a298, 8: 0x3a2a2, 12: 0x3a2df, 16: 0x3a2e9, 20: 0x3a2f3, 24: 0x3a2f3, 28: 0x3a302}),
    ('settings_dispatch_alignment', 'fate/run_settings_menu.asm', 'run_settings_menu.bin', 0x39756, 2,
     {}),
    ('menu_entry_alignment', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 0x38aa2, 2,
     {}),
    ('menu_entry_dispatch', 'fate/draw_menu_entries.asm', 'draw_menu_entries.bin', 0x38aa4, 28,
     {0: 0x38d76, 4: 0x38fec, 8: 0x38eac, 12: 0x38e1d, 16: 0x38e1d, 20: 0x38e77, 24: 0x38fb2}),
    ('apply_video_mode_alignment', 'fate/apply_video_mode.asm', 'apply_video_mode.bin', 0x370ec, 2,
     {}),
    ('parse_video_mode_alignment', 'fate/parse_video_mode.asm', 'parse_video_mode.bin', 0x36bfc, 2,
     {}),
    ('prompt_video_mode_alignment', 'fate/prompt_video_mode.asm', 'prompt_video_mode.bin', 0x36cf1, 1,
     {}),
    ('video_mode_default', 'fate/video_mode_default.asm', 'video_mode_default.bin', 0x3694a, 8, {}),
    ('player_palette_dispatch', 'fate/initialize_board_entry.asm', 'initialize_board_entry.bin', 0x2e133, 28,
     {0: 0x2e274, 4: 0x2e28e, 8: 0x2e2a8, 12: 0x2e2c2, 16: 0x2e2d9, 20: 0x2e2f0, 24: 0x2e307}),
    ('quadrant_view_dispatch', 'fate/gameplay_frame.asm', 'gameplay_frame.bin', 0x2c43d, 16,
     {0: 0x2c839, 4: 0x2c841, 8: 0x2c849, 12: 0x2c852}),
    ('grid_view_dispatch', 'fate/gameplay_frame.asm', 'gameplay_frame.bin', 0x2c44d, 64,
     {0: 0x2c8d2, 4: 0x2c8df, 8: 0x2c8ee, 12: 0x2c8fb, 16: 0x2c90c, 20: 0x2c919, 24: 0x2c928, 28: 0x2c935, 32:
      0x2c946, 36: 0x2c953, 40: 0x2c959, 44: 0x2c966, 48: 0x2c970, 52: 0x2c981, 56: 0x2c98d, 60: 0x2c995}),
    ('encounter_save_ebp', 'fate/level_encounter.asm', 'level_encounter.bin', 0x1df33, 1, {}),
    ('encounter_restore_ebp', 'fate/level_encounter.asm', 'level_encounter.bin', 0x1e416, 1, {}),
    ('level_encounter_spawn_positions', 'fate/level_encounter.asm', 'level_encounter.bin', 0x1de8e, 128, {}),
    ('level_encounter_spawn_counts', 'fate/level_encounter.asm', 'level_encounter.bin', 0x1df0e, 32, {}),
    ('sector_panning_dispatch', 'fate/sector_panning.asm', 'sector_panning.bin', 0x11e5e, 48,
     {0: 0x11ef6, 4: 0x11f04, 8: 0x11ef9, 12: 0x11f0f, 16: 0x11f1a, 20: 0x11f22,
      24: 0x11f28, 28: 0x11f50, 32: 0x11f58, 36: 0x11f60, 40: 0x11f8c, 44: 0x11f6f}),
    ('banked_layout_table', 'runtime/graphics_banked_mode.asm', 'graphics_banked_mode.bin', 0x70b06, 24,
     {0: 0x70ba0, 4: 0x70be4, 8: 0x70c28, 12: 0x70c6c, 16: 0x70c91, 20: 0x70cb6}),
    ('extended_mode_table', 'runtime/graphics_extended_mode.asm', 'graphics_extended_mode.bin', 0x70744, 48,
     {0: 0x70795, 4: 0x70862, 8: 0x708d3, 12: 0x70915, 16: 0x7096a, 20: 0x7096a, 24: 0x7096a, 28: 0x709e2, 32: 0x70a3c, 36: 0x7096a, 40: 0x7099e, 44: 0x70ab3}),
    ('byte_pixel_action_table', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x7278a, 16,
     {0: 0x7276a, 4: 0x71dc5, 8: 0x72765, 12: 0x71ddf}),
    ('two_plane_color_map', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x7221b, 4, {}),
    ('two_bit_color_expansion', 'runtime/graphics_packed_spans.asm', 'graphics_packed_spans.bin', 0x71f5f, 4, {}),
    ('bitmap_action_table', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71e8b, 16,
     {0: 0x73bd1, 4: 0x73c16, 8: 0x73be8, 12: 0x73bff}),
    ('pixel_action_table', 'runtime/graphics_packed_pixels.asm', 'graphics_packed_pixels.bin', 0x71eab, 16,
     {0: 0x71dd3, 4: 0x71dc5, 8: 0x71dca, 12: 0x71ddf}),
    ('graphics_bitmap_masks', 'runtime/graphics_bitmap_bits.asm', 'graphics_bitmap_bits.bin', 0x73b48, 24, {}),
    ('interrupt_vector_thunks', 'runtime/dos_interrupt_frames.asm', 'dos_interrupt_frames.bin', 0x67174, 768, {}),
    ('audio_input_dispatch', 'runtime/audio_input_dispatch.asm', 'audio_input_dispatch.bin', 0x6bdb9, 512,
     {i * 4: target for i, target in enumerate((
         0x6c1b9, 0x6c1d7, 0x6c1fa, 0x6c219, 0x6c23d, 0x6c25e, 0x6c284, 0x6c2a6,
         0x6c2cd, 0x6c2ee, 0x6c31a, 0x6c33d, 0x6c36b, 0x6c392, 0x6c3c4, 0x6c3ed,
         0x6c421, 0x6c448, 0x6c474, 0x6c4a1, 0x6c4d3, 0x6c4fd, 0x6c52c, 0x6c55c,
         0x6c591, 0x6c5c0, 0x6c5fa, 0x6c62b, 0x6c667, 0x6c69c, 0x6c6dc, 0x6c713,
         0x6c755, 0x6c77f, 0x6c7ae, 0x6c7d9, 0x6c809, 0x6c847, 0x6c88a, 0x6c8c9,
         0x6c90d, 0x6c93a, 0x6c972, 0x6c9a1, 0x6c9db, 0x6ca1a, 0x6ca64, 0x6caa5,
         0x6caf1, 0x6cb24, 0x6cb5c, 0x6cb95, 0x6cbd3, 0x6cc1a, 0x6cc66, 0x6ccb3,
         0x6cd05, 0x6cd40, 0x6cd86, 0x6cdc3, 0x6ce0b, 0x6ce58, 0x6ceb0, 0x6ceff,
         0x6cf59, 0x6cf77, 0x6cf9a, 0x6cfb9, 0x6cfdd, 0x6cffe, 0x6d024, 0x6d046,
         0x6d06d, 0x6d08e, 0x6d0ba, 0x6d0dd, 0x6d10b, 0x6d132, 0x6d164, 0x6d18d,
         0x6d1c1, 0x6d1e8, 0x6d214, 0x6d241, 0x6d273, 0x6d29d, 0x6d2cc, 0x6d2fc,
         0x6d331, 0x6d360, 0x6d39a, 0x6d3cb, 0x6d407, 0x6d43c, 0x6d47c, 0x6d4b3,
         0x6d4f5, 0x6d51f, 0x6d54e, 0x6d579, 0x6d5a9, 0x6d5e7, 0x6d62a, 0x6d669,
         0x6d6ad, 0x6d6da, 0x6d712, 0x6d741, 0x6d77b, 0x6d7ba, 0x6d804, 0x6d845,
         0x6d891, 0x6d8c4, 0x6d8fc, 0x6d935, 0x6d973, 0x6d9ba, 0x6da06, 0x6da53,
         0x6daa5, 0x6dae0, 0x6db26, 0x6db63, 0x6dbab, 0x6dbf8, 0x6dc50, 0x6dc9f,
     ))}),
    ('audio_output_dispatch', 'runtime/audio_output_dispatch.asm', 'audio_output_dispatch.bin', 0x6dcfd, 128,
     {i * 4: target for i, target in enumerate((
         0x6e0fd, 0x6e10b, 0x6e11a, 0x6e12d, 0x6e141, 0x6e155, 0x6e16b, 0x6e18a,
         0x6e1ab, 0x6e1b9, 0x6e1c8, 0x6e1db, 0x6e1ef, 0x6e203, 0x6e219, 0x6e238,
         0x6e259, 0x6e283, 0x6e2ae, 0x6e2dd, 0x6e30d, 0x6e35b, 0x6e3ab, 0x6e404,
         0x6e45f, 0x6e489, 0x6e4b4, 0x6e4e3, 0x6e513, 0x6e561, 0x6e5b1, 0x6e60a,
     ))}),
    ('fcompp_table', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x69220, 32, {0x0: 0x68984, 0x4: 0x69240, 0x8: 0x68984, 0xc: 0x68984, 0x10: 0x68984, 0x14: 0x68984, 0x18: 0x68984, 0x1c: 0x68984}),
    ('fnstsw_table', 'runtime/fpu_register_pop.asm', 'fpu_register_pop.bin', 0x693d5, 32, {0x0: 0x69556, 0x4: 0x68984, 0x8: 0x68984, 0xc: 0x68984, 0x10: 0x68984, 0x14: 0x68984, 0x18: 0x68984, 0x1c: 0x68984}),
    ('fucompp_table', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x68f8e, 32, {0x0: 0x68984, 0x4: 0x68fae, 0x8: 0x68984, 0xc: 0x68984, 0x10: 0x68984, 0x14: 0x68984, 0x18: 0x68984, 0x1c: 0x68984}),
    ('fpu_control_table', 'runtime/fpu_register_tail.asm', 'fpu_register_tail.bin', 0x69017, 32, {0x0: 0x68984, 0x4: 0x68984, 0x8: 0x69037, 0xc: 0x69043, 0x10: 0x68984, 0x14: 0x68984, 0x18: 0x68984, 0x1c: 0x68984}),
    ('d9_math_table', 'runtime/fpu_d9_math.asm', 'fpu_d9_math.bin', 0x68e76, 32, {0x0: 0x68e96, 0x4: 0x68ec0, 0x8: 0x68f07, 0xc: 0x68f14, 0x10: 0x694cd, 0x14: 0x694e5, 0x18: 0x68f6c, 0x1c: 0x68f79}),
    ('d9_stack_table', 'runtime/fpu_d9_stack.asm', 'fpu_d9_stack.bin', 0x68d6c, 32, {0x0: 0x68d8c, 0x4: 0x68d99, 0x8: 0x68de0, 0xc: 0x693f5, 0x10: 0x6943e, 0x14: 0x694a3, 0x18: 0x68e2c, 0x1c: 0x68e4d}),
    ('sign_test_table', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68ad0, 32, {0x0: 0x68af0, 0x4: 0x68afd, 0x8: 0x68984, 0xc: 0x68984, 0x10: 0x68b0a, 0x14: 0x68b3b, 0x18: 0x68984, 0x1c: 0x68984}),
    ('constant_table', 'runtime/fpu_d9_constants.asm', 'fpu_d9_constants.bin', 0x68b51, 32, {0x0: 0x68b71, 0x4: 0x68bb4, 0x8: 0x68bf9, 0xc: 0x68c3e, 0x10: 0x68c83, 0x14: 0x68cc8, 0x18: 0x68d0d, 0x1c: 0x68984}),
    ('fnop_table', 'runtime/fpu_register.asm', 'fpu_register.bin', 0x68991, 32, {0x0: 0x689b1, 0x4: 0x68984, 0x8: 0x68984, 0xc: 0x68984, 0x10: 0x68984, 0x14: 0x68984, 0x18: 0x68984, 0x1c: 0x68984}),
    ('extender_entry_alignment', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67ddd, 3, {}),
    ('alternate_entry_alignment', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67e2a, 2, {}),
    ('emulator_entry_alignment', 'runtime/fpu_exception_entries.asm', 'fpu_exception_entries.bin', 0x67e4f, 1, {}),
    ('stack_helper_separator', 'runtime/stack_checks.asm', 'stack_checks.bin', 0x6700f, 1, {}),
    ('step_up_80_fragment_length', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x7221f, 1, {}),
    ('step_down_80_fragment_length', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x72224, 1, {}),
    ('step_up_40_fragment_length', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x72229, 1, {}),
    ('step_down_40_fragment_length', 'runtime/graphics_planar_device.asm', 'graphics_planar_device.bin', 0x7222e, 1, {}),
    ('step_byte_up_320_fragment_length', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x7276e, 1, {}),
    ('step_byte_down_320_fragment_length', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72776, 1, {}),
    ('step_byte_left_fragment_length', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x7277e, 1, {}),
    ('step_byte_right_fragment_length', 'runtime/graphics_byte_device.asm', 'graphics_byte_device.bin', 0x72781, 1, {}),
    ('step_byte_up_100_fragment_length', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72a80, 1, {}),
    ('step_byte_down_100_fragment_length', 'runtime/graphics_banked_device.asm', 'graphics_banked_device.bin', 0x72a85, 1, {}),
    ('toupper_padding', 'runtime/runtime_text_and_fill.asm', 'runtime_text_and_fill.bin', 0x62ddc, 4, {}),
    ('fill_alignment', 'runtime/runtime_text_and_fill.asm', 'runtime_text_and_fill.bin', 0x62e11, 6, {}),

    ('getds_selector', 'runtime/getds_selector.asm', 'getds_selector.bin', 0x601dd, 3, {}),
    ('clearallviews_dispatch', 'engine/clearallviews_dispatch.asm', 'clearallviews_dispatch.bin', 0x5d08a, 32, CLEARALLVIEWS_DISPATCH_POINTERS),
    ('presentation_tables', 'fate/presentation_tables.asm', 'prestabs.bin', 0x347bb, 60, {}),
]
NON_ROUTINE_KINDS = {'toupper_padding': 'zero padding before fill routines', 'fill_alignment': 'NOP padding between fill routines', 'getds_selector': 'initialized selector and alignment in CODE'}
NON_ROUTINE_KINDS.update({name: 'length marker for C-replaced planar callback' for name in (
    'step_up_80_fragment_length', 'step_down_80_fragment_length',
    'step_up_40_fragment_length', 'step_down_40_fragment_length',
)})
NON_ROUTINE_KINDS.update({name: 'length marker for C-replaced byte callback' for name in (
    'step_byte_up_320_fragment_length', 'step_byte_down_320_fragment_length',
    'step_byte_left_fragment_length', 'step_byte_right_fragment_length',
    'step_byte_up_100_fragment_length', 'step_byte_down_100_fragment_length',
)})
PUBLIC_ENTRIES = {
    'step_banked_up_128': 0x72a8b,
    'step_banked_down_128': 0x72aa4,
    'step_banked_left': 0x72abd,
    'step_banked_right': 0x72ad5,
    'step_banked_up_640': 0x72aed,
    'step_banked_down_640': 0x72b06,
    'step_banked_up_800': 0x72b1f,
    'step_banked_down_800': 0x72b38,
    'step_banked_up_1024': 0x72b51,
    'step_banked_down_1024': 0x72b6a,
    'and_byte_pixel': 0x72765,
    'replace_byte_pixel': 0x7276a,
    'step_up_80': 0x72220,
    'step_down_80': 0x72225,
    'step_up_40': 0x7222a,
    'step_down_40': 0x7222f,
    'plot_planar_pixel': 0x72242,
    'spritevline_': 0x7492c, 'mspritevline_': 0x749a0,
    'plot_xor': 0x71dc5,
    'plot_and': 0x71dca,
    'plot_replace': 0x71dd3,
    'plot_or': 0x71ddf,
    'shift_right_variable': 0x71de4,
    'shift_right_one': 0x71ded,
    'shift_left_variable': 0x71df6,
    'shift_left_one': 0x71dff,
    'step_cga_up': 0x71e08,
    'step_cga_up_alternate': 0x71e28,
}
NON_ROUTINE_KINDS['apply_video_mode_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['menu_entry_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['settings_dispatch_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['main_menu_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['help_dispatch_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['difficulty_dispatch_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['audio_dispatch_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['retrace_alignment'] = 'alignment before retrace routine'
NON_ROUTINE_KINDS['serial_dispatch_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['raster_alignment_75075'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['raster_alignment_75112'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['raster_alignment_7522f'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['raster_alignment_7524e'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['raster_alignment_752a4'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['raster_alignment_75307'] = 'alignment between raster routines'
NON_ROUTINE_KINDS['page_present_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['interrupt_vector_thunks'] = 'indexed interrupt instruction thunks'
NON_ROUTINE_KINDS['parse_video_mode_alignment'] = 'alignment before dispatch table'
NON_ROUTINE_KINDS['prompt_video_mode_alignment'] = 'alignment before dispatch table'

NON_ROUTINE_KINDS['audio_input_dispatch_zero_tail'] = 'zero-filled tail of mixer dispatch region'
NON_ROUTINE_KINDS['audio_output_dispatch_zero_tail'] = 'zero-filled tail of mixer dispatch region'
NON_ROUTINE_KINDS.update({
    symbol: 'inter-routine alignment or zero fill'
    for symbol, *_ in NON_ROUTINE_UNITS if symbol.startswith('code_padding_')
})

GROUP_SLICES = {


    'menu_entries_entry': (30, 379),
    'menu_entries_asm_38bdb': (33, 379),
    'menu_entries_asm_38c21': (35, 379),
    'draw_menu_entries_asm_38c30': (39, 379),
    'draw_menu_entries_asm_38c34': (41, 379),
    'menu_entries_asm_38c40': (47, 379),
    'menu_entries_asm_38c47': (49, 379),
    'menu_entries_asm_38c4f': (51, 379),
    'menu_entries_asm_38c60': (53, 379),
    'draw_menu_entries_asm_38c7c': (55, 379),
    'menu_entries_asm_38c92': (57, 379),
    'menu_entries_asm_38c99': (59, 379),
    'draw_menu_entries_asm_38cb3': (81, 379),
    'draw_menu_entries_asm_38cc3': (89, 379),
    'draw_menu_entries_asm_38d0c': (154, 379),
    'draw_menu_entries_asm_38d15': (156, 379),
    'draw_menu_entries_asm_38d34': (158, 379),
    'draw_menu_entries_asm_38d58': (161, 379),
    'draw_menu_entries_asm_38d5e': (163, 379),
    'menu_entries_asm_38d95': (187, 379),
    'menu_entries_asm_38dd7': (191, 379),
    'menu_entries_asm_38de6': (195, 379),
    'menu_entries_asm_38df9': (197, 379),
    'menu_entries_asm_38e11': (215, 379),
    'draw_menu_entries_asm_38e2a': (229, 379),
    'draw_menu_entries_asm_38e31': (233, 379),
    'draw_menu_entries_asm_38e4c': (258, 379),
    'draw_menu_entries_asm_38e58': (264, 379),
    'draw_menu_entries_asm_38e62': (270, 379),
    'draw_menu_entries_asm_38e65': (272, 379),
    'draw_menu_entries_asm_38e72': (274, 379),
    'draw_menu_entries_asm_38e85': (290, 379),
    'draw_menu_entries_asm_38e8f': (294, 379),
    'draw_menu_entries_asm_38e97': (298, 379),
    'draw_menu_entries_asm_38e9a': (300, 379),
    'draw_menu_entries_asm_38ea7': (302, 379),
    'menu_entries_asm_38eb5': (307, 379),
    'menu_entries_asm_38ed0': (311, 379),
    'menu_entries_asm_38ee0': (315, 379),
    'menu_entries_asm_38ef8': (319, 379),
    'menu_entries_asm_38f3f': (326, 379),
    'menu_entries_asm_38f48': (330, 379),
    'draw_menu_entries_asm_38fa4': (333, 379),
    'menu_entries_asm_3900c': (337, 379),
    'menu_entries_asm_39020': (341, 379),
    'menu_entries_asm_39026': (345, 379),
    'menu_entries_asm_3902c': (349, 379),
    'menu_entries_asm_39033': (354, 379),
    'draw_menu_entries_asm_390a8': (359, 379),
    'menu_entry_alignment': (0, 379),
    'menu_entry_dispatch': (2, 379),

    'screencapture_': (0, 848),
    'capture_after_open': (14, 848),
    'capture_header_join': (27, 848),
    'capture_pixels_asm_4c528': (54, 848),
    'capture_pixels_geometry_tail': (120, 848),
    'capture_pixels_display_tail': (102, 848),
    'capture_pixels_asm_4c576': (132, 848),
    'capture_pixels_tail': (568, 848),
    'capture_palette_choose': (769, 848),
    'capture_palette_join': (771, 848),
    'capture_palette_flush': (773, 848),
    'capture_flush_nonempty': (824, 848),
    'capture_flush_descriptor': (826, 848),
    'capture_flush_status': (830, 848),
    'capture_return': (840, 848),
    'code_base_trap': (0, 19),
    'code_padding_5d088': (0, 257),
    'code_padding_5ff05': (2, 257),
    'code_padding_60321': (5, 257),
    'code_padding_6439b': (6, 257),
    'code_padding_64cfb': (7, 257),
    'code_padding_67571': (8, 257),
    'code_padding_67a41': (9, 257),
    'code_padding_67afa': (12, 257),
    'code_padding_6a391': (14, 257),
    'code_padding_6a605': (15, 257),
    'code_padding_6a8e7': (16, 257),
    'code_padding_6ad8d': (17, 257),
    'code_padding_6bdb7': (18, 257),
    'code_padding_6dcfa': (19, 257),
    'code_padding_6e78d': (21, 257),
    'code_padding_73fe8': (22, 257),
    'code_padding_7408d': (30, 257),
    'code_padding_740dc': (33, 257),
    'code_padding_74104': (37, 257),
    'code_padding_74142': (49, 257),
    'code_padding_742cc': (63, 257),
    'code_padding_742ef': (67, 257),
    'code_padding_7430a': (68, 257),
    'code_padding_74316': (74, 257),
    'code_padding_74336': (84, 257),
    'code_padding_74367': (94, 257),
    'code_padding_74397': (103, 257),
    'code_padding_743ce': (112, 257),
    'code_padding_7444f': (114, 257),
    'code_padding_744cf': (115, 257),
    'code_padding_7450c': (116, 257),
    'code_padding_7465b': (120, 257),
    'code_padding_748d7': (125, 257),
    'code_padding_7490e': (134, 257),
    'code_padding_74948': (136, 257),
    'code_padding_7497e': (144, 257),
    'code_padding_749bc': (146, 257),
    'code_padding_749ee': (150, 257),
    'code_padding_74a45': (152, 257),
    'code_padding_74a74': (163, 257),
    'code_padding_74bb1': (175, 257),
    'code_padding_74be4': (190, 257),
    'code_padding_74d12': (202, 257),
    'code_padding_74d43': (216, 257),
    'code_padding_74e6e': (229, 257),
    'code_padding_74eb7': (231, 257),
    'code_padding_74f1a': (240, 257),
    'code_padding_74f65': (246, 257),
    'raster_alignment_75075': (0, 49),
    'raster_alignment_75112': (11, 49),
    'raster_alignment_7522f': (25, 49),
    'raster_alignment_7524e': (26, 49),
    'raster_alignment_752a4': (28, 49),
    'raster_alignment_75307': (40, 49),
    'serial_dispatch_alignment': (0, 1),
    'retrace_alignment': (0, 24),
    'difficulty_dispatch_alignment': (0, 1),
    'audio_dispatch_alignment': (0, 1),
    'help_dispatch_alignment': (0, 1),
    'main_menu_alignment': (0, 33),
    'main_menu_dispatch': (1, 33),
    'settings_dispatch_alignment': (0, 2),
    'quadrant_view_dispatch': (0, 3456),
    'grid_view_dispatch': (16, 3456),
    'render_gameplay_frame': (80, 3456),
    'level_encounter_spawn_positions': (0, 759),
    'level_encounter_spawn_counts': (128, 759),
    'encounter_spawn_prefix': (161, 759),
    'encounter_restore_ebp': (758, 759),
    'encounter_save_ebp': (160, 759),
    'write_text_window': (0, 686),
    'scroll_text_window': (291, 746),
    'move_graphics_rows': (0, 531),
    'move_text_rows_prefix': (305, 531),
    'move_text_rows_suffix': (515, 531),
    'draw_text_character': (0, 593),
    'configure_text_rows_in_text_mode': (230, 1383),
    'configure_text_rows_in_graphics_mode': (554, 1383),
    'configure_other_text_font_prefix': (1148, 1383),
    'configure_other_text_font_suffix': (1209, 1383),
    'banked_layout_table': (0, 521),
    'set_banked_graphics_mode': (24, 521),
    'extended_mode_table': (0, 962),
    'set_extended_graphics_mode': (48, 962),
    'draw_banked_span': (0, 315),
    'draw_patterned_banked_span': (49, 315),
    'blit_banked_pixels': (105, 315),
    'capture_banked_pixels': (161, 315),
    'scan_banked_pixels_left': (215, 315),
    'scan_banked_pixels_right': (261, 315),
    'select_indexed_b2_bank': (0, 588),
    'select_segment_bank_3cd_shift3': (45, 588),
    'select_segment_bank_3cd': (80, 588),
    'select_segment_bank_3df': (115, 588),
    'select_sequencer_0e_bank': (150, 588),
    'select_extended_10_bank': (188, 588),
    'select_sequencer_06_bank': (234, 588),
    'select_crtc_35_bank': (279, 588),
    'step_byte_up_100_fragment_length': (330, 588),
    'step_byte_down_100_fragment_length': (335, 588),
    'step_banked_up_128': (340, 588),
    'step_banked_down_128': (365, 588),
    'step_banked_left': (390, 588),
    'step_banked_right': (414, 588),
    'step_banked_up_640': (438, 588),
    'step_banked_down_640': (463, 588),
    'step_banked_up_800': (488, 588),
    'step_banked_down_800': (513, 588),
    'step_banked_up_1024': (538, 588),
    'step_banked_down_1024': (563, 588),
    'and_byte_pixel': (0, 466),
    'replace_byte_pixel': (5, 466),
    'step_byte_up_320_fragment_length': (10, 466),
    'step_byte_down_320_fragment_length': (18, 466),
    'step_byte_left_fragment_length': (26, 466),
    'step_byte_right_fragment_length': (29, 466),
    'read_byte_pixel': (32, 466),
    'byte_pixel_action_table': (38, 466),
    'draw_byte_span': (54, 466),
    'draw_patterned_byte_span': (84, 466),
    'blit_byte_pixels': (150, 466),
    'copy_byte_pixels': (196, 466),
    'scan_byte_pixels_left': (205, 466),
    'scan_byte_pixels_right': (240, 466),
    'select_vbe_bank': (262, 466),
    'select_sequencer_bank': (307, 466),
    'select_graphics_controller_bank': (430, 466),
    'scan_interleaved_left': (0, 365),
    'scan_four_planes_left': (79, 365),
    'scan_interleaved_right': (140, 365),
    'scan_four_planes_right': (258, 365),
    'capture_interleaved_planes': (0, 469),
    'capture_even_planes': (60, 469),
    'capture_four_planes': (84, 469),
    'prepare_planar_capture': (107, 469),
    'capture_plane': (125, 469),
    'draw_planar_span': (171, 469),
    'draw_patterned_planar_span': (284, 469),
    'write_interleaved_planes': (0, 387),
    'write_even_planes': (104, 387),
    'write_four_planes': (127, 387),
    'prepare_planar_write': (149, 387),
    'write_plane': (182, 387),
    'write_plane_head': (278, 387),
    'write_plane_tail': (364, 387),
    'two_plane_color_map': (229, 361),
    'plot_planar_pixel': (267, 361),
    'read_even_planes': (289, 361),
    'read_interleaved_planes': (297, 361),
    'read_four_planes': (315, 361),
    'draw_mono_span': (0, 635),
    'draw_patterned_mono_span': (16, 635),
    'two_bit_color_expansion': (164, 635),
    'draw_two_bit_span': (168, 635),
    'draw_patterned_two_bit_span': (195, 635),
    'scan_packed_pixels_left': (414, 635),
    'scan_mono_pixels_right': (458, 635),
    'scan_two_bit_pixels_right': (544, 635),
    'plot_xor': (0, 247),
    'plot_and': (5, 247),
    'plot_replace': (14, 247),
    'plot_or': (26, 247),
    'shift_right_variable': (31, 247),
    'shift_right_one': (40, 247),
    'shift_left_variable': (49, 247),
    'shift_left_one': (58, 247),
    'step_cga_up': (67, 247),
    'step_cga_up_alternate': (99, 247),
    'read_mono_pixel': (131, 247),
    'read_two_bit_pixel': (146, 247),
    'blit_two_bit_with_action': (161, 247),
    'blit_two_bit': (185, 247),
    'bitmap_action_table': (199, 247),
    'select_bitmap_action': (215, 247),
    'pixel_action_table': (231, 247),
    'draw_clipped_patterned_line': (65, 417),
    'dispatch_device_line_tail': (298, 417),
    'dispatch_device_line_tail_after_c_branch': (308, 417),
    'dispatch_device_line_tail_after_pixel_shift': (384, 417),
    'graphics_bitmap_masks': (0, 386),
    'replace_masked_byte': (24, 386),
    'replace_byte_run': (39, 386),
    'and_masked_byte': (65, 386),
    'and_byte_run': (77, 386),
    'or_byte_run': (99, 386),
    'xor_byte_run': (121, 386),
    'select_bitmap_replace': (137, 386),
    'select_bitmap_and': (160, 386),
    'select_bitmap_or': (183, 386),
    'select_bitmap_xor': (206, 386),
    'blit_bitmap_bits': (229, 386),
    'clip_graphics_line': (104, 645),
    'draw_graphics_span': (0, 182),
    'double_to_float': (0, 506),
    'float_subtract': (76, 506),
    'float_add': (86, 506),
    'float_multiply': (259, 506),
    'float_divide': (378, 506),
    'square_root_extended': (0, 236),
    'evaluate_polynomial_in_place': (204, 236),
    'exp2_minus_one': (40, 508),
    'exp2_factors': (0, 508),
    'sine_coefficients': (0, 737),
    'cosine_coefficients': (90, 737),
    'trig_coefficient_skip': (180, 737),
    'trig_reduce_and_evaluate': (198, 737),
    'sine_extended': (701, 737),
    'cosine_extended': (711, 737),
    'tangent_extended': (724, 737),
    'log_denominator': (0, 627),
    'log_numerator': (30, 627),
    'log2_one_plus': (70, 627),
    'log2_multiply': (95, 627),
    'log2_extended': (162, 627),
    'dispatch_interrupt_registers': (62, 1052),
    'load_interrupt_registers': (118, 1052),
    'dispatch_interrupt_extended': (155, 1052),
    'load_interrupt_extended': (232, 1052),
    'interrupt_vector_thunks': (284, 1052),
    'start_real_mode_audio_service': (1003, 1331),
    'stop_real_mode_audio_service': (1111, 1331),
    'map_audio_physical_region': (1188, 1331),
    'free_audio_selector': (1242, 1331),
    'driver_command_11': (1284, 1331),
    'copy_driver_record': (692, 1331),
    'allocate_dos_paragraphs': (892, 1331),
    'probe_windows_driver_value': (481, 1331),
    'read_driver_command_table': (138, 1331),
    'release_dos_buffer': (0, 101),
    'copy_far_driver_interface_raw': (43, 101),
    'read_driver_image': (0, 49),
    'write_segment_buffer': (42, 49),
    'allocate_driver_memory': (0, 319),
    'release_driver_memory': (172, 319),
    'get_driver_alias': (226, 319),
    'lock_memory_region': (0, 122),
    'unlock_memory_region': (61, 122),
    'expand_dgroup': (175, 621),
    'resize_data_segment': (191, 385),
    'sbrk_prefix': (0, 385),
    'sbrk_suffix': (98, 385),
    'evaluate_polynomial': (0, 154),
    'evaluate_odd_polynomial': (82, 154),
    'pack_integer_with_sign_flag': (0, 85),
    'floor_extended_to_int32': (5, 85),
    'partial_remainder': (0, 225),
    'reduce_significands': (102, 225),
    'faddp': (0, 996),
    'fmulp': (75, 996),
    'dispatch_fcompp': (150, 996),
    'fcompp_table': (158, 996),
    'fcompp': (190, 996),
    'fsubrp': (287, 996),
    'fsubp': (362, 996),
    'fdivrp': (437, 996),
    'fdivp': (512, 996),
    'dispatch_fnstsw': (587, 996),
    'fnstsw_table': (595, 996),
    'fpatan': (627, 996),
    'fxtract': (700, 996),
    'fprem1': (801, 996),
    'frndint': (843, 996),
    'fscale': (867, 996),
    'fnstsw_ax': (980, 996),
    'dispatch_fucompp': (0, 189),
    'fucompp_table': (8, 189),
    'fucompp': (40, 189),
    'dispatch_fpu_control': (137, 189),
    'fpu_control_table': (145, 189),
    'fnclex': (177, 189),
    'fadd_sti_st0': (0, 281),
    'fmul_sti_st0': (21, 281),
    'fsubr_sti_st0': (42, 281),
    'fsub_sti_st0': (63, 281),
    'fdivr_sti_st0': (84, 281),
    'fdiv_sti_st0': (105, 281),
    'ffree_sti': (126, 281),
    'fst_sti': (157, 281),
    'fucom_sti': (201, 281),
    'fucomp_sti': (219, 281),
    'fstp_sti': (237, 281),
    'divide_extended': (0, 763),
    'divide_significands': (42, 763),
    'multiply_extended': (469, 763),
    'multiply_significands': (511, 763),
    'subtract_extended': (0, 468),
    'add_extended': (14, 468),
    'add_extended_stack': (56, 468),
    'add_significands': (104, 468),
    'dispatch_d9_math': (0, 280),
    'd9_math_table': (8, 280),
    'fprem': (40, 280),
    'fyl2xp1': (82, 280),
    'fsqrt': (153, 280),
    'fsincos': (166, 280),
    'fsin': (254, 280),
    'fcos': (267, 280),
    'dispatch_d9_stack': (0, 266),
    'd9_stack_table': (8, 266),
    'f2xm1': (40, 266),
    'fyl2x': (53, 266),
    'fptan': (124, 266),
    'fdecstp': (200, 266),
    'fincstp': (233, 266),
    'dispatch_sign_test': (0, 573),
    'sign_test_table': (8, 573),
    'fchs': (40, 573),
    'fabs': (53, 573),
    'ftst': (66, 573),
    'fxam': (115, 573),
    'dispatch_constant': (129, 573),
    'constant_table': (137, 573),
    'fld1': (169, 573),
    'fldl2t': (236, 573),
    'fldl2t_suffix': (281, 573),
    'fldl2e': (286, 573),
    'fldl2e_suffix': (331, 573),
    'fldpi': (336, 573),
    'fldpi_suffix': (381, 573),
    'fldlg2': (386, 573),
    'fldlg2_suffix': (431, 573),
    'fldln2': (436, 573),
    'fldln2_suffix': (481, 573),
    'fldz': (486, 573),
    'skip_register_operation': (0, 324),
    'dispatch_fnop': (5, 324),
    'fnop_table': (13, 324),
    'fnop': (45, 324),
    'fadd_st0_sti': (50, 324),
    'fmul_st0_sti': (71, 324),
    'fcom_sti': (92, 324),
    'fcomp_sti': (110, 324),
    'fsub_st0_sti': (128, 324),
    'fsubr_st0_sti': (149, 324),
    'fdiv_st0_sti': (170, 324),
    'fdivr_st0_sti': (191, 324),
    'fld_sti': (212, 324),
    'fxch_sti': (284, 324),

    'fiadd_m16int': (0, 542),
    'fimul_m16int': (33, 542),
    'ficom_m16int': (66, 542),
    'ficomp_m16int': (96, 542),
    'fisub_m16int': (126, 542),
    'fisubr_m16int': (159, 542),
    'fidiv_m16int': (192, 542),
    'fidivr_m16int': (225, 542),
    'fild_m16int': (258, 542),
    'fist_m16int': (318, 542),
    'fistp_m16int': (390, 542),

    'fadd_m64real': (0, 607),
    'fmul_m64real': (35, 607),
    'fcom_m64real': (70, 607),
    'fcomp_m64real': (102, 607),
    'fsub_m64real': (134, 607),
    'fsubr_m64real': (169, 607),
    'fdiv_m64real': (204, 607),
    'fdivr_m64real': (239, 607),
    'fld_m80real': (274, 607),
    'fld_m64real': (345, 607),
    'fst_m64real': (407, 607),
    'fstp_m80real': (428, 607),
    'fstp_m64real': (458, 607),
    'frstor': (479, 607),
    'fnsave': (550, 607),
    'fnstsw_m16': (593, 607),

    'fiadd_m32int': (0, 396),
    'fimul_m32int': (31, 396),
    'ficom_m32int': (62, 396),
    'ficomp_m32int': (90, 396),
    'fisub_m32int': (118, 396),
    'fisubr_m32int': (149, 396),
    'fidiv_m32int': (180, 396),
    'fidivr_m32int': (211, 396),
    'fild_m32int': (242, 396),
    'fist_m32int': (300, 396),
    'extend_integer': (0, 198),
    'extend_double': (70, 198),
    'pack_signed_integer': (0, 111),
    'pack_unsigned_integer': (5, 111),

    'pack_single': (0, 326),
    'pack_double': (127, 326),
    'fadd_m32real': (0, 462),
    'fmul_m32real': (31, 462),
    'fcom_m32real': (62, 462),
    'fcomp_m32real': (90, 462),
    'fsub_m32real': (118, 462),
    'fsubr_m32real': (149, 462),
    'fdiv_m32real': (180, 462),
    'fdivr_m32real': (211, 462),
    'fld_m32real': (242, 462),
    'fst_m32real': (300, 462),
    'fstp_m32real': (317, 462),
    'fldenv': (334, 462),
    'fldcw': (364, 462),
    'fnstenv': (428, 462),
    'fnstcw': (448, 462),

    'round_single_significand': (0, 298),
    'round_double_significand': (60, 298),
    'update_flags_and_pop': (110, 298),
    'update_condition_flags': (192, 298),
    'signal_x87_exception': (220, 298),

    'address_eax': (0, 255),
    'address_ecx': (6, 255),
    'address_edx': (12, 255),
    'address_ebx': (18, 255),
    'address_esp': (24, 255),
    'address_absolute': (32, 255),
    'address_esi': (38, 255),
    'address_edi': (44, 255),
    'address_eax_disp8': (50, 255),
    'address_ecx_disp8': (58, 255),
    'address_edx_disp8': (66, 255),
    'address_ebx_disp8': (74, 255),
    'address_esp_disp8': (82, 255),
    'address_ebp_disp8': (92, 255),
    'address_esi_disp8': (102, 255),
    'address_edi_disp8': (110, 255),
    'address_eax_disp32': (118, 255),
    'address_ecx_disp32': (127, 255),
    'address_edx_disp32': (136, 255),
    'address_ebx_disp32': (145, 255),
    'address_esp_disp32': (154, 255),
    'address_ebp_disp32': (165, 255),
    'address_esi_disp32': (176, 255),
    'address_edi_disp32': (185, 255),
    'address_sib': (194, 255),
    'skip_memory_operation': (250, 255),


    'extender_exception_entry': (0, 148),
    'extender_entry_alignment': (33, 148),
    'alternate_exception_entry': (36, 148),
    'alternate_entry_alignment': (110, 148),
    'emulator_exception_entry': (112, 148),
    'emulator_entry_alignment': (147, 148),

    'install_dpmi_emulator': (0, 291),
    'remove_dpmi_emulator': (202, 291),

    'runtime_init': (0, 603),
    'install_fpu_handler': (48, 603),
    'build_interrupt_gate': (251, 603),
    'install_extender_vector': (280, 603),
    'enable_extender_emulation': (357, 603),
    'runtime_fini': (389, 603),
    'restore_extender_vector': (511, 603),
    'restore_extender_emulation': (570, 603),

    'stack_helper_separator': (9, 82),
    'step_up_80_fragment_length': (233, 361),
    'step_down_80_fragment_length': (238, 361),
    'step_up_40_fragment_length': (243, 361),
    'step_down_40_fragment_length': (248, 361),
    'save_stack_selector': (10, 82),
    'check_stack': (18, 82),
    'check_stack_space': (37, 82),
    'report_stack_overflow': (67, 82),

    'dos_exec': (397, 603),







    'initialize_arguments': (1, 423),



    'far_memmove': (92, 399),
    'access_': (190, 399),

    'toupper_padding': (14, 676),
    'fill_byte_pattern': (18, 676),
    'fill_alignment': (67, 676),
    'fill_dword_pattern': (73, 676),

    'write_': (0, 766),





    'read_': (0, 275),

    'sopen_': (0, 619),

    '__MemAllocator': (0, 435),
    '__MemFree': (168, 435),


    'malloc_': (0, 287),

    'timer_irq': (0, 673),
    'install_timer_vector': (184, 673),
    'restore_timer_vector': (459, 673),
    'chain_original_timer': (583, 673),


    'fread_': (0, 780),

    'strcpy_': (17, 233),
                'slopevlin_': (80, 341), 'sethlinesizes_': (0, 732), 'hlineasm4_': (352, 732), 'mhline_': (0, 305), 'mhlineskipmodify_': (80, 305),
                'thline_': (0, 290), 'thlineskipmodify_': (80, 290)}

# The renderers pack their NASM sections in part order.
for _parts in (DRAWMASKWALL_PARTS, DRAWSPRITE_PARTS, MASKWALLSCAN_PARTS, WALLSCAN_PARTS, DRAWALLS_PARTS, GETZRANGE_PARTS, CLIPMOVE_PARTS, GETCLIPLINES_PARTS, NEARTAG_PARTS, HITSCAN_PARTS, ROTATED_SPRITE_PARTS, DRAWMAPVIEW_PARTS, CLIPPOLY_PARTS, FILLPOLYGON_PARTS, DRAW_2D_MAP_PARTS, DRAWROOMS_PARTS, SCANSECTOR_PARTS, GROUSCAN_PARTS, MAP_OVERLAY_PARTS, INVENTORY_PANEL_PARTS, SAVE_PREVIEW_PARTS, PATH_TARGET_PARTS, PATH_MOVEMENT_PARTS, INITIALIZE_VESA_GROUP_PARTS):
    _group_size = sum(size for _, _, size in _parts)
    _group_offset = 0
    for _name, _, _size in _parts:
        GROUP_SLICES[_name] = (_group_offset, _group_size)
        _group_offset += _size

DATA_POINTER_SITES = {


    'menu_entries_asm_38c21': (),
    'draw_menu_entries_asm_38c30': (),
    'draw_menu_entries_asm_38c34': (),
    'draw_menu_entries_asm_38c7c': (),
    'menu_entries_asm_38c99': (4,),
    'draw_menu_entries_asm_38cb3': (),
    'draw_menu_entries_asm_38cc3': (53,),
    'draw_menu_entries_asm_38d0c': (),
    'draw_menu_entries_asm_38d15': (),
    'draw_menu_entries_asm_38d34': (),
    'draw_menu_entries_asm_38d58': (),
    'draw_menu_entries_asm_38d5e': (),
    'menu_entries_asm_38de6': (),
    'menu_entries_asm_38e11': (3,),
    'draw_menu_entries_asm_38e2a': (),
    'draw_menu_entries_asm_38e31': (16,),
    'draw_menu_entries_asm_38e4c': (),
    'draw_menu_entries_asm_38e58': (),
    'draw_menu_entries_asm_38e62': (),
    'draw_menu_entries_asm_38e65': (),
    'draw_menu_entries_asm_38e72': (12,),
    'draw_menu_entries_asm_38e85': (),
    'draw_menu_entries_asm_38e8f': (),
    'draw_menu_entries_asm_38e97': (),
    'draw_menu_entries_asm_38e9a': (),
    'draw_menu_entries_asm_38ea7': (),
    'menu_entries_asm_38ed0': (),
    'draw_menu_entries_asm_38fa4': (),
    'draw_menu_entries_asm_390a8': (),

    'initialize_video_mode_': (8, 28, 33, 38, 78, 99, 122, 137, 143, 156, 162, 183, 188, 210, 217, 223, 253, 265, 273, 283, 288,
     295, 306, 311, 323, 349, 355, 362, 367, 374, 400, 406, 413, 419, 435, 440, 447, 472, 483, 533,
     551, 556, 563, 589, 595, 636, 654, 659, 664, 677, 683, 694, 712, 718, 727, 732, 739, 749, 764,
     771, 782, 792, 798, 823, 828, 839, 847, 852, 857, 864, 870,),
    'nextpage_': (10, 23, 76, 85, 94, 99, 110, 122, 131, 137, 182, 203, 224, 233, 253, 260, 267, 274, 283, 292, 300,
     306, 314, 321, 328, 334, 352, 363, 380, 400, 408, 428, 434, 444, 457, 467, 526, 553, 653, 750,
     849, 934, 950, 975, 991, 1002, 1011, 1017, 1036, 1042, 1047, 1053, 1060, 1066, 1078, 1083,
     1109, 1125, 1134, 1140, 1165, 1174, 1199, 1208, 1222, 1243, 1260, 1280, 1287, 1294, 1301,
     1310, 1319, 1327, 1333, 1341, 1348, 1355, 1361, 1379, 1391, 1397, 1415, 1434, 1448, 1462,
     1477, 1524, 1562, 1569, 1579, 1588, 1595, 1601, 1608, 1613, 1629, 1637, 1643,),
    **{name: tuple(site + 0x55227 - address for site in DRAW_2D_MAP_POINTERS
                   if address <= site + 0x55227 < address + size)
       for name, address, size in DRAW_2D_MAP_PARTS},
    **{name: tuple(site + 0x573ac - address for site in ROTATED_SPRITE_POINTERS
                      if address <= site + 0x573ac < address + size)
       for name, address, size in ROTATED_SPRITE_PARTS},
    'allocate_video_dos_memory_tail': (27, 61,),
    'map_video_memory': (53, 194, 245, 254, 299, 380,),
    'initialize_vesa_mode_prefix': tuple(INITIALIZE_VESA_PREFIX_POINTERS),
    'initialize_vesa_mode_middle': tuple(INITIALIZE_VESA_MIDDLE_POINTERS),
    'initialize_vesa_mode_suffix': tuple(INITIALIZE_VESA_SUFFIX_POINTERS),
    'initialize_ipx': (61, 70, 84, 90, 99, 108, 117, 126, 138, 150, 164, 172, 178, 193, 201, 207, 215, 221, 226,
     245, 261, 289, 321, 327, 337, 342, 349, 357, 362, 404, 414, 422, 432, 441, 450, 460, 481, 487, 507, 528,
     536, 555, 574, 590, 596, 601, 611, 617, 627, 635, 641, 650, 655, 666, 672, 682, 692, 700, 709, 719, 725,
     730, 741, 747, 752, 763, 769, 777, 787, 795, 804, 814, 820, 825, 835, 841, 851, 859, 865, 874, 879, 890,
     899, 911),
    'main_menu_resume_jump': (),
    **{name: tuple(site-address for site in SAVE_PREVIEW_POINTERS if address <= site < address+size)
       for name,address,size in SAVE_PREVIEW_PARTS},
    'menu_entries_entry': (),
    'menu_entries_asm_38bdb': (),
    'menu_entries_asm_38c40': (),
    'menu_entries_asm_38c47': (),
    'menu_entries_asm_38c4f': (),
    'menu_entries_asm_38c60': (),
    'menu_entries_asm_38c92': (),
    'menu_entries_asm_38d95': (),
    'menu_entries_asm_38dd7': (),
    'menu_entries_asm_38df9': (),
    'menu_entries_asm_38eb5': (),
    'menu_entries_asm_38ee0': (),
    'menu_entries_asm_38ef8': (3,),
    'menu_entries_asm_38f3f': (),
    'menu_entries_asm_38f48': (),
    'menu_entries_asm_3900c': (),
    'menu_entries_asm_39020': (),
    'menu_entries_asm_39026': (),
    'menu_entries_asm_3902c': (1,),
    'menu_entries_asm_39033': (1,),
    'load_video_settings': (18, 44, 83, 95, 125, 143, 148, 153, 158, 163, 168, 174,),
    **{name: tuple(site + 0x3279b - address for site in MAP_OVERLAY_DATA_SITES
                   if address <= site + 0x3279b < address + size)
       for name, address, size in MAP_OVERLAY_PARTS},
    'keyboard_interrupt': (24, 29, 40, 51, 56, 69, 82, 102, 113, 119, 130, 144, 150, 157, 164, 170, 184, 192,
     199, 205, 211, 218, 228, 235, 243, 250, 257, 265, 272, 278, 284, 291, 303, 308, 317, 324,),
    'render_gameplay_frame': (53, 70, 77, 83, 98, 105, 114, 120, 139, 146, 155, 161, 180, 193, 200, 206, 221,
     228, 237, 243, 262, 272, 289, 302, 321, 331, 351, 366, 380, 396, 406, 414, 428, 436, 443, 454, 483, 494,
     516, 523, 600, 606, 612, 620, 626, 634, 640, 650, 658, 666, 672, 694, 709, 718, 728, 738, 746, 768, 780,
     802, 810, 818, 831, 846, 864, 869, 875, 881, 897, 994, 1007, 1038, 1052, 1316, 1361, 1368, 1376, 1383,
     1391, 1398, 1410, 1417, 1440, 1463, 1473, 1488, 1494, 1503, 1513, 1541, 1563, 1607, 1637, 1647, 1656, 1664,
     1675, 1683, 1696, 1709, 1725, 1742, 1758, 1791, 1797, 1823, 1830, 1846, 1902, 1916, 1922, 1929, 1936, 1946,
     1991, 1999, 2007, 2020, 2029, 2041, 2058, 2072, 2104, 2111, 2120, 2127, 2133, 2141, 2150, 2156, 2176, 2208,
     2221, 2229, 2234, 2257, 2268, 2275, 2282, 2289, 2301, 2333, 2339, 2351, 2356, 2361, 2372, 2379, 2385, 2396,
     2406, 2414, 2421, 2436, 2448, 2458, 2466, 2475, 2492, 2499, 2511, 2517, 2528, 2534, 2540, 2555, 2580, 2598,
     2607, 2613, 2620, 2627, 2669, 2674, 2690, 2698, 2703, 2726, 2737, 2745, 2788, 2799, 2827, 2883, 2922, 2932,
     2950, 2964, 2974, 2982, 3025, 3048, 3061, 3067, 3077, 3084, 3099, 3106, 3124, 3131, 3154, 3172, 3177, 3192,
     3197, 3208, 3241, 3261, 3279, 3299, 3316, 3322, 3340, 3351, 3357),
    'update_player_motion': (24, 38, 59, 80, 88, 94, 106, 117, 129, 135, 143, 155, 162, 169, 181, 188, 203, 254,
     270, 290, 297, 313, 327, 352, 375, 389, 403, 421, 449, 462, 468, 487, 513, 523, 535, 544, 556, 563, 570,
     605, 616, 633, 648, 658, 676, 689, 694, 699, 717, 722, 727, 734, 740, 745, 751, 757, 769, 778, 796, 853,
     864, 878, 885, 895, 907, 943, 953, 960, 978, 990, 1010, 1020, 1027, 1042, 1048, 1061, 1066, 1093, 1106,
     1131, 1148, 1160, 1167, 1183, 1200, 1214, 1236, 1244, 1259, 1285, 1295, 1318, 1334, 1346, 1363, 1376, 1396,
     1401, 1411, 1437, 1449, 1463, 1469, 1485, 1518, 1526, 1539, 1545, 1582, 1597, 1613, 1639, 1650, 1684, 1699,
     1715, 1727, 1733, 1741, 1751, 1774, 1782, 1788, 1799, 1813, 1827, 1833, 1843, 1859, 1865, 1881, 1887, 1896,
     1909, 1916, 1925, 1932, 1938, 1947, 1957, 1977, 1982, 2002, 2011, 2018, 2039, 2045, 2054, 2069, 2077, 2085,
     2094, 2109, 2119, 2125, 2136, 2150, 2167, 2175, 2186, 2216, 2236, 2261, 2283, 2304, 2310, 2316, 2323, 2341,
     2351, 2358, 2364, 2378, 2390, 2402, 2414, 2441, 2460, 2466, 2480, 2490, 2516, 2546, 2560, 2574, 2584, 2614,
     2624, 2636, 2647, 2659, 2672, 2704, 2712, 2722, 2727, 2734, 2739, 2746, 2754, 2761, 2773, 2785, 2800, 2810,
     2823, 2830, 2840, 2856, 2871, 2883, 2910, 2927, 2934, 2945, 2952, 2961, 2976, 2988, 3015, 3032, 3039, 3050,
     3057, 3069, 3079, 3092, 3102, 3124, 3129, 3139, 3165, 3195, 3216, 3239, 3259, 3279, 3295, 3319, 3329, 3348,
     3358, 3367, 3379, 3385, 3394, 3400, 3406, 3457, 3469, 3491, 3512, 3527, 3537, 3556, 3575, 3585, 3620, 3637,
     3643, 3649, 3656, 3665, 3675, 3716, 3728, 3734, 3748, 3759, 3766, 3779, 3789, 3798, 3808, 3821, 3831, 3840,
     3849, 3859, 3876, 3885, 3891, 3902, 3909, 3922, 3932, 3941, 3950, 3960, 3977, 3986, 3992, 4002, 4013, 4029,
     4037, 4049, 4068, 4074, 4085, 4116, 4127, 4135, 4146, 4162),
    'update_board_environment': (11, 28, 45, 57, 72, 91, 98, 112, 129, 141, 148, 157, 179, 186, 206, 213, 231,
     263, 272, 325, 332, 340, 348, 381, 398, 412, 430, 445, 457, 464, 473, 485, 496, 503, 509, 516, 522, 529,
     536, 549, 556, 562, 569, 582, 611, 633, 641, 663, 685, 702, 716, 724, 736, 743, 759, 769, 776, 786, 793,
     806, 822, 838, 846, 853, 874, 896, 904, 929, 935, 942, 955, 975, 981, 988, 1001, 1021, 1027, 1034, 1047,
     1067, 1073, 1080, 1093, 1121, 1129, 1135, 1141, 1189, 1204, 1212, 1224, 1236, 1258, 1268, 1276, 1283, 1290,
     1303, 1310, 1317, 1324, 1337, 1349, 1359, 1366, 1379, 1404, 1429, 1443, 1468, 1475, 1485, 1492, 1504, 1539,
     1544, 1558, 1568, 1575, 1589, 1631, 1639, 1651, 1666, 1673, 1679, 1685, 1706, 1719, 1739, 1746, 1795, 1827,
     1844, 1851, 1906, 1915, 1928, 1935, 1945, 1972, 1980, 1992, 2002, 2009, 2015, 2021, 2051, 2058, 2065, 2075,
     2103, 2117, 2126, 2140, 2177, 2202, 2239, 2247, 2259, 2267, 2299, 2322, 2337, 2345, 2357, 2382, 2400, 2424,
     2431, 2438, 2445, 2482, 2508, 2534, 2556, 2564, 2597, 2603, 2611, 2617, 2625, 2631, 2639, 2645, 2653, 2659,
     2697, 2719, 2727, 2756, 2762, 2771, 2793, 2805, 2811, 2821, 2827, 2847, 2861, 2881, 2891, 2916, 2934, 2941,
     2958, 2964, 2976, 2982, 2990, 2996, 3004, 3010, 3018, 3024, 3030, 3044, 3050, 3056, 3063, 3075, 3085, 3092,
     3105, 3133, 3139, 3150, 3162, 3172, 3178, 3251, 3269, 3278, 3300, 3309, 3324, 3367, 3400, 3415, 3434, 3443,
     3458, 3464, 3474, 3481, 3496, 3502, 3512, 3519, 3525, 3543, 3549, 3557),

    'encounter_spawn_prefix': (106, 76, 58, 47, 19, 3, 143, 273, 260, 244, 231, 221, 213, 199, 175, 417, 575, 555, 529, 523, 515, 508, 487),
    'write_text_window': (49, 55, 61, 68, 91, 119, 156, 166, 178, 193, 200, 233, 245, 255, 266,
                          273, 282, 291, 297, 303, 310, 333, 341, 349, 375, 382, 397),
    'scroll_text_window': (14, 28, 35, 54, 64, 72, 98, 111, 125, 146, 155, 163, 173, 190, 196,
                           204, 213, 223, 230, 242, 249, 262, 275, 291, 304),
    'move_graphics_rows': (63, 103, 131, 184, 191, 204, 245, 251, 260),
    'move_text_rows_prefix': (21, 29, 36, 43, 50, 56, 62, 76, 91, 131),
    'move_text_rows_suffix': (),
    'draw_text_character': (15, 25, 33, 40, 47, 54, 60, 66, 83, 94, 112, 140, 147, 166,
                            191, 253, 263, 324, 336, 344, 395, 451, 512, 526, 536),
    'update_mouse_held_sprite': (12, 25, 38, 58, 79, 86, 97, 104, 111, 118, 125, 137, 145,
                                 154, 161, 182, 202, 217, 228, 244, 275, 284, 290, 296, 302, 307,
                                 313, 324, 335, 343, 350, 369, 376, 393, 407, 435, 442, 461, 474,
                                 512, 528, 534, 562, 572, 591, 599, 605, 656, 666, 672, 678, 684,
                                 696, 705, 711, 717, 743, 757, 763, 780, 789, 795, 811, 819, 825,
                                 832, 841, 847, 853, 869, 881, 893, 900, 907, 919, 926, 933, 945,
                                 959, 968, 982, 992, 1004, 1011, 1031, 1040, 1050, 1060, 1070, 1079, 1091,
                                 1103, 1110, 1124, 1131, 1139, 1145),
    **{name: tuple(site + 0x11628 - address for site in INVENTORY_PANEL_POINTERS
                   if address <= site + 0x11628 < address + size)
       for name, address, size in INVENTORY_PANEL_PARTS},
    'update_actor_profile_one_mode_one': (385, 497, 814, 820, 843, 849, 856, 867, 885, 891, 910, 916,
        923, 931, 960, 1139, 1330, 1341, 1359, 1437, 1448, 1758, 1776, 1784, 2137, 2219, 2336),
    'update_actor_profile_two_mode_three': (15, 27, 53, 59, 67, 73, 80, 86, 103, 118, 125, 132,
                                         140, 146, 152, 158, 175, 185, 194, 204, 219, 230, 239, 276,
                                         303, 315, 325, 331, 343, 350, 357, 363, 376, 382, 394, 407,
                                         424, 430, 441, 451, 466, 472, 479, 486, 494, 500, 506, 512,
                                         523, 531, 537, 542, 558, 629, 636, 652, 727, 733, 772, 778,
                                         814, 820, 856, 862, 912, 919, 925, 932, 943, 949, 959, 965,
                                         972, 994, 1000, 1021, 1027, 1053, 1060, 1076, 1147, 1153, 1181, 1187,
                                         1215, 1221, 1249, 1255, 1299, 1326, 1332, 1353, 1359, 1385, 1396, 1409,
                                         1480, 1486, 1514, 1520, 1548, 1554, 1582, 1588, 1632, 1638),
    'update_actor_profile_two_mode_four': (19, 27, 51, 59, 67, 73, 80, 86, 103, 109, 116, 129,
                                         137, 143, 149, 155, 176, 186, 195, 205, 220, 231, 240, 277,
                                         299, 319, 339, 345, 351, 356, 362, 368, 382, 394, 400, 412,
                                         425, 448, 454, 466, 473, 480, 493, 501, 507, 513, 519, 532,
                                         537, 545, 552, 566, 633, 644, 657, 730, 736, 770, 776, 810,
                                         816, 850, 856, 906, 912, 919, 925, 934, 941, 947, 955, 962,
                                         982, 988, 1009, 1015, 1041, 1052, 1065, 1134, 1140, 1168, 1174, 1202,
                                         1208, 1236, 1242, 1286, 1292, 1318, 1324, 1345, 1351, 1377, 1384, 1400,
                                         1469, 1475, 1503, 1509, 1537, 1543, 1571, 1577, 1621, 1627),
    'update_actor_profile_two_mode_five': (19, 27, 55, 61, 79, 86, 93, 99, 107, 113, 119, 125,
                                         146, 156, 165, 175, 190, 201, 210, 247, 269, 289, 309, 315,
                                         321, 326, 332, 338, 352, 364, 370, 382, 395, 418, 424, 436,
                                         443, 450, 463, 471, 477, 483, 489, 502, 507, 515, 522, 536,
                                         607, 618, 631, 704, 710, 744, 750, 784, 790, 824, 830, 874,
                                         881, 901, 907, 928, 934, 960, 971, 984, 1053, 1059, 1087, 1093,
                                         1121, 1127, 1155, 1161, 1205, 1215, 1240, 1246, 1267, 1273, 1303, 1309,
                                         1324, 1393, 1399, 1427, 1433, 1461, 1467, 1495, 1501, 1554, 1560),
    'update_actor_profile_one_mode_five': (19, 27, 55, 61, 79, 86, 93, 99, 107, 113, 119, 125,
                                         146, 156, 165, 175, 190, 201, 210, 247, 269, 289, 309, 315,
                                         321, 326, 332, 338, 352, 364, 370, 382, 395, 418, 424, 436,
                                         443, 450, 463, 471, 477, 483, 489, 502, 507, 515, 522, 536,
                                         607, 618, 631, 704, 710, 744, 750, 784, 790, 824, 830, 874,
                                         881, 901, 907, 928, 934, 960, 971, 984, 1053, 1059, 1087, 1093,
                                         1121, 1127, 1155, 1161, 1205, 1215, 1240, 1246, 1267, 1273, 1303, 1309,
                                         1324, 1393, 1399, 1427, 1433, 1461, 1467, 1495, 1501, 1554, 1560),
    'update_actor_profile_one_mode_four': (19, 27, 51, 59, 67, 73, 80, 86, 103, 109, 116, 129,
                                         137, 143, 149, 155, 176, 186, 195, 205, 220, 231, 240, 277,
                                         299, 319, 339, 345, 351, 356, 362, 368, 382, 394, 400, 412,
                                         425, 448, 454, 466, 473, 480, 493, 501, 507, 513, 519, 532,
                                         537, 545, 552, 566, 633, 644, 657, 730, 736, 770, 776, 810,
                                         816, 850, 856, 906, 912, 919, 925, 934, 941, 947, 955, 962,
                                         982, 988, 1009, 1015, 1041, 1052, 1065, 1134, 1140, 1168, 1174, 1202,
                                         1208, 1236, 1242, 1286, 1292, 1318, 1324, 1345, 1351, 1377, 1384, 1400,
                                         1469, 1475, 1503, 1509, 1537, 1543, 1571, 1577, 1621, 1627),
    'update_actor_profile_one_mode_three': (15, 27, 53, 59, 67, 73, 80, 86, 103, 118, 125, 132,
                                         140, 146, 152, 158, 175, 185, 194, 204, 219, 230, 239, 276,
                                         303, 315, 325, 331, 343, 350, 357, 363, 376, 382, 394, 407,
                                         424, 430, 441, 451, 466, 472, 479, 486, 494, 500, 506, 512,
                                         523, 531, 537, 542, 558, 629, 636, 652, 727, 733, 772, 778,
                                         814, 820, 856, 862, 912, 919, 925, 932, 943, 949, 959, 965,
                                         972, 994, 1000, 1021, 1027, 1053, 1060, 1076, 1147, 1153, 1181, 1187,
                                         1215, 1221, 1249, 1255, 1299, 1326, 1332, 1353, 1359, 1385, 1396, 1409,
                                         1480, 1486, 1514, 1520, 1548, 1554, 1582, 1588, 1632, 1638),
    'update_actor_profile_one_mode_six': (15, 27, 51, 59, 73, 88, 95, 102, 110, 116, 122, 128,
                                         145, 155, 164, 174, 189, 200, 209, 246, 273, 285, 295, 301,
                                         313, 320, 327, 333, 346, 352, 364, 377, 394, 400, 411, 421,
                                         436, 442, 449, 456, 464, 470, 476, 482, 493, 501, 507, 512,
                                         528, 599, 606, 622, 697, 703, 742, 748, 784, 790, 826, 832,
                                         871, 893, 899, 920, 926, 956, 962, 977, 1048, 1054, 1082, 1088,
                                         1116, 1122, 1150, 1156, 1200, 1227, 1233, 1254, 1260, 1286, 1293, 1309,
                                         1380, 1386, 1414, 1420, 1448, 1454, 1482, 1488, 1532),
    **{name: tuple(site-address for site in PATH_MOVEMENT_POINTERS if address <= site < address+size)
       for name,address,size in PATH_MOVEMENT_PARTS},
    **{name: tuple(site-address for site in PATH_TARGET_POINTERS if address <= site < address+size)
       for name,address,size in PATH_TARGET_PARTS},
    'configure_text_rows_in_text_mode': (12, 53, 89, 203, 215, 315),
    'configure_text_rows_in_graphics_mode': (10, 87, 147, 191, 226),
    'configure_other_text_font_prefix': (),
    'configure_other_text_font_suffix': (98, 104, 136),
    'set_banked_graphics_mode': (47, 85, 90, 104, 136, 143, 178, 187, 204, 211, 246, 255, 272, 279, 314, 323, 340, 347, 377, 384, 414, 421, 456, 465, 474, 488),
    'set_extended_graphics_mode': (210, 229, 329, 341, 817, 826),
    'address_cga_two_bit_pixel': (44, 56, 63, 69, 75, 82),
    'probe_video_adapter': (13, 22, 57, 68, 75, 119, 130, 137, 189, 195, 247, 328, 335, 385, 459, 465, 479),
    'draw_banked_span': (31, 39),
    'draw_patterned_banked_span': (36, 44),
    'blit_banked_pixels': (36, 44),
    'capture_banked_pixels': (34, 42),
    'scan_banked_pixels_left': (30, 38),
    'scan_banked_pixels_right': (38, 46),
    'select_indexed_b2_bank': (3, 11),
    'select_segment_bank_3cd_shift3': (3, 11),
    'select_segment_bank_3cd': (3, 11),
    'select_segment_bank_3df': (3, 11),
    'select_sequencer_0e_bank': (3, 11),
    'select_extended_10_bank': (3, 11, 19),
    'select_sequencer_06_bank': (3, 11),
    'select_crtc_35_bank': (3, 11, 20),
    'step_banked_up_128': (11, 19),
    'step_banked_down_128': (11, 19),
    'step_banked_left': (10, 18),
    'step_banked_right': (10, 18),
    'step_banked_up_640': (11, 19),
    'step_banked_down_640': (11, 19),
    'step_banked_up_800': (11, 19),
    'step_banked_down_800': (11, 19),
    'step_banked_up_1024': (11, 19),
    'step_banked_down_1024': (11, 19),
    'draw_byte_span': (4,),
    'draw_patterned_byte_span': (14, 30),
    'blit_byte_pixels': (9, 25),
    'select_vbe_bank': (3, 11, 21),
    'select_sequencer_bank': (3, 11, 21, 85, 105),
    'select_graphics_controller_bank': (3, 11),
    'draw_planar_span': (68,),
    'draw_patterned_planar_span': (59, 100, 165),
    'write_plane': (33,),
    'draw_patterned_mono_span': (6, 29, 93),
    'draw_patterned_two_bit_span': (47, 76, 143),
    'select_bitmap_action': (4,),
    'draw_clipped_patterned_line': (30, 138),
    'dispatch_device_line_tail': (),
    'dispatch_device_line_tail_after_c_branch': (64,),
    'dispatch_device_line_tail_after_pixel_shift': (3, 13),
    'execute_graphics_line_kernel': (101,),
    'select_bitmap_replace': (3, 14),
    'select_bitmap_and': (3, 14),
    'select_bitmap_or': (3, 14),
    'select_bitmap_xor': (3, 14),
    'blit_bitmap_bits': (68, 89, 111, 140),
    'clip_graphics_line': (92, 120, 138, 166, 215, 245, 264, 294),
    'draw_graphics_span': (20, 27, 46, 56, 80, 100, 142, 149, 163, 169),
    'initialize_environment': (0xa, 0x17),
    'service_audio_driver': tuple(site for site, target in AUDIO_SERVICE_POINTERS.items() if target >= 0x80000),
    'start_real_mode_audio_service': (13, 58, 67),
    'stop_real_mode_audio_service': (13, 58),
    'copy_driver_record': (16, 25, 59),
    'allocate_driver_memory': (25, 125, 143),
    'expand_dgroup': (8, 17, 26, 48, 64, 88, 104, 120, 129, 181),
    'resize_data_segment': (10, 18, 144, 155, 174, 180),
    'sbrk_prefix': (9, 18, 27, 51),
    'sbrk_suffix': (71, 76),
    'signal_x87_exception': (0x29,),
    'emulate_x87_instruction': (0x68, 0xf3),
    'install_dpmi_emulator': (0x44, 0x51, 0x73, 0xba),
    'remove_dpmi_emulator': (7, 0x31),
    'probe_fpu': (3, 0xd, 0x2b, 0x34, 0x3a),
    'runtime_init': (0x1f,),
    'install_fpu_handler': (2, 9, 0x12, 0x19, 0x31, 0x40, 0x54, 0x78, 0x95, 0xa0, 0xaa),
    'install_extender_vector': (0xa, 0x11, 0x17),
    'enable_extender_emulation': (4, 0x10, 0x17),
    'runtime_fini': (2, 0xe, 0x14, 0x32, 0x41, 0x52, 0x71),
    'restore_extender_vector': (8, 0x10, 0x19, 0x30),
    'restore_extender_emulation': (4, 0x13, 0x19),
    'save_stack_selector': (3,),
    'check_stack_space': (0xa, 0x17),
    'report_stack_overflow': (1,),
    'dos_exec': (0x13, 0x1a, 0x21, 0x26, 0x2c, 0x32, 0x37, 0x3c, 0x44, 0x4b,
                 0x57, 0x5d, 0x64, 0x6a, 0x85, 0x97, 0x9d, 0xa4, 0xab),
    'initialize_arguments': (12, 31, 65, 74, 102, 107, 133, 141, 154, 159, 164, 170, 175),






    'set_sample_field_2c': (29,),
    'get_sample_field_2c': (27,),
    'get_sample_field_58': (27,),
    'get_sample_field_30': (27,),
    'set_sample_field_44': (29,),
    'get_sample_field_44': (27,),
    'set_sample_field_34': (29,),
    'get_sample_field_34': (27,),
    'get_sample_field_48': (27,),
    'get_sample_identifier': (27,),
    'find_sample_by_identifier': (27,),
    'read_driver_field_54': (25,),
    'sample_is_inactive': (27,),

    'service_audio_driver_0': (16,),
    'service_audio_driver_1': (16,),
    'service_audio_driver_2': (16,),
    'service_audio_driver_3': (16,),
    'service_audio_driver_4': (16,),
    'queue_audio_sample': (27,),
    'request_sample_stop': (27,),
    'request_all_samples_stop': (25,),
    'read_driver_field_1c': (25,),




    'sopen_': (238, 423),

    'malloc_': (33, 65, 73, 83, 89, 105, 131, 144, 208),

    'timer_irq': (19, 44, 52, 59, 66, 80, 86, 99, 106),
    'install_timer_vector': (17, 24, 31, 37, 58, 79, 86, 119, 126),
    'restore_timer_vector': (14, 35, 55, 61, 80, 86),
    'chain_original_timer': (2, 16, 24, 37, 42, 49, 56, 64, 73, 80),



                      '_cstart_': CSTART_POINTERS.keys() - {0x070, 0x19e, 0x294},
                      **{name: tuple(site + 0x5bfb7 - address for site in FILLPOLYGON_POINTERS
                                      if address <= site + 0x5bfb7 < address + size)
                         for name, address, size in FILLPOLYGON_PARTS},
                      **{name: tuple(site + 0x5b230 - address for site in CLIPPOLY_POINTERS
                                      if address <= site + 0x5b230 < address + size)
                         for name, address, size in CLIPPOLY_PARTS
                         if name not in CLIPPOLY_C_OWNED_PARTS},
                      **{name: tuple(site + 0x59d2c - address for site in DRAWMAPVIEW_POINTERS
                                      if address <= site + 0x59d2c < address + size)
                         for name, address, size in DRAWMAPVIEW_PARTS},
                      'capture_pixels_asm_4c528': tuple(site - 0x1c0 for site in SCREENCAPTURE_POINTERS if 0x1c0 <= site < 0x1e5),
                      'capture_pixels_asm_4c576': tuple(site - 0x20e for site in SCREENCAPTURE_POINTERS if 0x20e <= site < 0x3c2),
                      'capture_pixels_tail': tuple(site - 0x3cc for site in SCREENCAPTURE_POINTERS if 0x3cc <= site < 0x495),
                      'capture_palette_flush': tuple(site - 0x4b6 for site in SCREENCAPTURE_POINTERS if 0x4b6 <= site < 0x4e9),
                      'drawmasks_sort_and_draw': tuple(site - 0x167 for site in DRAWMASKS_POINTERS
                                                       if 0x167 <= site < 0x291),
                      'drawmasks_sort_and_draw_retained_14b': tuple(site - 0x2b2 for site in DRAWMASKS_POINTERS
                                                                    if 0x2b2 <= site < 0x332),
                      'drawmasks_sort_and_draw_retained_332': tuple(site - 0x363 for site in DRAWMASKS_POINTERS
                                                                    if 0x363 <= site < 0x3c0),
                      'drawmasks_sort_and_draw_retained_3d6': tuple(site - 0x3d6 for site in DRAWMASKS_POINTERS
                                                                    if 0x3d6 <= site < 0x494),
                      'drawmasks_sort_and_draw_retained_365': tuple(site - 0x4cc for site in DRAWMASKS_POINTERS
                                                                    if 0x4cc <= site < 0x509),
                      **{name: tuple(site + 0x4d6ca - address for site in DRAWSPRITE_POINTERS
                                     if address <= site + 0x4d6ca < address + size)
                         for name, address, size in DRAWSPRITE_PARTS},
                      **{name: tuple(site + 0x4d193 - address for site in DRAWMASKWALL_POINTERS
                                     if address <= site + 0x4d193 < address + size)
                         for name, address, size in DRAWMASKWALL_PARTS},
                      **{name: tuple(site + 0x44796 - address for site in DRAWROOMS_POINTERS
                                      if address <= site + 0x44796 < address + size)
                         for name, address, size in DRAWROOMS_PARTS},
                      'present_regions_': PRESENT_REGIONS_POINTERS.keys(),
                      **{name: tuple(site + 0x44bd6 - address for site in SCANSECTOR_POINTERS
                                      if address <= site + 0x44bd6 < address + size)
                         for name, address, size in SCANSECTOR_PARTS},
                      'slopevlin_': (2, 8, 22, 34, 40, 48, 54, 82, 87, 113, 123, 129, 134, 142, 154, 163, 232, 250, 256),
                      **{name: tuple(site + 0x5f1f8 - address for site in GROUSCAN_POINTERS
                                      if address <= site + 0x5f1f8 < address + size)
                         for name, address, size in GROUSCAN_PARTS},
                      'transmaskvline2_': TRANSMASKVLINE2_POINTERS.keys(),
                      **{name: tuple(site + 0x48586 - address for site in WALLSCAN_POINTERS
                                     if address <= site + 0x48586 < address + size)
                         for name, address, size in WALLSCAN_PARTS},
                      **{name: tuple(site + 0x45610 - address for site in DRAWALLS_POINTERS
                                      if address <= site + 0x45610 < address + size)
                         for name, address, size in DRAWALLS_PARTS},
                      **{name: tuple(site + 0x50f15 - address for site in HITSCAN_POINTERS
                                      if address <= site + 0x50f15 < address + size)
                         for name, address, size in HITSCAN_PARTS},
                      **{name: tuple(site + 0x51fc1 - address for site in NEARTAG_POINTERS
                                      if address <= site + 0x51fc1 < address + size)
                         for name, address, size in NEARTAG_PARTS},
                      **{name: tuple(site + 0x562f9 - address for site in GETZRANGE_POINTERS
                                      if address <= site + 0x562f9 < address + size)
                         for name, address, size in GETZRANGE_PARTS},
                      **{name: tuple(site + 0x5291f - address for site in CLIPMOVE_POINTERS
                                      if address <= site + 0x5291f < address + size)
                         for name, address, size in CLIPMOVE_PARTS},
                      **{name: tuple(site + 0x52c88 - address for site in GETCLIPLINES_POINTERS
                                      if address <= site + 0x52c88 < address + size)
                         for name, address, size in GETCLIPLINES_PARTS},
                      'slopevlin2_': {16, 22, 51, 63}, 'hlineasm4_': {37, 71, 104, 77, 110, 182, 152, 31}, 'mvlineasm4_': {2, 8, 141, 147, 24, 153, 30, 159, 171, 46, 52, 68, 74, 338, 90, 350, 96, 356, 362, 368, 116, 122}, 'vlineasm4_': {2, 8, 140, 24, 153, 30, 159, 165, 171, 46, 307, 52, 313, 319, 68, 325, 74, 90, 96, 112, 118}, 'tvlineasm2_': {10, 32, 274, 280}, 'mhline_': {16, 46, 61}, 'mhlineskipmodify_': {22, 34},
                      'thline_': {16, 36, 51}, 'thlineskipmodify_': {24, 36}}




_allocvid_name = 'allocate_video_dos_memory_tail'
_allocvid_original = next(row for row in ROUTINES if row[0] == _allocvid_name)
ROUTINES.remove(_allocvid_original)
_, _allocvid_source, _allocvid_file, _allocvid_base, _allocvid_size, _allocvid_fields = _allocvid_original
_allocvid_offset, _allocvid_group = GROUP_SLICES.pop(_allocvid_name, (0, _allocvid_size))
_allocvid_data = DATA_POINTER_SITES.pop(_allocvid_name, tuple(_allocvid_fields))
_allocvid_retained = ((0, 0x16), (0x36, 0x53))
if (_allocvid_base, _allocvid_size, _allocvid_offset, _allocvid_group) != (0x43ad5, 83, 0, 83):
    raise ValueError('Unexpected video DOS allocation assembly extent')
if any(site < boundary < site + 4 for site in _allocvid_fields
       for a, b in _allocvid_retained for boundary in (a, b)):
    raise ValueError('Video DOS assembly slice splits a relocation')
for _a, _b in _allocvid_retained:
    _symbol = _allocvid_name + '_retained_' + format(_a, 'x')
    ROUTINES.append((_symbol, _allocvid_source, _allocvid_file, _allocvid_base + _a,
                     _b - _a, {site - _a: target for site, target in _allocvid_fields.items()
                               if _a <= site < _b}))
    GROUP_SLICES[_symbol] = (_allocvid_offset + _a, _allocvid_group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _allocvid_data if _a <= site < _b)


def verify_pointer_operands(code, expected, data_sites=()):
    """Validate raw fields independently of the loaded-target comparison."""
    if not set(data_sites).issubset(expected):
        raise ValueError('Unbound assembly DATA pointer metadata')
    for offset, target in expected.items():
        base = 0x80000 if offset in data_sites else 0x10000
        if (offset < 0 or offset + 4 > len(code)
                or int.from_bytes(code[offset:offset+4], 'little') + base != target):
            raise ValueError('Assembly pointer operand differs')


def require_disjoint(ranges):
    ordered = sorted(ranges)
    if any(start < 0 or end <= start for start, end in ordered):
        raise ValueError('Invalid code range')
    if any(left[1] > right[0] for left, right in zip(ordered, ordered[1:])):
        raise ValueError('Overlapping source coverage')


def c_coverage_ranges(inventory):
    """Return contiguous C coverage without hiding overlapping placements."""
    ranges = sorted((int(row['raw_offset'], 16), int(row['raw_offset'], 16)+row['bytes'])
                    for row in inventory['spans']+inventory.get('non_routine_code_spans', []))
    require_disjoint(ranges)
    merged = []
    for start, end in ranges:
        if merged and merged[-1][1] == start:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def verify(exe, directory, c_inventory):
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown FATE.EXE')
    if c_inventory['target_sha256'] != TARGET_SHA256:
        raise ValueError('C inventory target differs')
    c_ranges = c_coverage_ranges(c_inventory)
    ranges = list(c_ranges)
    pointers = read_le_fixups(exe)['pointers']
    rows, constants = [], []
    non_routines = {unit[0] for unit in NON_ROUTINE_UNITS}
    for symbol, source, filename, address, size, expected in ROUTINES+NON_ROUTINE_UNITS:
        code = (directory/filename).read_bytes()
        if symbol in GROUP_SLICES:
            start, total = GROUP_SLICES[symbol]
            if len(code) != total:
                raise ValueError('Assembly group size differs: '+filename)
            code = code[start:start+size]
        entry = PUBLIC_ENTRIES.get(symbol, address)
        if not address <= entry < address+size:
            raise ValueError('Public entry outside verified extent: '+symbol)
        raw = address+0x25600
        if any(start <= raw and raw+size <= end for start, end in c_ranges):
            continue
        if len(code) != size or code != exe[raw:raw+size]:
            raise ValueError(code_mismatch(symbol, code, exe[raw:raw+size], address))
        actual = pointer_range(pointers, address, size)
        if actual != expected:
            raise ValueError('Assembly LE pointers differ: '+symbol+'; '
                             + relocation_mismatch(actual, expected))
        verify_pointer_operands(code, expected, DATA_POINTER_SITES.get(symbol, ()))
        ranges.append((raw, raw+size))
        row = dict(symbol=symbol, source='src/'+source, binary=filename,
                         sha256=hashlib.sha256(code).hexdigest(), bytes=size,
                         raw_offset=hex(raw), loaded_address=hex(address),
                         public_entry=hex(entry),
                         binary_offset=GROUP_SLICES.get(symbol, (0,))[0],
                         le_pointers=len(expected))
        if symbol in non_routines:
            row.pop('public_entry')
            row['kind'] = NON_ROUTINE_KINDS.get(symbol, 'declared read-only tables in CODE')
            if symbol == 'interrupt_vector_thunks':
                row['content'] = 'instructions'
            constants.append(row)
        else:
            rows.append(row)
    require_disjoint(ranges)
    return dict(target_sha256=TARGET_SHA256, routines=len(rows),
                unique_code_bytes=sum(row['bytes'] for row in rows+constants),
                le_pointers=sum(row['le_pointers'] for row in rows+constants),
                non_routine_code_spans=constants,
                format='NASM flat binaries', final_linked_placement_verified=False,
                c_inventory_used_only_for_overlap_check=True, spans=rows)


# Retain only uncovered original spawn instructions and the two literal arrays.
GROUP_SLICES['drawmasks_sort_and_draw'] = (0, 930)
GROUP_SLICES['drawmasks_sort_and_draw_retained_12f'] = (0x12f, 930)
GROUP_SLICES['drawmasks_sort_and_draw_retained_14b'] = (0x14b, 930)
GROUP_SLICES['drawmasks_sort_and_draw_retained_332'] = (0x1fc, 930)
GROUP_SLICES['drawmasks_sort_and_draw_retained_3d6'] = (0x26f, 930)
GROUP_SLICES['drawmasks_sort_and_draw_retained_365'] = (0x365, 930)
_spawn_layout = json.loads((Path(__file__).parent/'data/encounter-spawn-layout.json').read_text(encoding='utf-8'))
_old_spawn = {'encounter_spawn_prefix', 'encounter_save_ebp', 'encounter_restore_ebp'}
ROUTINES[:] = [r for r in ROUTINES if r[0] not in _old_spawn]
NON_ROUTINE_UNITS[:] = [r for r in NON_ROUTINE_UNITS if r[0] not in _old_spawn]
for _name in _old_spawn:
    GROUP_SLICES.pop(_name, None)
    DATA_POINTER_SITES.pop(_name, None)
for _name, _offset in [('level_encounter_spawn_positions', 0), ('level_encounter_spawn_counts', 128)]:
    GROUP_SLICES[_name] = (_offset, _spawn_layout['assembly_size'])
for _row in _spawn_layout['retained']:
    _fixups = {int(k): v for k, v in _row['fixups'].items()}
    ROUTINES.append((_row['symbol'], 'fate/level_encounter.asm', 'level_encounter.bin', _row['address'], _row['size'], _fixups))
    GROUP_SLICES[_row['symbol']] = (_row['binary_offset'], _spawn_layout['assembly_size'])
    DATA_POINTER_SITES[_row['symbol']] = tuple(_fixups)

_board_actor_layout = json.loads((Path(__file__).parent/'data/board-actor-layout.json').read_text(encoding='utf-8'))
for _row in _board_actor_layout['retained']:
    _fields = {int(k): v for k,v in _row['fixups'].items()}
    ROUTINES.append((_row['symbol'], 'fate/board_actor_initialization.asm', 'board_actor_initialization.bin', _row['address'], _row['size'], _fields))
    GROUP_SLICES[_row['symbol']] = (_row['binary_offset'], _board_actor_layout['assembly_size'])
    DATA_POINTER_SITES[_row['symbol']] = tuple(_fields)

_input_selection_layout = json.loads((Path(__file__).parent/'data/input-selection-layout.json').read_text(encoding='utf-8'))
for _row in _input_selection_layout['retained']:
    _fields = {int(k):v for k,v in _row['fixups'].items()}
    ROUTINES.append((_row['symbol'],'fate/collect_input.asm','collect_input.bin',_row['address'],_row['size'],_fields))
    GROUP_SLICES[_row['symbol']] = (_row['binary_offset'],_input_selection_layout['assembly_size'])
    DATA_POINTER_SITES[_row['symbol']] = tuple(_fields)

# Keep only the unconverted ranges of the original assembled environment unit.
_board_environment_model=json.loads((Path(__file__).parent/'data/board-environment-context.json').read_text(encoding='utf-8'))
_board_environment_original=next(row for row in ROUTINES if row[0]=='update_board_environment')
ROUTINES.remove(_board_environment_original)
_board_environment_symbol,_source,_filename,_base,_size,_pointers=_board_environment_original
DATA_POINTER_SITES.pop(_board_environment_symbol,None)
_board_pulse_model=json.loads((Path(__file__).parent/'data/board-pulse-context.json').read_text(encoding='utf-8'))
_board_environment_sections=list(_board_environment_model['sections'])
_board_environment_sections += [(name,address-_base,address-_base+end-begin,address)
                                for name,begin,end,address in _board_pulse_model['sections']]
for _model_name in ('planes','primitives'):
    _model=json.loads((Path(__file__).parent/f'data/board-pulse-{_model_name}.json').read_text(encoding='utf-8'))
    _board_environment_sections += [(name,address-_base,address-_base+end-begin,address) for name,begin,end,address in _model['sections']]
_model=json.loads((Path(__file__).parent/'data/board-teleport-context.json').read_text(encoding='utf-8'))
_board_environment_sections += [(name,address-_base,address-_base+end-begin,address) for name,begin,end,address in _model['sections']]
_model=json.loads((Path(__file__).parent/'data/board-panning-context.json').read_text(encoding='utf-8'))
_board_environment_sections += [(name,address-_base,address-_base+end-begin,address) for name,begin,end,address in _model['sections']]
for _name in ('board-moving-context','board-moving-fields','board-hinge-context','board-hinge-fields','board-late-context','board-late-fields'):
    _model=json.loads((Path(__file__).parent/f'data/{_name}.json').read_text(encoding='utf-8'))
    _board_environment_sections += [(name,address-_base,address-_base+end-begin,address) for name,begin,end,address in _model['sections']]
_position=0
for _,_begin,_end,_address in sorted(_board_environment_sections,key=lambda row:row[1])+[(None,_size,_size,_base+_size)]:
    if not 0<=_position<=_begin<=_end<=_size or _address!=_base+_begin:
        raise ValueError('Board environment C/assembly partition differs')
    if _position<_begin:
        _symbol=f'board_environment_retained_{_position:x}'
        _fields={site-_position:target for site,target in _pointers.items() if _position<=site<_begin}
        if any(site<bound<site+4 for site in _pointers for bound in (_position,_begin)):
            raise ValueError('Board environment assembly split crosses a fixup')
        ROUTINES.append((_symbol,_source,_filename,_base+_position,_begin-_position,_fields))
        GROUP_SLICES[_symbol]=(_position,_size)
        DATA_POINTER_SITES[_symbol]=tuple(_fields)
    _position=_end

# Split the remaining player-motion owner around exact C placements.
_player_original=next(row for row in ROUTINES if row[0]=='update_player_motion')
ROUTINES.remove(_player_original)
_player_name,_player_source,_player_file,_player_base,_player_size,_player_fields=_player_original
DATA_POINTER_SITES.pop(_player_name,None)
_player_sections=[]
for _name in ('player-horizontal-context','player-motion-fields','player-geometry-context','player-geometry-fields','player-entry-context','player-strafe-context','player-mouse-context','player-vertical-context','player-z-context','player-pose-context','player-use-context','player-activation-context','player-weapon-context','player-entry-fields','player-entry-input','player-activation-fields','player-activation-tiles','player-vertical-target-fields','player-vertical-input-fields','player-vertical-water-fields','player-pose-fields','player-use-fields','player-prefix-fields','player-horizontal-lane-fields','player-prefix-tail-fields'):
    _model=json.loads((Path(__file__).parent/f'data/{_name}.json').read_text(encoding='utf-8'))
    _player_sections.extend((name,address-_player_base,address-_player_base+b-a,address) for name,a,b,address in _model['sections'])
_position=0
for _,_begin,_end,_address in sorted(_player_sections,key=lambda row:row[1])+[(None,_player_size,_player_size,_player_base+_player_size)]:
    if not 0<=_position<=_begin<=_end<=_player_size or _address!=_player_base+_begin:
        raise ValueError('Player motion C/assembly partition differs')
    if _position<_begin:
        _symbol=f'player_motion_retained_{_position:x}'
        _fields={site-_position:target for site,target in _player_fields.items() if _position<=site<_begin}
        if any(site<bound<site+4 for site in _player_fields for bound in (_position,_begin)):
            raise ValueError('Player motion split crosses a fixup')
        ROUTINES.append((_symbol,_player_source,_player_file,_player_base+_position,_begin-_position,_fields))
        GROUP_SLICES[_symbol]=(_position,_player_size)
        DATA_POINTER_SITES[_symbol]=tuple(_fields)
    _position=_end


# Preserve the dispatch tables and split only the renderer around exact HUD C.
_hud_original=next(row for row in ROUTINES if row[0]=='render_gameplay_frame')
ROUTINES.remove(_hud_original)
_hud_name,_hud_source,_hud_file,_hud_base,_hud_size,_hud_fields=_hud_original
_hud_offset,_hud_group_size=GROUP_SLICES.pop(_hud_name)
_hud_data_sites=DATA_POINTER_SITES.pop(_hud_name,())
_hud_sections=[]
for _model_name in ('render-gameplay-hud','render-gameplay-view','render-gameplay-view-fields','render-gameplay-viewport','viewport-case-values','render-gameplay-close-hit','render-gameplay-finish','render-gameplay-middle','render-gameplay-setup','render-gameplay-coordinates','render-camera-z-fields','render-gameplay-angle','render-camera-angle-sum','render-gameplay-selection','render-gameplay-world','render-gameplay-timed','render-world-z-field','render-player-parameter','render-overlay-clip','render-gameplay-weapon','render-listener-rank','render-sector-visibility','render-listener-finish'):
    _hud_model=json.loads((Path(__file__).parent/f'data/{_model_name}.json').read_text(encoding='utf-8'))
    _hud_sections.extend((at-_hud_base,at-_hud_base+b-a) for _,a,b,at in _hud_model['sections'])
_hud_sections.sort()
_position=0
for _begin,_end in _hud_sections+[(_hud_size,_hud_size)]:
    if not 0<=_position<=_begin<=_end<=_hud_size:
        raise ValueError('Renderer HUD C/assembly partition differs')
    if _position<_begin:
        _symbol=f'gameplay_renderer_retained_{_position:x}'
        _fields={site-_position:target for site,target in _hud_fields.items() if _position<=site<_begin}
        if any(site<bound<site+4 for site in _hud_fields for bound in (_position,_begin)):
            raise ValueError('Renderer HUD split crosses a fixup')
        ROUTINES.append((_symbol,_hud_source,_hud_file,_hud_base+_position,_begin-_position,_fields))
        GROUP_SLICES[_symbol]=(_hud_offset+_position,_hud_group_size)
        DATA_POINTER_SITES[_symbol]=tuple(site-_position for site in _hud_data_sites if _position<=site<_begin)
    _position=_end

# Held-sprite operations keep unmatched predicates, arithmetic and the original RET.
_horiginal=next(row for row in ROUTINES if row[0]=='update_mouse_held_sprite')
ROUTINES.remove(_horiginal)
_hname,_hsource,_hfile,_hbase,_hsize,_hfields=_horiginal
_hoffset,_hgroup=GROUP_SLICES.pop(_hname,(0,_hsize))
_hdata=DATA_POINTER_SITES.pop(_hname,())
_hmodel=json.loads((Path(__file__).parent/'data/mouse-held-sprite.json').read_text(encoding='utf-8'))
_hsections=list(_hmodel['sections'])+json.loads((Path(__file__).parent/'data/held-buttons.json').read_text(encoding='utf-8'))['sections']
# This standalone C object supplies only the exact 30-byte target instruction
# slice; keep the larger held-sprite C context object and its section model intact.
_hsections.append(['held_sprite_retained_297',0,30,0x11438])
_position=0
for _begin,_end in sorted((at-_hbase,at-_hbase+b-a) for _,a,b,at in _hsections)+[(_hsize,_hsize)]:
    if not 0<=_position<=_begin<=_end<=_hsize:raise ValueError('Held-sprite partition overlaps')
    if any(site<bound<site+4 for site in _hfields for bound in (_position,_begin,_end)):
        raise ValueError('Held-sprite split crosses a pointer')
    if _position<_begin:
        _symbol=f'held_sprite_retained_{_position:x}'
        _fields={site-_position:target for site,target in _hfields.items() if _position<=site<_begin}
        ROUTINES.append((_symbol,_hsource,_hfile,_hbase+_position,_begin-_position,_fields))
        GROUP_SLICES[_symbol]=(_hoffset+_position,_hgroup)
        DATA_POINTER_SITES[_symbol]=tuple(site-_position for site in _hdata if _position<=site<_begin)
    _position=_end

# Keep the untouched nextpage entry, red/blue setup gaps, and final epilogue in
# assembly around three exact C instruction slices and the clock/frame tails.
_nporiginal = next(row for row in ROUTINES if row[0] == 'nextpage_')
ROUTINES.remove(_nporiginal)
_npname, _npsource, _npfile, _npbase, _npsize, _npfields = _nporiginal
_npoffset, _npgroup = GROUP_SLICES.pop(_npname, (0, _npsize))
_npdata = DATA_POINTER_SITES.pop(_npname, ())
_npshift, _npshiftend = 0x9f, 0xa2
_npstore, _npstoreend = 0xa5, 0xab
_npadvance, _npadvanceend = 0xab, 0xae
_npclock, _npcut, _npframeend = 0x620, 0x656, 0x66f
_npbounds = (_npshift, _npshiftend, _npstore, _npstoreend,
             _npadvance, _npadvanceend, _npclock, _npcut, _npframeend)
if (_npbase != 0x4b496 or _npsize != 1655
        or not all(0 < bound < _npsize for bound in _npbounds)
        or tuple(sorted(_npbounds)) != _npbounds):
    raise ValueError('Unexpected nextpage source-slice partition')
if any(site < bound < site + 4 for site in _npfields
       for bound in _npbounds):
    raise ValueError('nextpage source-slice split crosses a relocation')
for _a, _b in ((0, _npshift), (_npshiftend, _npstore),
               (_npadvanceend, _npclock), (_npframeend, _npsize)):
    _fields = {site - _a: target for site, target in _npfields.items()
               if _a <= site < _b}
    _symbol = 'nextpage_retained_' + format(_a, 'x')
    ROUTINES.append((_symbol, _npsource, _npfile, _npbase + _a,
                     _b - _a, _fields))
    GROUP_SLICES[_symbol] = (_npoffset + _a, _npgroup)
    DATA_POINTER_SITES[_symbol] = tuple(
        site - _a for site in _npdata if _a <= site < _b)

# Translated newline handling is compiled separately from the text output loop.
_original = next(row for row in ROUTINES if row[0] == 'write_text_window')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name, (0, _size))
_data = DATA_POINTER_SITES.pop(_name, ())
if (_base != 0x6e912 or _size != 412
        or {site for site in _fields if 0x2f <= site < 0x64} != {49, 55, 61, 68, 91}
        or {site for site in _fields if 0x75 <= site < 0x80} != {119}
        or {site for site in _fields if 0x99 <= site < 0xb6} != {156, 166, 178}
        or {site for site in _fields if 0x16f <= site < 0x197} != {375, 382, 397}
        or {site for site in _fields if 0xbe <= site < 0xcf} != {193, 200}
        or {site for site in _fields if 0x108 <= site < 0x161} != {266, 273, 282, 291, 297, 303, 310, 333, 341, 349}
        or any(site < bound < site + 4 for site in _fields for bound in (0x2f, 0x64, 0x75, 0x80, 0x99, 0xb6, 0xbe, 0xcf, 0x108, 0x161, 0x16f, 0x18a))):
    raise ValueError('Unexpected translated newline partition')
for _a, _b in ((0, 0x2f), (0x64, 0x75), (0x80, 0x99), (0xb6, 0xbe), (0xcf, 0x108), (0x161, 0x16f), (0x197, _size)):
    _symbol = 'write_text_retained_' + format(_a, 'x')
    _pointers = {site - _a: target for site, target in _fields.items() if _a <= site < _b}
    ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a, _pointers))
    GROUP_SLICES[_symbol] = (_offset + _a, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)

# The graphics scroll cell dimensions use the same signed divisions in C.
_original = next(row for row in ROUTINES if row[0] == 'scroll_text_window')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name, (0, _size))
_data = DATA_POINTER_SITES.pop(_name, ())
if (_base != 0x6f5cf or _size != 455
        or {site for site in _fields if 0x90 <= site < 0xb6} != {146, 155, 163, 173}
        or {site for site in _fields if 0xbb <= site < 0xda} != {190, 196, 204, 213}
        or {site for site in _fields if 0x2d <= site < 0x8a} != {54, 64, 72, 98, 111, 125}
        or {site for site in _fields if 0xdc <= site < 0x143} != {223, 230, 242, 249, 262, 275, 291, 304}
        or any(0x149 <= site < 0x1c1 for site in _fields)
        or any(site < bound < site + 4 for site in _fields for bound in (0x2d, 0x8a, 0x90, 0xb6, 0xbb, 0xda, 0xdc, 0x143, 0x149, 0x1c1))):
    raise ValueError('Unexpected graphics scroll scaling partition')
for _a, _b in ((0, 0x2d), (0x8a, 0x90), (0xb6, 0xbb), (0xda, 0xdc), (0x143, 0x149), (0x1c1, _size)):
    _symbol = 'scroll_text_retained_' + format(_a, 'x')
    _pointers = {site - _a: target for site, target in _fields.items() if _a <= site < _b}
    ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a, _pointers))
    GROUP_SLICES[_symbol] = (_offset + _a, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)

# The scanline loop is compiled from C; retain the surrounding BIOS setup.
_voriginal = next(row for row in ROUTINES if row[0] == 'initialize_video_mode_')
ROUTINES.remove(_voriginal)
_vname, _vsource, _vfile, _vbase, _vsize, _vfields = _voriginal
_voffset, _vgroup = GROUP_SLICES.pop(_vname, (0, _vsize))
_vdata = DATA_POINTER_SITES.pop(_vname, ())
_vbegin, _vend = 0x2a1, 0x36e
if (_vbase != 0x4a480 or _vsize != 883
        or {site for site in _vfields if _vbegin <= site < _vend} != {
            0x2a5, 0x2ab, 0x2b6, 0x2c8, 0x2ce, 0x2d7, 0x2dc,
            0x2e3, 0x2ed, 0x2fc, 0x303, 0x30e, 0x318, 0x31e, 0x337, 0x33c,
            0x347, 0x34f, 0x354, 0x359, 0x360, 0x366}
        or any(site < bound < site + 4 for site in _vfields for bound in (_vbegin, _vend))):
    raise ValueError('Unexpected video setup partition')
for _a, _b in ((0, _vbegin), (_vend, _vsize)):
    _symbol = 'initialize_video_retained_' + format(_a, 'x')
    _fields = {site - _a: target for site, target in _vfields.items()
               if _a <= site < _b}
    ROUTINES.append((_symbol, _vsource, _vfile, _vbase + _a, _b - _a, _fields))
    GROUP_SLICES[_symbol] = (_voffset + _a, _vgroup)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _vdata if _a <= site < _b)

# Keep each original caller frame around the reused native memcpy interior.
from verify_c_leaf import LEAVES as _copy_leaves
for _owner, _copy in (('fread_', 'fread_buffer_copy_'),
                      ('fwrite_', 'fwrite_buffer_copy_'),
                      ('initialize_arguments', 'arguments_buffer_copy_')):
    _original = next(row for row in ROUTINES if row[0] == _owner)
    ROUTINES.remove(_original)
    _name, _source, _file, _base, _size, _fields = _original
    _offset, _group = GROUP_SLICES.pop(_name, (0, _size))
    _data = DATA_POINTER_SITES.pop(_name, ())
    _raw, _length = _copy_leaves[_copy]
    _begin = _raw - 0x25600 - _base
    _end = _begin + _length
    if not 0 < _begin < _end < _size:
        raise ValueError('Runtime copy partition outside owner')
    if any(site < bound < site + 4 for site in _fields for bound in (_begin, _end)):
        raise ValueError('Runtime copy partition splits a pointer')
    if any(_begin <= site < _end for site in _fields):
        raise ValueError('Native runtime copy unexpectedly owns a pointer')
    for _a, _b in ((0, _begin), (_end, _size)):
        _symbol = _name.rstrip('_') + '_retained_' + format(_a, 'x')
        _pointers = {site - _a: target for site, target in _fields.items() if _a <= site < _b}
        ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a, _pointers))
        GROUP_SLICES[_symbol] = (_offset + _a, _group)
        DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)


# The C entry owns the original prologue, error exits and request setup.
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_0')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name, ())
if _base != 0x60944 or _size != 0xdf or _fields or _data:
    raise ValueError('Unexpected fwrite entry partition')
ROUTINES.append(('fwrite_retained_66', _source, _file, _base + 102, _size - 102, {}))
GROUP_SLICES['fwrite_retained_66'] = (_offset + 102, _group)
DATA_POINTER_SITES['fwrite_retained_66'] = ()


# Post-copy C updates the cursor/count/dirty flag and reaches original loop code.
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_f5')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name, ())
if _base != 0x60a39 or _size != 487 - 0xf5 or _fields or _data:
    raise ValueError('Unexpected fwrite post-copy partition')
ROUTINES.append(('fwrite_retained_128', _source, _file, _base + 51, _size - 51, {}))
GROUP_SLICES['fwrite_retained_128'] = (_offset + 51, _group)
DATA_POINTER_SITES['fwrite_retained_128'] = ()


# Native direct-write dispatch and loop bookkeeping replace the next retained spans.
for _old, _new, _expected_base, _consumed in (
    ('fwrite_retained_66', 'fwrite_retained_c4', 0x609aa, 94),
    ('fwrite_retained_128', 'fwrite_retained_14a', 0x60a6c, 34),
):
    _original = next(row for row in ROUTINES if row[0] == _old)
    ROUTINES.remove(_original)
    _name, _source, _file, _base, _size, _fields = _original
    _offset, _group = GROUP_SLICES.pop(_name)
    _data = DATA_POINTER_SITES.pop(_name, ())
    if _base != _expected_base or _size <= _consumed or _fields or _data:
        raise ValueError('Unexpected fwrite binary partition')
    ROUTINES.append((_new, _source, _file, _base + _consumed, _size - _consumed, {}))
    GROUP_SLICES[_new] = (_offset + _consumed, _group)
    DATA_POINTER_SITES[_new] = ()


# Buffered setup is entirely C; retain only loop dispatch and the text loop/restore.
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_c4')
ROUTINES.remove(_original)
if _original[3:] != (0x60a08, 27, {}):
    raise ValueError('Unexpected fwrite buffer partition')
GROUP_SLICES.pop(_original[0])
if DATA_POINTER_SITES.pop(_original[0], ()):
    raise ValueError('Unexpected fwrite buffer pointers')
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_14a')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name, ())
if _base != 0x60a8e or _size != 157 or _fields or _data:
    raise ValueError('Unexpected fwrite text partition')
for _a, _b in ((0, 18), (48, 115)):
    _name = 'fwrite_retained_' + format(0x14a + _a, 'x')
    ROUTINES.append((_name, _source, _file, _base + _a, _b - _a, {}))
    GROUP_SLICES[_name] = (_offset + _a, _group)
    DATA_POINTER_SITES[_name] = ()


# The complete text loop and mode restoration are now C.
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_17a')
ROUTINES.remove(_original)
if _original[3:] != (0x60abe, 67, {}):
    raise ValueError('Unexpected fwrite text loop partition')
GROUP_SLICES.pop(_original[0])
if DATA_POINTER_SITES.pop(_original[0], ()):
    raise ValueError('Unexpected fwrite text loop pointers')


# Compiler branches consume the accepted C advancement's live zero flag.
_original = next(row for row in ROUTINES if row[0] == 'fwrite_retained_14a')
ROUTINES.remove(_original)
if _original[3:] != (0x60a8e, 18, {}):
    raise ValueError('Unexpected fwrite dispatch partition')
GROUP_SLICES.pop(_original[0])
if DATA_POINTER_SITES.pop(_original[0], ()):
    raise ValueError('Unexpected fwrite dispatch pointers')


# Native permission/request entry retains the original fread local/input frame.
_original = next(row for row in ROUTINES if row[0] == 'fread_retained_0')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name, ())
if _base != 0x60638 or _size != 0x79 or _fields or _data:
    raise ValueError('Unexpected fread entry partition')
ROUTINES.append(('fread_retained_38', _source, _file, _base + 56, _size - 56, {}))
GROUP_SLICES['fread_retained_38'] = (_offset + 56, _group)
DATA_POINTER_SITES['fread_retained_38'] = ()


# Binary refill/counter/return phases are native; retain the original request
# store and the text path at their original addresses.
for _old, _ranges in (('fread_retained_38', ((0x57, 0x5b),)),
                       ('fread_retained_8f', ((0x144, 0x1b8),))):
    _row = next(row for row in ROUTINES if row[0] == _old)
    ROUTINES.remove(_row)
    _name, _source, _file, _base, _size, _fields = _row
    _offset, _group = GROUP_SLICES.pop(_name)
    if _fields or DATA_POINTER_SITES.pop(_name, ()):
        raise ValueError('Unexpected fread binary pointers')
    if (_base, _size) != ((0x60670, 0x41) if _old.endswith('_38') else (0x606c7, 0x13b)):
        raise ValueError('Unexpected fread binary partition')
    for _a, _b in _ranges:
        _symbol = 'fread_retained_' + format(_a, 'x')
        ROUTINES.append((_symbol, _source, _file, 0x60638 + _a, _b - _a, {}))
        GROUP_SLICES[_symbol] = (_offset + 0x60638 + _a - _base, _group)
        DATA_POINTER_SITES[_symbol] = ()


# All 458 fread bytes now come from checked C contexts and the shared copy.
for _name, _base, _size in (('fread_retained_57',0x6068f,4),
                             ('fread_retained_144',0x6077c,116)):
    _row = next(row for row in ROUTINES if row[0] == _name)
    if _row[3:] != (_base,_size,{}) or DATA_POINTER_SITES.pop(_name, ()):
        raise ValueError('Unexpected final fread assembly partition')
    ROUTINES.remove(_row)
    GROUP_SLICES.pop(_name)


_original=next(row for row in ROUTINES if row[0]=='spritevline_')
ROUTINES.remove(_original)
_name,_source,_file,_base,_size,_fields=_original
_offset,_group=GROUP_SLICES.pop(_name,(0,_size));_data=DATA_POINTER_SITES.pop(_name,())
if (_base,_size,_fields,_data)!=(0x74910,56,{},()):
    raise ValueError('Unexpected spritevline split context')
for _a,_b in ((0,0x0e),(0x1c,_size)):
    if any(site<bound<site+4 for site in _fields for bound in (_a,_b)):
        raise ValueError('Spritevline split divides a fixup')
    _symbol='spritevline_asm_'+format(_a,'x')
    ROUTINES.append((_symbol,_source,_file,_base+_a,_b-_a,
                     {site-_a:target for site,target in _fields.items() if _a<=site<_b}))
    GROUP_SLICES[_symbol]=(_offset+_a,_group)
    DATA_POINTER_SITES[_symbol]=tuple(site-_a for site in _data if _a<=site<_b)

_original=next(row for row in ROUTINES if row[0]=='mspritevline_')
ROUTINES.remove(_original)
_name,_source,_file,_base,_size,_fields=_original
_offset,_group=GROUP_SLICES.pop(_name,(0,_size));_data=DATA_POINTER_SITES.pop(_name,())
if (_base,_size,_fields,_data)!=(0x74980,60,{},()):
    raise ValueError('Unexpected mspritevline split context')
for _a,_b in ((0,0x0e),(0x20,_size)):
    if any(site<bound<site+4 for site in _fields for bound in (_a,_b)):
        raise ValueError('Mspritevline split divides a fixup')
    _symbol='mspritevline_asm_'+format(_a,'x')
    ROUTINES.append((_symbol,_source,_file,_base+_a,_b-_a,
                     {site-_a:target for site,target in _fields.items() if _a<=site<_b}))
    GROUP_SLICES[_symbol]=(_offset+_a,_group)
    DATA_POINTER_SITES[_symbol]=tuple(site-_a for site in _data if _a<=site<_b)

_original_extend=next(row for row in ROUTINES if row[0]=='extend_single')
ROUTINES.remove(_original_extend)
_name,_source,_file,_base,_size,_fields=_original_extend
_offset,_group=GROUP_SLICES.pop(_name,(0,_size));_data=DATA_POINTER_SITES.pop(_name,())
if (_base,_size)!=(0x69d9e,69) or _fields or _data:
    raise ValueError('Unexpected extend_single context')
for _a,_b in ((0,0x39),(0x42,_size)):
    _symbol='extend_single_'+format(_a,'x')
    ROUTINES.append((_symbol,_source,_file,_base+_a,_b-_a,{}))
    GROUP_SLICES[_symbol]=(_offset+_a,_group)
    DATA_POINTER_SITES[_symbol]=()

_original_round=next(row for row in ROUTINES if row[0]=='round_single_significand')
ROUTINES.remove(_original_round)
_name,_source,_file,_base,_size,_fields=_original_round
_offset,_group=GROUP_SLICES.pop(_name,(0,_size));_data=DATA_POINTER_SITES.pop(_name,())
if (_base,_size)!=(0x67f84,60) or _fields or _data:
    raise ValueError('Unexpected round_single_significand context')
for _a,_b in ((0,0x2e),(0x37,_size)):
    _symbol='round_single_significand_'+format(_a,'x')
    ROUTINES.append((_symbol,_source,_file,_base+_a,_b-_a,{}))
    GROUP_SLICES[_symbol]=(_offset+_a,_group)
    DATA_POINTER_SITES[_symbol]=()
_address_absolute=next(row for row in ROUTINES if row[0]=='address_absolute')
ROUTINES.remove(_address_absolute)

_cosine_extended=next(row for row in ROUTINES if row[0]=='cosine_extended')
if (_cosine_extended[3],_cosine_extended[4])!=(0x6a8cd,13):
    raise ValueError('Unexpected cosine wrapper span')
ROUTINES.remove(_cosine_extended)

_tangent_extended=next(row for row in ROUTINES if row[0]=='tangent_extended')
if (_tangent_extended[3],_tangent_extended[4])!=(0x6a8da,13):
    raise ValueError('Unexpected tangent wrapper span')
ROUTINES.remove(_tangent_extended)

# Native C store helpers own these runs; retain each surrounding ASM slice.
_native_c_store_c_fixups = {
    'mhline_': {
        0x00: {1: 0x74b4a, 6: 0x74b63, 11: 0x74aec, 16: 0x306aac,
               21: 0x74b24, 26: 0x74b75, 31: 0x74b7d,
               36: 0x74b9d, 41: 0x74b00, 46: 0x306aa4, 51: 0x74b37,
               56: 0x74b50, 61: 0x306aa8, 66: 0x74b44, 71: 0x74b5d},
    },
    'thline_': {
        0x00: {1: 0x74cb0, 6: 0x74cc9, 11: 0x74c5e, 16: 0x306aac,
               21: 0x74cdf, 26: 0x74cf6, 31: 0x74c72, 36: 0x306aa4,
               41: 0x74c9d, 46: 0x74cb6, 51: 0x306aa8, 56: 0x74caa,
               61: 0x74cc3},
    },
    'sethlinesizes_': {
        0x00: {1: 475604, 6: 475630, 11: 475410},
        0x11: {18: 475484, 23: 475524, 28: 475557, 33: 475607,
               39: 475488, 45: 475528, 51: 475561, 57: 475698,
               63: 475729, 69: 475763, 75: 475800, 81: 475491,
               87: 475531, 93: 475564, 99: 475721, 105: 475755,
               111: 475792, 117: 475826},
        0x84: {134: 475700, 140: 475731, 146: 475771, 152: 475802},
    },
}

_native_c_store_data_sites = {
    'mhline_': {0x00: {16, 46, 61}},
    'thline_': {0x00: {16, 36, 51}},
    'sethlinesizes_': {0x00: set(), 0x11: set(), 0x84: set()},
}

_native_c_store_splits = (
    ('mhline_', (0x74a80, 80, 0, 305), ((0x00, 0x4b),)),
    ('thline_', (0x74bf0, 80, 0, 290), ((0x00, 0x41),)),
    ('partial_remainder', (0x6a209, 102, 0, 225), ((0x54, 0x5d),)),
    ('partial_remainder_retained_0', (0x6a209, 0x54, 0, 225), ((0x29, 0x32),)),
    ('trig_reduce_and_evaluate', (0x6a6cc, 503, 198, 737), ((0x42, 0x4b),)),
    ('evaluate_polynomial_in_place', (0x6abb0, 32, 204, 236), ((0x14, 0x1d),)),
    ('exp2_minus_one', (0x6a910, 468, 40, 508), ((0x168, 0x171), (0x1a3, 0x1ac))),
    ('exp2_minus_one_retained_0', (0x6a910, 0x168, 40, 508), ((0x7f, 0x88),)),
    ('log2_multiply', (0x6a3f1, 67, 95, 627), ((0x34, 0x3d),)),
    ('log2_extended', (0x6a434, 465, 162, 627),
     ((0x6d, 0x76), (0xc5, 0xce), (0x1c2, 0x1cb))),
    ('reduced_arctangent', (0x6a0a6, 355, 0, 355), ((0x6c, 0x75), (0xf9, 0x102))),
    ('evaluate_odd_polynomial', (0x6ac22, 72, 82, 154), ((0x3b, 0x44),)),
    ('trig_reduce_and_evaluate_retained_4b', (0x6a717, 428, 273, 737),
     ((0x19b, 0x1a4),)),
    ('divide_extended', (0x697d3, 42, 0, 763), ((0x1e, 0x27),)),
    ('multiply_extended', (0x699a8, 42, 469, 763), ((0x1e, 0x27),)),
    ('add_extended', (0x69574, 42, 14, 468), ((0x1e, 0x27),)),
    ('add_extended_stack', (0x6959e, 48, 56, 468), ((0x22, 0x2b),)),
    ('fldz', (0x68d0d, 87, 486, 573), ((0x2f, 0x38),)),
    ('fld1', (0x68b71, 67, 169, 573), ((0x2f, 0x3e),)),
    ('fptan', (0x68de0, 76, 124, 266), ((0x38, 0x47),)),
    ('extend_integer', (0x69b92, 70, 0, 198), ((0x3a, 0x43),)),
    ('round_double_significand', (0x67fc0, 50, 60, 298), ((0x20, 0x2d),)),
    ('compare_extended', (0x6973a, 153, 0, 153),
     ((0x01, 0x06), (0x0b, 0x12), (0x18, 0x1c), (0x21, 0x28), (0x2a, 0x2e))),
    ('sethlinesizes_', (0x73ff0, 157, 0, 732),
     ((0x00, 0x0f), (0x11, 0x79), (0x84, 0x9c))),
)
for _owner, _expected, _cuts in _native_c_store_splits:
    _original = next(row for row in ROUTINES if row[0] == _owner)
    ROUTINES.remove(_original)
    _name, _source, _file, _base, _size, _fields = _original
    _offset, _group = GROUP_SLICES.pop(_name, (0, _size))
    _data = DATA_POINTER_SITES.pop(_name, ())
    if (_base, _size, _offset, _group) != _expected:
        raise ValueError('Unexpected native C store owner span: ' + _owner)
    _previous = 0
    _retained = []
    for _begin, _end in _cuts:
        if not _previous <= _begin < _end < _size:
            raise ValueError('Invalid native C store range: ' + _owner)
        if any(site < edge < site + 4 for site in _fields for edge in (_begin, _end)):
            raise ValueError('Native C store split bisects an LE pointer: ' + _owner)
        _expected_c_fixups = _native_c_store_c_fixups.get(_owner, {}).get(_begin, {})
        _actual_c_fixups = {site: target for site, target in _fields.items()
                            if _begin <= site < _end}
        if _actual_c_fixups != _expected_c_fixups:
            raise ValueError('Unexpected C-owned LE fixup set: ' + _owner)
        if any(site < edge < site + 4 for site in _data for edge in (_begin, _end)):
            raise ValueError('Native C store split bisects a DATA pointer: ' + _owner)
        _actual_c_data_sites = {site for site in _data if _begin <= site < _end}
        _expected_data_sites = _native_c_store_data_sites.get(_owner, {}).get(
            _begin, set(_expected_c_fixups))
        if _actual_c_data_sites != _expected_data_sites:
            raise ValueError('Unexpected C-owned DATA fixup set: ' + _owner)
        if _previous < _begin:
            _retained.append((_previous, _begin))
        _previous = _end
    if _previous < _size:
        _retained.append((_previous, _size))
    for _a, _b in _retained:
        _symbol = _owner + '_retained_' + format(_a, 'x')
        _pointers = {site - _a: target for site, target in _fields.items() if _a <= site < _b}
        ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a, _pointers))
        GROUP_SLICES[_symbol] = (_offset + _a, _group)
        DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)




_original = next(row for row in ROUTINES if row[0] == 'vlineasm4_')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name, (0, _size))
_data = DATA_POINTER_SITES.pop(_name, ())
_vline_begin, _vline_end = 1, 133
_vline_sites = {2, 8, 13, 19, 24, 30, 35, 41, 46, 52, 57, 63,
                68, 74, 79, 85, 90, 96, 101, 107, 112, 118, 123, 129}
if (_base, _size) != (0x74510, 331) or _fields.keys() & set(range(_vline_begin, _vline_end)) != _vline_sites:
    raise ValueError('Unexpected vlineasm4 C patch boundary/fixups')
for _a, _b in ((0, _vline_begin), (_vline_end, _size)):
    _symbol = _name + '_retained_' + format(_a, 'x')
    ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a,
                     {site - _a: target for site, target in _fields.items() if _a <= site < _b}))
    GROUP_SLICES[_symbol] = (_offset + _a, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)


_original = next(row for row in ROUTINES if row[0] == 'mvlineasm4_')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name, (0, _size))
_data = DATA_POINTER_SITES.pop(_name, ())
_mvline_begin, _mvline_end = 1, 89
_mvline_sites = {2, 8, 13, 19, 24, 30, 35, 41, 46, 52, 57, 63, 68, 74, 79, 85}
if (_base, _size) != (0x74660, 631) or _fields.keys() & set(range(_mvline_begin, _mvline_end)) != _mvline_sites:
    raise ValueError('Unexpected mvlineasm4 C patch boundary/fixups')
for _a, _b in ((0, _mvline_begin), (_mvline_end, _size)):
    _symbol = _name + '_retained_' + format(_a, 'x')
    ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a,
                     {site - _a: target for site, target in _fields.items() if _a <= site < _b}))
    GROUP_SLICES[_symbol] = (_offset + _a, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)


_original = next(row for row in ROUTINES if row[0] == 'start_real_mode_audio_service')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name)
_audio_start_cuts = ((0x11, 0x1f), (0x23, 0x2d))
if ((_base, _size, _offset, _group) != (0x66a2c, 108, 1003, 1331)
        or _fields != {0x0d: 0x96ba0, 0x3a: 0x96ba0, 0x43: 0x96ba0}
        or _data != (0x0d, 0x3a, 0x43)):
    raise ValueError('Unexpected real-mode audio start owner/fixups')
_cursor = 0
for _a, _b in _audio_start_cuts:
    if not _cursor < _a < _b < _size:
        raise ValueError('Invalid real-mode audio start C slice')
    if any(site < edge < site + 4 for site in _fields for edge in (_a, _b)):
        raise ValueError('Real-mode audio start split bisects an LE fixup')
    if any(_a <= site < _b for site in _fields) or any(_a <= site < _b for site in _data):
        raise ValueError('Real-mode audio start C slice unexpectedly owns a fixup')
    _symbol = _name + '_retained_' + format(_cursor, 'x')
    ROUTINES.append((_symbol, _source, _file, _base + _cursor, _a - _cursor,
                     {site - _cursor: target for site, target in _fields.items()
                      if _cursor <= site < _a}))
    GROUP_SLICES[_symbol] = (_offset + _cursor, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _cursor for site in _data
                                        if _cursor <= site < _a)
    _cursor = _b
_symbol = _name + '_retained_' + format(_cursor, 'x')
ROUTINES.append((_symbol, _source, _file, _base + _cursor, _size - _cursor,
                 {site - _cursor: target for site, target in _fields.items()
                  if _cursor <= site < _size}))
GROUP_SLICES[_symbol] = (_offset + _cursor, _group)
DATA_POINTER_SITES[_symbol] = tuple(site - _cursor for site in _data
                                    if _cursor <= site < _size)


_original = next(row for row in ROUTINES if row[0] == 'stop_real_mode_audio_service')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name)
_data = DATA_POINTER_SITES.pop(_name)
_audio_stop_cuts = ((0x11, 0x1f), (0x23, 0x2d))
if ((_base, _size, _offset, _group) != (0x66a98, 77, 1111, 1331)
        or _fields != {0x0d: 0x96ba0, 0x3a: 0x96ba0}
        or _data != (0x0d, 0x3a)):
    raise ValueError('Unexpected real-mode audio stop owner/fixups')
_cursor = 0
for _a, _b in _audio_stop_cuts:
    if not _cursor < _a < _b < _size:
        raise ValueError('Invalid real-mode audio stop C slice')
    if any(site < edge < site + 4 for site in _fields for edge in (_a, _b)):
        raise ValueError('Real-mode audio stop split bisects an LE fixup')
    if any(_a <= site < _b for site in _fields) or any(_a <= site < _b for site in _data):
        raise ValueError('Real-mode audio C slice unexpectedly owns a fixup')
    _symbol = _name + '_retained_' + format(_cursor, 'x')
    ROUTINES.append((_symbol, _source, _file, _base + _cursor, _a - _cursor,
                     {site - _cursor: target for site, target in _fields.items()
                      if _cursor <= site < _a}))
    GROUP_SLICES[_symbol] = (_offset + _cursor, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _cursor for site in _data
                                        if _cursor <= site < _a)
    _cursor = _b
_symbol = _name + '_retained_' + format(_cursor, 'x')
ROUTINES.append((_symbol, _source, _file, _base + _cursor, _size - _cursor,
                 {site - _cursor: target for site, target in _fields.items()
                  if _cursor <= site < _size}))
GROUP_SLICES[_symbol] = (_offset + _cursor, _group)
DATA_POINTER_SITES[_symbol] = tuple(site - _cursor for site in _data
                                    if _cursor <= site < _size)

# Register-base address helpers are supplied by the matching C group.
for _name in ('address_eax', 'address_ecx', 'address_edx', 'address_ebx',
              'address_esi', 'address_edi', 'address_esp',
              'address_esp_disp8', 'address_ebp_disp8', 'address_esp_disp32',
              'address_ebp_disp32'):
    _row = next(row for row in ROUTINES if row[0] == _name)
    ROUTINES.remove(_row)
    GROUP_SLICES.pop(_name, None)
    DATA_POINTER_SITES.pop(_name, None)

_ipx_name = 'initialize_ipx'
_ipx_original = next(row for row in ROUTINES if row[0] == _ipx_name)
ROUTINES.remove(_ipx_original)
_ipx_name, _ipx_source, _ipx_file, _ipx_base, _ipx_size, _ipx_fields = _ipx_original
_ipx_offset, _ipx_group = GROUP_SLICES.pop(_ipx_name, (0, _ipx_size))
_ipx_data = DATA_POINTER_SITES.pop(_ipx_name, tuple(_ipx_fields))
_ipx_retained = ((0x14, 0x19), (0x24, 0x26), (0x30, 0x32),
                 (0xf2, 0xf9), (0x102, 0x109), (0x118, 0x125), (0x170, 0x17d),
                 (0x18e, 0x1af), (0x1d0, 0x1da),
                 (0x2e3, 0x2f7), (0x3ab, 0x3b1))
if (_ipx_base, _ipx_size, _ipx_offset, _ipx_group) != (0x41694, 945, 0, 945):
    raise ValueError('Unexpected IPX assembly extent')
if any(site < boundary < site + 4 for site in _ipx_fields
       for a, b in _ipx_retained for boundary in (a, b)):
    raise ValueError('IPX assembly slice splits a relocation')
for _a, _b in _ipx_retained:
    _symbol = 'initialize_ipx_retained_' + format(_a, 'x')
    ROUTINES.append((_symbol, _ipx_source, _ipx_file, _ipx_base + _a, _b - _a,
                     {site - _a: target for site, target in _ipx_fields.items()
                      if _a <= site < _b}))
    GROUP_SLICES[_symbol] = (_ipx_offset + _a, _ipx_group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _ipx_data if _a <= site < _b)


# Reuse the compiler-generated angle normalization from update_actor_common_.
_actor_angle_spans = (
    ('update_actor_profile_two_mode_three', 0x16cda),
    ('update_actor_profile_one_mode_three', 0x18c69),
    ('update_actor_profile_one_mode_six', 0x192be),
)
for _name, _loaded in _actor_angle_spans:
    _index = next(index for index, row in enumerate(ROUTINES) if row[0] == _name)
    _row = ROUTINES[_index]
    _start = _loaded - _row[3]
    _end = _start + 38
    _source, _binary, _size = _row[1], _row[2], _row[4]
    _group_offset, _group_size = GROUP_SLICES.pop(_name, (0, _size))
    _sites = DATA_POINTER_SITES.pop(_name)
    _split = (
        (_name + '_before_angle_c', 0, _start),
        (_name + '_after_angle_c', _end, _size),
    )
    _rows = []
    for _symbol, _begin, _finish in _split:
        _rows.append((
            _symbol, _source, _binary, _row[3] + _begin, _finish - _begin,
            {site - _begin: target for site, target in _row[5].items()
             if _begin <= site < _finish},
        ))
        GROUP_SLICES[_symbol] = (_group_offset + _begin, _group_size)
        DATA_POINTER_SITES[_symbol] = tuple(site - _begin for site in _sites
                                            if _begin <= site < _finish)
    ROUTINES[_index:_index + 1] = _rows


# These C slices include `.check_view_cone` at byte 25; NASM retains that
# branch target while reserving the complete 28-byte placement.
for _symbol, _address, _size, _c_start in ACTOR_COMMON_REUSED_SPANS:
    _index = next(index for index, row in enumerate(ROUTINES)
                  if row[3] <= _address < row[3] + row[4])
    _row = ROUTINES[_index]
    _begin = _address - _row[3]
    _end = _begin + _size
    if _end > _row[4]:
        raise ValueError('Actor-common C slice crosses an assembly span: ' + _symbol)
    _base, _group_size = GROUP_SLICES.pop(_row[0], (0, _row[4]))
    _sites = DATA_POINTER_SITES.pop(_row[0], ())
    _replacement = []
    for _suffix, _start, _finish in (('before', 0, _begin), ('after', _end, _row[4])):
        if _start == _finish:
            continue
        _name = _row[0] + '_actor_common_' + _suffix
        _replacement.append((
            _name, _row[1], _row[2], _row[3] + _start, _finish - _start,
            {site - _start: target for site, target in _row[5].items()
             if _start <= site < _finish},
        ))
        GROUP_SLICES[_name] = (_base + _start, _group_size)
        DATA_POINTER_SITES[_name] = tuple(site - _start for site in _sites
                                          if _start <= site < _finish)
    ROUTINES[_index:_index + 1] = _replacement


# Keep the complete NASM reference for both profiles. Only the gaps between
# independently bound distance checks, sound choices and playback calls enter the final link.
import actor_profile_sounds as _sounds
import actor_action_distances as _distances
import actor_response as _response
import actor_sound_state as _post


def _split_profile_operations(profile, mode, base, expected_size):
    index = next(i for i, row in enumerate(ROUTINES) if row[3] == base)
    name, source, filename, address, length, fields = ROUTINES[index]
    if not name.startswith(f'update_actor_profile_{profile}_mode_{mode}') or length != expected_size:
        raise ValueError('Actor assembly extent changed')
    sites = DATA_POINTER_SITES.pop(name)
    offset, total = GROUP_SLICES.pop(name, (0, length))
    cuts = [(at, _sounds.size(public)) for at, public in _sounds.choices(mode)]
    for owner, x, y in _distances.PATHS:
        if base <= x < base + length and not base <= owner < x < y < base + length:
            raise ValueError('Actor distance pair crosses its owner')
    cuts.extend((at - base, size) for _, at, size, _, _ in (*_distances.placements(), *_response.placements())
                if base <= at < base + length)
    cuts.extend((at - base, size) for _, at, size, _ in _post.placements()
                if base <= at < base + length)
    retained = []
    cursor = 0
    for start, count in sorted(cuts) + [(length, 0)]:
        end = start + count
        if not cursor <= start <= end <= length:
            raise ValueError('Overlapping actor placements')
        if any(site < bound < site + 4 for site in fields for bound in (start, end)):
            raise ValueError('Actor split crosses an LE pointer')
        if cursor < start:
            symbol = f'mode_{mode}_{profile}_retained_{cursor:x}'
            pointers = {k - cursor: v for k, v in fields.items() if cursor <= k < start}
            retained.append((symbol, source, filename, base + cursor, start - cursor, pointers))
            GROUP_SLICES[symbol] = (offset + cursor, total)
            DATA_POINTER_SITES[symbol] = tuple(k - cursor for k in sites if cursor <= k < start)
        cursor = end
    ROUTINES[index:index + 1] = retained


for _owner in _sounds.OWNERS:
    _split_profile_operations(*_owner)


import actor_visibility as _visibility


def _split_actor_paths(placements, label):
    # Preserve complete NASM inputs and their group-relative positions.
    pending = {at: n for _, at, n, _, _ in placements()}
    result = []
    for row in ROUTINES:
        name, source, filename, base, length, fields = row
        cuts = sorted(at for at in pending if base <= at < base + length)
        if not cuts:
            result.append(row)
            continue
        offset, total = GROUP_SLICES.pop(name, (0, length))
        sites = DATA_POINTER_SITES.pop(name)
        cursor = base
        for at in cuts + [base + length]:
            stop = at + pending.pop(at) if at < base + length else at
            if not cursor <= at <= stop <= base + length:
                raise ValueError('Actor path placement exceeds owner or overlaps')
            if any(base + k < b < base + k + 4 for k in fields for b in (at, stop)):
                raise ValueError('Actor path split crosses a pointer')
            if cursor < at:
                lo, hi = cursor - base, at - base
                symbol = name if not lo else f'{name}_{label}_gap_{lo:x}'
                pointers = {k - lo: v for k, v in fields.items() if lo <= k < hi}
                result.append((symbol, source, filename, cursor, at - cursor, pointers))
                GROUP_SLICES[symbol] = (offset + lo, total)
                DATA_POINTER_SITES[symbol] = tuple(k - lo for k in sites if lo <= k < hi)
            cursor = stop
    if pending:
        raise ValueError('Missing actor path assembly owner')
    ROUTINES[:] = result


def _split_assembly_c_slices(symbol, c_slices, label, c_relocations=None):
    """Split one flat NASM routine around exact C placements."""
    row = next(row for row in ROUTINES if row[0] == symbol)
    ROUTINES.remove(row)
    _, source, binary, base, size, fields = row
    binary_base, binary_size = GROUP_SLICES.pop(symbol, (0, size))
    data_sites = set(DATA_POINTER_SITES.pop(symbol, ()))
    c_relocations = c_relocations or {}
    transferred = set()
    cursor = 0

    def keep(start, end, suffix):
        if start >= end:
            return
        name = f'{symbol}_{label}_{suffix}'
        pointers = {}
        for site, target in fields.items():
            if site < end and site + 4 > start:
                if not start <= site or site + 4 > end:
                    raise ValueError('C slice split crosses a relocation field')
                pointers[site - start] = target
        ROUTINES.append((name, source, binary, base + start, end - start, pointers))
        GROUP_SLICES[name] = (binary_base + start, binary_size)
        DATA_POINTER_SITES[name] = tuple(site - start for site in data_sites
                                          if start <= site and site + 4 <= end)

    for index, (start, end) in enumerate(c_slices):
        if not 0 <= cursor <= start < end <= size:
            raise ValueError('Invalid or overlapping C slice range')
        keep(cursor, start, f'retained_{index}')
        for site, target in fields.items():
            if site < end and site + 4 > start:
                if not start <= site or site + 4 > end or c_relocations.get(site) != target:
                    raise ValueError(f'C slice overlaps unverified relocation {symbol} {site:#x} {target:#x}')
                transferred.add(site)
        if any(start <= site < end and site not in transferred for site in data_sites):
            raise ValueError('C slice overlaps unverified assembly DATA pointer metadata')
        name = f'{symbol}_{label}_c_{index}'
        ROUTINES.append((name, source, binary, base + start, end - start, {}))
        GROUP_SLICES[name] = (binary_base + start, binary_size)
        DATA_POINTER_SITES[name] = ()
        cursor = end
    keep(cursor, size, 'retained_suffix')
    if transferred != set(c_relocations):
        raise ValueError('Unused C relocation authorization')


import actor_goal as _goal
_split_actor_paths(_visibility.placements, 'sight')
_split_actor_paths(_goal.placements, 'goal')
import actor_profile_one as _actor_one
_split_actor_paths(_actor_one.placements, 'movement')

# Reuse compiler-generated fragments while retaining their original flat bins.
_split_assembly_c_slices('address_cga_two_bit_pixel', ((0, 22),), 'cga')
_split_assembly_c_slices('execute_graphics_line_kernel',
                          ((194, 212), (270, 288), (375, 393)), 'copy')

_split_assembly_c_slices('strcat_', ((0, 7), (7, 10), (10, 25), (31, 45), (47, 48), (48, 49), (49, 55)), 'intrinsic')
_split_assembly_c_slices('write_', ((0x44, 0x5a), (0x111, 0x11b), (0x16b, 0x175), (0x19d, 0x1a5)), 'append_seek')
_split_assembly_c_slices('sopen_', ((0xc, 0x14), (0x18, 0x1d), (0x27, 0x29), (0x29, 0x2b), (0x2b, 0x30), (0x30, 0x38), (0x3c, 0x3e), (0x40, 0x42), (0x4b, 0x4e), (0x54, 0x57), (0x59, 0x62), (0x6b, 0x84), (0x92, 0x94), (0x94, 0x96), (0x96, 0x98), (0x98, 0x9e), (0xa6, 0xb0), (0xe3, 0xfd), (0xfd, 0xff), (0xff, 0x105), (0x105, 0x107), (0x107, 0x10d), (0x119, 0x121), (0x130, 0x132), (0x134, 0x13c), (0x148, 0x14a), (0x156, 0x168), (0x172, 0x175), (0x17b, 0x17e), (0x184, 0x187), (0x191, 0x193), (0x197, 0x199), (0x199, 0x1a5), (0x1a5, 0x1b1), (0x1b1, 0x1b3)), 'default_mode', {0xee: 0x96ab0, 0x1a7: 0x9445d})
_split_assembly_c_slices('read_', ((0x1b, 0x2a), (0x41, 0x4b), (0x59, 0x63), (0x79, 0x83), (0x8f, 0x94), (0xaf, 0xb6), (0xba, 0xbc), (0xbf, 0xc1), (0xc1, 0xc6), (0xc7, 0xce), (0xd0, 0xe0), (0xe4, 0xe6)), 'mode_error')
_split_assembly_c_slices('malloc_', ((0xe, 0x17), (0x19, 0x1b), (0x25, 0x28), (0x28, 0x2c), (0x33, 0x3f), (0x3f, 0x45), (0x47, 0x4f), (0x51, 0x5d), (0x63, 0x7e), (0x82, 0x97), (0xca, 0xd4)), 'heap', {0x41: 0x941c0, 0x49: 0x941bc, 0x53: 0x941c0, 0x59: 0x941b8, 0x69: 0x941bc, 0x83: 0x941c0, 0x90: 0x941c0, 0xd0: 0x3091e5})
_split_assembly_c_slices('strcpy_', ((0, 28),), 'copy')
_split_assembly_c_slices('__MemFree', ((0xa, 0x23), (0x23, 0x42), (0x42, 0x68), (0x6a, 0x71), (0x71, 0x78), (0x85, 0x9d), (0x9d, 0xa7), (0xa7, 0xbe), (0xbe, 0xdd), (0xdd, 0xee), (0xee, 0x106)), 'update')
_split_assembly_c_slices('__MemAllocator', ((10, 31), (0x1f, 0x33), (0x33, 0x4f), (0x53, 0x63), (0x63, 0x81), (0x81, 0x96), (0x96, 0x9e)), 'c')

# Reuse the verified selector-limit block from the near-heap query.
_original = next(row for row in ROUTINES if row[0] == 'expand_dgroup')
ROUTINES.remove(_original)
_name, _source, _file, _base, _size, _fields = _original
_offset, _group = GROUP_SLICES.pop(_name, (0, _size))
_data = DATA_POINTER_SITES.pop(_name, ())
if (_base != 0x65535 or _size != 324
        or {site for site in _fields if 0x64 <= site < 0x7c} != {104, 120}
        or any(site < bound < site + 4 for site in _fields for bound in (0x64, 0x7c))):
    raise ValueError('Unexpected heap growth slice')
if {site for site in _fields if 0x7f <= site < 0x92} != {0x81}:
    raise ValueError('Unexpected heap limit calculation pointers')
for _a, _b in ((0, 0x2e), (0xfe, 0x11d), (0x13b, _size)):
    _symbol = 'expand_dgroup_retained_' + format(_a, 'x')
    _pointers = {site - _a: target for site, target in _fields.items() if _a <= site < _b}
    ROUTINES.append((_symbol, _source, _file, _base + _a, _b - _a, _pointers))
    GROUP_SLICES[_symbol] = (_offset + _a, _group)
    DATA_POINTER_SITES[_symbol] = tuple(site - _a for site in _data if _a <= site < _b)


_split_assembly_c_slices('expand_dgroup_retained_fe', ((0xa, 0xd), (0x11, 0x1f)), 'new_region')

_split_assembly_c_slices('configure_text_rows_in_text_mode', ((2, 8), (0x32, 0x4e), (0x138, 0x144)), 'text_rows', {53: 0x30920e, 315: 0x96c66})

_split_assembly_c_slices('configure_text_rows_in_graphics_mode', ((5, 18), (0x90, 0x99), (0x9b, 0xc4), (0xc8, 0xcf), (0xd5, 0xee)), 'graphics_rows', {0xa: 0x30920a, 0x93: 0x96c66, 0xbf: 0x30920c, 0xe2: 0x96c76})
_split_assembly_c_slices('configure_text_rows_in_graphics_mode_graphics_rows_retained_0',
    ((0, 5),), 'saved_registers')
_split_assembly_c_slices('configure_text_rows_in_graphics_mode_graphics_rows_retained_1',
    ((0x2f, 0x34), (0x70, 0x75)), 'font_selector')
_split_assembly_c_slices('configure_text_rows_in_text_mode_text_rows_retained_1',
    ((0x23, 0x28),), 'default_rows')
_split_assembly_c_slices('configure_text_rows_in_text_mode_text_rows_retained_2',
    ((0x4b, 0x50), (0xa6, 0xad), (0xaf, 0xb4)), 'font_services')
_split_assembly_c_slices('configure_text_rows_in_text_mode_text_rows_retained_0',
    ((0, 2),), 'saved_registers')
_split_assembly_c_slices('configure_text_rows_in_text_mode_text_rows_retained_2_font_services_retained_0',
    ((5, 8), (0x45, 0x49)), 'font_checks')
_split_assembly_c_slices('configure_text_rows_in_text_mode_text_rows_retained_2_font_services_retained_suffix',
    ((0xf, 0x13), (0x27, 0x2a)), 'font_checks')
_split_assembly_c_slices('configure_text_rows_in_graphics_mode_graphics_rows_retained_4',
    ((2, 4),), 'font_register')

_split_assembly_c_slices('draw_text_character', ((0x16, 0x3a),), 'text_buffer',
                          {0x19: 0x30920a, 0x21: 0x96d05, 0x28: 0x96cf9,
                           0x2f: 0x96d09, 0x36: 0x96cfb})

from verify_c_leaf import GRAPHICS_CLIP_LINE_SPANS
_clip_targets = {0x5c: 0x30921a, 0x78: 0x30921c, 0x8a: 0x309218,
                 0xa6: 0x309216, 0xd7: 0x30921a, 0xf5: 0x30921c,
                 0x108: 0x309218, 0x126: 0x309216}
_split_assembly_c_slices('clip_graphics_line',
    tuple((target, target + length) for target, _, length in GRAPHICS_CLIP_LINE_SPANS),
    'reconstructed', _clip_targets)

_split_assembly_c_slices('move_text_rows_prefix', ((0x12, 0x36),), 'text_buffer',
    {0x15: 0x30920a, 0x1d: 0x96d05, 0x24: 0x96cf9,
     0x2b: 0x96d09, 0x32: 0x96cfb})

_split_assembly_c_slices('move_text_rows_prefix_text_buffer_retained_suffix',
    ((0x13, 0x46),), 'row_addresses', {0x16: 0x96c78, 0x25: 0x309200})

_split_assembly_c_slices('move_text_rows_prefix_text_buffer_retained_suffix_row_addresses_retained_suffix',
    ((0xe, 0x26),), 'row_copy_setup')

_split_assembly_c_slices(
    'move_text_rows_prefix_text_buffer_retained_suffix_row_addresses_retained_suffix_row_copy_setup_retained_0',
    ((0, 14),), 'row_stride', {7: 0x309200})

_split_assembly_c_slices(
    'move_text_rows_prefix_text_buffer_retained_suffix_row_addresses_retained_suffix_row_copy_setup_retained_suffix',
    ((0xb, 0x17),), 'load_row_copy')
_split_assembly_c_slices('move_text_rows_suffix', ((0, 14),), 'advance_row_copy')

_split_assembly_c_slices(
    'move_text_rows_prefix_text_buffer_retained_suffix_row_addresses_retained_0',
    ((0, 12),), 'bios_access', {2: 0x96d01, 8: 0x96cf7})
_split_assembly_c_slices(
    'move_text_rows_prefix_text_buffer_retained_suffix_row_addresses_retained_suffix_row_copy_setup_retained_suffix_load_row_copy_retained_0',
    ((0, 5),), 'copy_guard')

_split_assembly_c_slices('scroll_text_retained_0', ((0, 4),), 'save_registers')
_split_assembly_c_slices('scroll_text_retained_1c1', ((1, 6),), 'restore_registers')

_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix',
    ((0x68, 0x7c), (0x84, 0x92)), 'bitmap_font',
    {0x6c: 0x97ec4, 0x85: 0x98b5c})

_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix_bitmap_font_retained_0',
    ((0x4f, 0x56), (0x56, 0x5d), (0x5e, 0x62)), 'text_height',
    {0x52: 0x3091fe, 0x59: 0x309202})

_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix_bitmap_font_retained_suffix',
    ((0, 0x1d), (0x21, 0x2f)), 'glyph_position')

# Transfer only instruction-aligned spans of the counted text draft.
_split_assembly_c_slices('write_text_retained_0', ((0, 3), (7, 9)), 'window_entry')
_split_assembly_c_slices('write_text_retained_197', ((1, 5),), 'window_return')

# The legacy font C draft supplies the BIOS calls and cursor port setup.
_split_assembly_c_slices('configure_other_text_font_suffix',
    ((0x23, 0x4b), (0x4e, 0x58)), 'font_services')

# Transfer the exact banked mode setup and publication instructions.
_split_assembly_c_slices('set_banked_graphics_mode',
    ((0, 11), (0xd, 0x12), (0x18, 0x36), (0x3c, 0x49),
     (0x49, 0x82), (0x82, 0x1f1)), 'mode_dispatch',
    {0x2f: 0x96f48, 0x55: 0x971c8, 0x5a: 0x3091e8, 0x68: 0x309249, 0x7e: 0x70b06,
     0x88: 0x96d0d, 0x8f: 0x96cfd, 0xb2: 0x309200, 0xbb: 0x309202,
     0xcc: 0x96d0d, 0xd3: 0x96cfd, 0xf6: 0x309200, 0xff: 0x309202,
     0x110: 0x96d0d, 0x117: 0x96cfd, 0x13a: 0x309200, 0x143: 0x309202,
     0x154: 0x96d0d, 0x15b: 0x96cfd, 0x179: 0x96d0d, 0x180: 0x96cfd,
     0x19e: 0x96d0d, 0x1a5: 0x96cfd, 0x1c8: 0x309200, 0x1d1: 0x309202,
     0x1da: 0x30920c, 0x1e8: 0x30920a})

_split_assembly_c_slices('move_text_rows_prefix_text_buffer_retained_0',
                         ((0, 18),), 'entry_frame')
_split_assembly_c_slices('malloc__heap_retained_0', ((0, 5),), 'register_saves')
_split_assembly_c_slices('address_cga_two_bit_pixel_cga_retained_suffix',
    ((0, 14), (17, 26), (31, 38), (38, 51), (51, 57),
     (57, 70), (70, 77), (77, 82)), 'cga_address',
    {22: 0x309226, 34: 0x3091f6, 41: 0x3091f0, 47: 0x3091f6, 53: 0x309228, 60: 0x3091ec})
_split_assembly_c_slices('draw_graphics_span',
    ((0, 12), (0x12, 0x1f), (0x29, 0x33), (0x35, 0x41), (0x45, 0x4b),
     (0x4d, 0x56), (0x56, 0x5f), (0x61, 0x68), (0x75, 0x7a), (0x8b, 0x92), (0xa0, 0xa7), (0xa7, 0xad), (0xad, 0xb6)),
    'span', {20: 0x309212, 27: 0x96c80, 46: 0x96c94, 56: 0x3091f6,
             80: 0x96c97, 100: 0x96c99, 142: 0x3091f6, 163: 0x96c80, 169: 0x3091ec})

_split_assembly_c_slices('draw_clipped_patterned_line',
    ((0, 10), (0x10, 0x15), (0x1b, 0x2a), (0x36, 0x43), (0x45, 0x58),
     (0x5a, 0x61), (0x63, 0x6b), (0x7b, 0x97), (0x9c, 0xa5), (0xa5, 0xab)),
    'clip', {30: 0x96c9b, 138: 0x96c80})

from verify_c_leaf import GRAPHICS_MOVE_ROWS_SPANS
_split_assembly_c_slices('move_graphics_rows',
    tuple((target, target + length) for target, _, length in GRAPHICS_MOVE_ROWS_SPANS),
    'growmov', {0x3f: 0x96c66, 0x67: 0x309212, 0x83: 0x309206})


# Keep the original SS prefixes around the compiled selector stores.
_split_assembly_c_slices('select_bitmap_replace', ((1, 11), (12, 22), (22, 23)), 'bmsel', {3: 629164, 7: 473952, 14: 629168, 18: 473967})
_split_assembly_c_slices('select_bitmap_and', ((1, 11), (12, 22), (22, 23)), 'bmsel', {3: 629164, 7: 473993, 14: 629168, 18: 474005})
_split_assembly_c_slices('select_bitmap_or', ((1, 11), (12, 22), (22, 23)), 'bmsel', {3: 629164, 7: 474021, 14: 629168, 18: 474027})
_split_assembly_c_slices('select_bitmap_xor', ((1, 11), (12, 22), (22, 23)), 'bmsel', {3: 629164, 7: 474043, 14: 629168, 18: 474049})


# Preserve existing character slices while replacing additional compiler spans.
_split_assembly_c_slices('draw_text_character_text_buffer_retained_0',
    ((4, 10), (10, 20)), "txtchr", {15: 617573})
_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix_bitmap_font_retained_0_text_height_retained_0',
    ((74, 79),), "txtchr", {})
_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix_bitmap_font_retained_1',
    ((2, 8),), "txtchr", {})
_split_assembly_c_slices('draw_text_character_text_buffer_retained_suffix_bitmap_font_retained_suffix_glyph_position_retained_suffix',
    ((20, 30), (30, 35), (46, 51), (57, 83), (97, 108), (134, 139), (148, 160), (164, 172), (190, 195), (210, 226), (230, 238), (250, 255), (265, 303), (303, 308)), "txtchr", {73: 3183122, 275: 617585, 285: 3183108})

_split_assembly_c_slices('set_extended_graphics_mode',
    ((0xc3, 0xc8), (0xcf, 0xdd), (0xe3, 0xec)), 'bank_shift',
    {0xd2: 0x309248, 0xe5: 0x309248})

_split_assembly_c_slices('set_extended_graphics_mode_bank_shift_retained_suffix',
    ((0x13e, 0x153), (0x155, 0x15a), (0x15c, 0x160),
     (0x162, 0x16c), (0x172, 0x177)), 'vbe_retry')

# Reuse the same verified BIOS sequence at each mode-check placement.
from verify_c_leaf import GRAPHICS_MODE_CHECK_SPANS as _mode_check_spans
_mode_splits = {}
for _target, _start in _mode_check_spans:
    _row = next(row for row in ROUTINES
                if row[1] == 'runtime/graphics_extended_mode.asm'
                and row[3] <= _target and _target + 33 - _start <= row[3] + row[4])
    _lo = _target - _row[3]
    _mid = _lo + 31 - _start
    _mode_splits.setdefault(_row[0], []).extend(((_lo, _mid), (_mid, _mid + 2)))
for _owner, _spans in _mode_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'mode_check')

# The signed comparison follows the already placed BIOS prefixes.
_compare_splits = {}
for _index, (_target, _start) in enumerate(_mode_check_spans):
    _base = _target - _start
    _lo, _hi = _base + 33, _base + (43 if _index in (0, 1, 5) else 35)
    _row = next(row for row in ROUTINES
                if row[1] == 'runtime/graphics_extended_mode.asm'
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _relative = _lo - _row[3]
    _compare_splits.setdefault(_row[0], []).append((_relative, _relative + 2))
    if _hi > _lo + 2:
        _compare_splits[_row[0]].append((_relative + 2, _hi - _row[3]))
for _owner, _spans in _compare_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'comparison')

# The BIOS setup also occurs in adapter detection and mode selection.
from verify_c_leaf import GRAPHICS_BIOS_SETUP_SPANS as _bios_setup_spans
_bios_splits = {}
for _target in _bios_setup_spans:
    _row = next(row for row in ROUTINES
                if row[1] in ('runtime/graphics_extended_mode.asm', 'runtime/graphics_adapter_probe.asm')
                and row[3] <= _target and _target + 12 <= row[3] + row[4])
    _bios_splits.setdefault(_row[0], []).append((_target - _row[3], _target - _row[3] + 12))
for _owner, _spans in _bios_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'bios_setup')

_split_assembly_c_slices('scroll_text_retained_0_save_registers_retained_suffix',
    ((6, 8), (8, 15)), 'entry_test', {10: 0x96c65})

from verify_c_leaf import GRAPHICS_MOVE_LOAD_SPANS as _move_load_spans, DATA_OFFSETS as _move_data
_move_load_splits = {}
for _target, _start, _size, _data_name in _move_load_spans:
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_move_rows.asm'
                and row[3] <= _target and _target + _size <= row[3] + row[4])
    _relative = _target - _row[3]
    _spans, _fields = _move_load_splits.setdefault(_row[0], ([], {}))
    _spans.append((_relative, _relative + _size))
    _site = _relative + (_size - 4)
    _fields[_site] = _move_data[_data_name] + 0x80000
for _owner, (_spans, _fields) in _move_load_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'pixel_load', _fields)

_override_row = next(row for row in ROUTINES
                     if row[1] == 'runtime/graphics_adapter_probe.asm'
                     and row[3] <= 0x72edc and 0x72eec <= row[3] + row[4])
_override_base = _override_row[3]
_split_assembly_c_slices(_override_row[0],
    ((0x72edc - _override_base, 0x72ee4 - _override_base),
     (0x72ee6 - _override_base, 0x72eec - _override_base)), 'override',
    {0x72edf - _override_base: 0x309236, 0x72ee8 - _override_base: 0x309236})

from verify_c_leaf import LEGACY_BIOS_SPANS as _legacy_bios_spans
_legacy_splits = {}
for _target, _start, _end in _legacy_bios_spans:
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_adapter_probe.asm'
                and row[3] <= _target and _target + _end - _start <= row[3] + row[4])
    _legacy_splits.setdefault(_row[0], []).append((_target - _row[3], _target - _row[3] + _end - _start))
for _owner, _spans in _legacy_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'legacy_bios')

from verify_c_leaf import VGA_REGISTER_SPANS as _vga_register_spans
_vga_splits = {}
for _target, _start, _size in _vga_register_spans:
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_adapter_probe.asm'
                and row[3] <= _target and _target + _size <= row[3] + row[4])
    _vga_splits.setdefault(_row[0], []).append((_target - _row[3], _target - _row[3] + _size))
for _owner, _spans in _vga_splits.items():
    _split_assembly_c_slices(_owner, tuple(sorted(_spans)), 'vga_register')

# The VBE retry supplies the same register transfer and BIOS interrupt.
_legacy_setup_row = next(row for row in ROUTINES
    if row[1] == 'runtime/graphics_extended_mode.asm'
    and row[3] <= 0x70867 and 0x70873 <= row[3] + row[4])
_split_assembly_c_slices(_legacy_setup_row[0],
    ((0x70867 - _legacy_setup_row[3], 0x70873 - _legacy_setup_row[3]),), 'legacy_bios_setup')

# Reuse the BIOS interrupt setup and text-font register frame.
for _source, _lo, _hi, _label in (
        ('runtime/graphics_adapter_probe.asm', 0x731d4, 0x731dc, 'probe_bios_interrupt'),
        ('runtime/graphics_text_rows.asm', 0x712b3, 0x712bb, 'other_font_frame')):
    _row = next(row for row in ROUTINES if row[1] == _source
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _hi - _row[3]),), _label)

for _lo, _hi, _label in ((0x70827, 0x70835, 'vbe_status'),
                         (0x70886, 0x7088e, 'legacy_compare')):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_extended_mode.asm'
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _hi - _row[3]),), _label)

# The complete packed blit wrappers are supplied by C.
for _symbol in ('blit_two_bit_', 'blit_two_bit_with_action_'):
    from verify_c_leaf import LEAVES as _c_leaves
    _raw, _size = _c_leaves[_symbol]
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_packed_pixels.asm'
                and row[3] == _raw - 0x25600 and row[4] == _size)
    _split_assembly_c_slices(_row[0], ((0, _size),), 'blit_wrapper')

# Both packed-pixel readers are now supplied by reordered C spans.
for _raw in (0x97447, 0x97456):
    _base = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_packed_pixels.asm'
                and row[3] == _base and row[4] == 15)
    _split_assembly_c_slices(_row[0], ((0, 3), (3, 8), (8, 15)), 'packed_read')

# Reuse the same VGA controller port setup in planar drawing and scans.
for _source, _lo in (
        ('runtime/graphics_planar_device.asm', 0x72277),
        ('runtime/graphics_planar_scan.asm', 0x72648),
        ('runtime/graphics_planar_scan.asm', 0x726fb)):
    _row = next(row for row in ROUTINES if row[1] == _source
                and row[3] <= _lo and _lo + 6 <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _lo + 6 - _row[3]),), 'controller_port')

for _source, _lo, _hi, _label in (
    ('runtime/dos_break.asm', 0x6af69, 0x6af70, 'sbrk_frame'),
    ('runtime/dos_break.asm', 0x6b009, 0x6b011, 'heap_limit'),
    ('runtime/dos_break.asm', 0x6b028, 0x6b02e, 'resize_frame'),
    ('runtime/dos_break.asm', 0x6b073, 0x6b07b, 'resize_result_0'),
    ('runtime/dos_break.asm', 0x6b085, 0x6b08d, 'resize_result_1'),
    ('runtime/graphics_text_rows.asm', 0x712f1, 0x712f8, 'font_segment'),
):
    _row = next(row for row in ROUTINES if row[1] == _source
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _hi - _row[3]),), _label)

_split_assembly_c_slices('and_byte_run', ((0, 13), (15, 16)), 'loop')
_split_assembly_c_slices('or_byte_run', ((0, 13), (15, 16)), 'loop')
_split_assembly_c_slices('xor_byte_run', ((0, 13), (15, 16)), 'loop')

_split_assembly_c_slices('replace_byte_run', ((0, 3), (5, 11), (13, 21), (21, 22), (22, 23), (25, 26)), 'copy')

_split_assembly_c_slices('capture_even_planes', ((0, 24),), 'capture')

_split_assembly_c_slices('capture_four_planes', ((0, 11), (11, 16), (16, 18), (20, 23)), 'capture')

_split_assembly_c_slices('prepare_planar_capture', ((0, 18),), 'prepare')
_split_assembly_c_slices('scan_interleaved_left', ((2, 7),), 'controller_port')
_split_assembly_c_slices('scan_interleaved_right', ((2, 7),), 'controller_port')
_split_assembly_c_slices('prepare_planar_write', ((0, 33),), 'prepare')
_split_assembly_c_slices('write_plane_tail', ((4, 23),), 'mask')
_split_assembly_c_slices('capture_plane', ((0, 3), (7, 20), (22, 41), (43, 46)), 'plane')
_split_assembly_c_slices('capture_interleaved_planes', ((0, 9), (9, 48), (52, 55), (57, 60)), 'interleaved')
_split_assembly_c_slices('draw_planar_span', ((0x2e, 0x38), (0x3a, 0x40), (0x5a, 0x5d), (0x5d, 0x71)), 'finish')
_split_assembly_c_slices('step_cga_up', ((1, 20), (22, 32)), 'step')
_split_assembly_c_slices('step_cga_up_alternate', ((1, 20), (22, 32)), 'step')
_split_assembly_c_slices('draw_patterned_planar_span',
    ((0x54, 0x5e), (0x60, 0x69), (0x6b, 0x79), (0x79, 0x7a), (0x7c, 0x88), (0x88, 0x89),
     (0x8b, 0x8e), (0x90, 0xaa), (0xac, 0xb0), (0xb0, 0xb7), (0xb7, 0xb9)),
    'tail', {0x64: 0x96c95, 0xa5: 0x96c95})

_split_assembly_c_slices('select_crtc_35_bank',
    ((0x1f, 0x21), (0x21, 0x32), (0x32, 0x33)), 'crtc')

_split_assembly_c_slices('fill_dword_pattern',
    ((4, 6), (8, 10), (13, 14), (25, 30), (30, 31), (31, 37), (42, 48), (48, 49), (49, 52), (52, 55), (66, 74), (74, 77), (86, 88), (91, 92), (94, 96), (99, 100), (102, 104), (107, 108)), 'dword')

_split_assembly_c_slices('fill_byte_pattern',
    ((6, 8), (10, 12), (12, 13), (20, 23), (23, 28), (34, 36), (45, 48), (48, 49)), 'bytes')

_split_assembly_c_slices('initialize_arguments_retained_0',
    ((0, 6), (11, 23), (29, 35), (37, 43), (47, 57), (59, 61), (69, 71), (73, 78)),
    'initargs', {0xc: 0x94470, 0x1f: 0x94470, 0x4a: 0x941a0})
_split_assembly_c_slices('initialize_arguments_retained_64',
    ((6, 11), (26, 31), (53, 63), (63, 68), (74, 79), (82, 89)),
    'initargs', {0x7: 0x94474, 0x36: 0x941a0, 0x3b: 0x9419c,
                 0x40: 0x941a0, 0x4b: 0x309250})

for _at, _end, _targets in (
        (0x7, 0x2a, {0x9: 0x9449a, 0x12: 0x9449b, 0x1b: 0x9449a}),
        (0x2c, 0x32, {}), (0x3e, 0x45, {}), (0x62, 0x64, {}),
        (0x66, 0x75, {}), (0x75, 0x84, {}), (0x84, 0x94, {}),
        (0x96, 0xa0, {}), (0xa8, 0xbf, {0xa9: 0x9446c, 0xae: 0x9446c})):
    _lo, _hi = 0x6af69 + _at, 0x6af69 + _end
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_break.asm'
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _relocs = {_lo - _row[3] + site - _at: target for site, target in _targets.items()}
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _hi - _row[3]),),
                             'adjust_break', _relocs)

# The near-heap allocation draft supplies the call setup and result tests.
for _at in (0x97, 0x7e, 0xa1, 0xa8, 0xac, 0xb3):
    _lo, _hi = 0x6126d + _at, 0x6126d + _at + 2
    _row = next(row for row in ROUTINES if row[1] == 'runtime/near_heap_wrappers.asm'
                and row[3] <= _lo and _hi <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_lo - _row[3], _hi - _row[3]),),
                             'allocate_call')

_split_assembly_c_slices('far_memmove', ((0, 2), (0x5d, 0x62)), 'far_move_frame')

_row = next(row for row in ROUTINES if row[1] == 'runtime/near_heap_growth.asm'
            and row[3] <= 0x6553b and 0x65563 <= row[3] + row[4])
_relocs = {0x6553b + site - _row[3]: target for site, target in
           ((2, 0x9449a), (0xb, 0x9449b), (0x14, 0x9449a))}
_split_assembly_c_slices(_row[0], ((0x6553b - _row[3], 0x65563 - _row[3]),),
                         'growth_dispatch', _relocs)

# The shared-frame page preparation is supplied by C through the selector load.
_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_break.asm'
            and row[3] <= 0x6b0a1 and 0x6b0d0 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((0x6b0a1 - _row[3], 0x6b0d0 - _row[3]),),
                         'resize_pages', {0x6b0b8 - _row[3]: 0x9449a,
                                          0x6b0c3 - _row[3]: 0x9449b})

_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_break.asm'
            and row[3] <= 0x6b0d2 and 0x6b0e0 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((0x6b0d2 - _row[3], 0x6b0e0 - _row[3]),),
                         'resize_publish', {0x6b0d6 - _row[3]: 0x9446c,
                                             0x6b0dc - _row[3]: 0x9446c})

_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_break.asm'
            and row[3] <= 0x6b08f and 0x6b09f <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((0x6b08f - _row[3], 0x6b09f - _row[3]),),
                         'resize_error')

_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
            and row[3] <= 0x62be9 and 0x62bf9 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], (
    (0x62be9 - _row[3], 0x62bed - _row[3]),
    (0x62bf3 - _row[3], 0x62bf4 - _row[3]),
    (0x62bf7 - _row[3], 0x62bf9 - _row[3]),
), 'write_cursor')

_row = next(row for row in ROUTINES if row[0] == 'check_stack_space')
_split_assembly_c_slices(_row[0], ((6, 14), (0x14, 0x1b)), 'stack_bounds',
                         {0xa: 0x9447c, 0x17: 0x96c50})

_split_assembly_c_slices('report_stack_overflow', ((0, 15),), 'overflow_report', {1: 0x96c52})

for _start, _end in ((0x614db, 0x614e2), (0x6151a, 0x6151d), (0x6153f, 0x61548)):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_file_open.asm'
                and row[3] <= _start and _end <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),), 'handle_mode')

for _start, _end, _source in (
    (0x71daf, 0x71dc4, 'runtime/graphics_draw_line.asm'),
    (0x70fe5, 0x70ff1, 'runtime/graphics_text_rows.asm'),
    (0x70ff1, 0x70fff, 'runtime/graphics_text_rows.asm'),
    (0x6e9f8, 0x6ea04, 'runtime/graphics_text_output.asm'),
):
    _row = next(row for row in ROUTINES if row[1] == _source
                and row[3] <= _start and _end <= row[3] + row[4])
    _refs = {site: target for site, target in _row[5].items()
             if _start <= _row[3] + site and _row[3] + site + 4 <= _end}
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),),
                             'additional_context', _refs)

for _start, _end in ((0x62aa3, 0x62aa8), (0x62aad, 0x62aaf), (0x62ab1, 0x62ac0),
                     (0x62ac5, 0x62ac7), (0x62ac9, 0x62ace)):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                and row[3] <= _start and _end <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),), 'write_mode_check')

for _start, _end in ((0x61603, 0x61608), (0x6160e, 0x61610), (0x61626, 0x61628), (0x6162a, 0x6162f)):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_read_free.asm'
                and row[3] <= _start and _end <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),), 'read_mode_check')

# Native C implements these individual operations in double_to_float.
_split_assembly_c_slices('double_to_float',
    ((1, 7), (0x11, 0x16), (0x1b, 0x21), (0x23, 0x29)), 'narrowing')

_narrow_row = next(row for row in ROUTINES if row[1] == 'runtime/software_float_arithmetic.asm'
                   and row[3] <= 0x73cf5 and 0x73d10 <= row[3] + row[4])
_split_assembly_c_slices(_narrow_row[0],
    tuple((0x73cca + lo - _narrow_row[3], 0x73cca + hi - _narrow_row[3])
          for lo, hi in ((0x2b, 0x31), (0x39, 0x3b), (0x3b, 0x3d),
                         (0x3f, 0x44), (0x44, 0x46))), 'narrow_fields')

# Watcom saves and restores EBX in the narrowing helper.
for _start, _end in ((0x73cca, 0x73ccb), (0x73cd5, 0x73cd7),
                     (0x73cfb, 0x73cfd), (0x73d07, 0x73d09)):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/software_float_arithmetic.asm'
                and row[3] <= _start and _end <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),), 'save_ebx')

_split_assembly_c_slices('floor_extended_to_int32',
                         ((0, 1), (4, 5), (0x27, 0x2c), (0x35, 0x36),
                          (0x41, 0x42), (0x4b, 0x4d), (0x4d, 0x50)), 'floor_model')

_split_assembly_c_slices('classify_x87', ((0x7a, 0x7e),), 'explicit_bit')
_split_assembly_c_slices('round_single_significand_0', ((0x23, 0x2e),), 'overflow_store')
_split_assembly_c_slices('round_single_significand_0_overflow_store_retained_0',
                         ((4, 12), (0x1a, 0x21)), 'round_model')
_split_assembly_c_slices('pack_single', ((5, 13),), 'round_mask_setup')
_single_row = next(row for row in ROUTINES if row[1] == 'runtime/fpu_pack_real.asm'
                   and row[3] <= 0x69c79 and 0x69c85 <= row[3] + row[4])
_split_assembly_c_slices(_single_row[0],
    ((0x69c79 - _single_row[3], 0x69c7e - _single_row[3]),
     (0x69c80 - _single_row[3], 0x69c85 - _single_row[3])), 'single_model')
_split_assembly_c_slices('pack_double',
    ((0x0c, 0x11), (0x1c, 0x21), (0x26, 0x2b), (0x3b, 0x40),
     (0x63, 0x68), (0x6a, 0x6e), (0xb1, 0xb6)), 'double_model')
_split_assembly_c_slices('round_to_integer',
    ((0x39, 0x3b), (0x4b, 0x4d), (0x7e, 0x80), (0x90, 0x96), (0x96, 0x99),
     (0xa9, 0xac), (0xe3, 0xe6), (0x117, 0x11e)), 'round_integer_model')
_split_assembly_c_slices('pack_unsigned_integer',
                         ((0x2c, 0x2f), (0x58, 0x5a), (0x5d, 0x62)), 'integer_model')

_split_assembly_c_slices('round_double_significand_retained_0', ((4, 11), (0x14, 0x1a)), 'double_model')

_split_assembly_c_slices('arctangent', ((0x29, 0x3c),), 'clear_extended')

_split_assembly_c_slices('square_root_extended', ((0x1f, 0x36),), 'indefinite')

_split_assembly_c_slices('square_root_extended_indefinite_retained_0', ((5, 9), (9, 12), (12, 14)), 'extended_fields')

from extended_field_placements import LOAD_GROUPS, FIELD_SIZES
for _raw, _fields in LOAD_GROUPS:
    _start = _raw - 0x25600
    _lengths = [FIELD_SIZES[field] for field in _fields]
    _row = next((row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                and row[3] <= _start and _start + sum(_lengths) <= row[3] + row[4]), None)
    if _row is None:
        raise ValueError(f'No assembly owner for extended fields at {_raw:#x}')
    _cuts = []
    _pos = _start - _row[3]
    for _length in _lengths:
        _cuts.append((_pos, _pos + _length))
        _pos += _length
    _split_assembly_c_slices(_row[0], _cuts, 'field_reads')

_write_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                  and row[3] <= 0x62b55 and 0x62b67 <= row[3] + row[4])
_split_assembly_c_slices(_write_row[0],
                         ((0x62b55 - _write_row[3], 0x62b67 - _write_row[3]),), 'buffer_size')
_write_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                  and row[3] <= 0x62b67 and 0x62b70 <= row[3] + row[4])
_split_assembly_c_slices(_write_row[0],
    tuple((0x62b67 + lo - _write_row[3], 0x62b67 + hi - _write_row[3])
          for lo, hi in ((0, 3), (3, 5), (5, 7), (7, 9))), 'buffer_setup')

# Translate LF and insert CR using the compiled text-write helpers.
for _start, _end in ((0x62b90, 0x62b93), (0x62b98, 0x62b9d)):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                and row[3] <= _start and _end <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _end - _row[3]),), 'crlf')

# Reuse the descriptor writer's verified errno call on each partial write.
for _start in (0x62b30, 0x62bc1, 0x62c4d):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                and row[3] <= _start and _start + 10 <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _start + 10 - _row[3]),), 'partial_error')

# The ordinary byte store is compiled separately from the cursor increment.
_row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
            and row[3] <= 0x62bf0 and 0x62bf3 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((0x62bf0 - _row[3], 0x62bf3 - _row[3]),), 'byte_store')

# The same signed-result tests guard the seek and write error paths.
for _start in (0x62af3, 0x62b23, 0x62bb5, 0x62c0f, 0x62c41):
    _row = next(row for row in ROUTINES if row[1] == 'runtime/dos_write_and_convert.asm'
                and row[3] <= _start and _start + 2 <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _start + 2 - _row[3]),), 'result_test')

# Compiler-generated indexed loads replace the three fields in each handler.
from verify_c_leaf import _X87_SLOT_SITES
for _site, _high, _exp in _X87_SLOT_SITES:
    for _offset, _size in ((0, 4), (_high, 4), (_exp, 5)):
        _start = _site + _offset - 0x25600
        _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                    and row[3] <= _start and _start + _size <= row[3] + row[4])
        _split_assembly_c_slices(_row[0], ((_start - _row[3], _start + _size - _row[3]),), 'slot_field')

for _offset, _size in ((0, 4), (8, 4), (16, 5)):
    _start = 0x8e081 + _offset - 0x25600
    _row = next(row for row in ROUTINES if row[1] == 'runtime/fpu_register.asm'
                and row[3] <= _start and _start + _size <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_start - _row[3], _start + _size - _row[3]),), 'source_field')
    if _row[0] == 'fld_sti':
        # The retained prologue remains the dispatch entry.
        _retained = 'fld_sti_source_field_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = ('fld_sti', *ROUTINES[_index][1:])
        GROUP_SLICES['fld_sti'] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES['fld_sti'] = DATA_POINTER_SITES.pop(_retained)


from verify_c_leaf import _X87_STORE_SITES
for _site, _kind in _X87_STORE_SITES:
    for _offset, _size in ((0, 4), (8, 4), (17, 5)):
        _start = _site + _offset - 0x25600
        _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                    and row[3] <= _start and _start + _size <= row[3] + row[4])
        _name = _row[0]
        _split_assembly_c_slices(_name, ((_start - _row[3], _start + _size - _row[3]),), 'slot_store')
        if _name == 'fld_m80real':
            _retained = 'fld_m80real_slot_store_retained_0'
            _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
            ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
            GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
            DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import _X87_INDIRECT_FIELDS
_row = next(row for row in ROUTINES if row[0] == 'fxch_sti')
_cuts = sorted((0x8e0a8 + offset - 0x25600 - _row[3],
               0x8e0a8 + offset + length - 0x25600 - _row[3])
              for _, _, offset, length, _ in _X87_INDIRECT_FIELDS)
_split_assembly_c_slices('fxch_sti', _cuts, 'indirect')
_retained = 'fxch_sti_indirect_retained_0'
_index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
ROUTINES[_index] = ('fxch_sti', *ROUTINES[_index][1:])
GROUP_SLICES['fxch_sti'] = GROUP_SLICES.pop(_retained)
DATA_POINTER_SITES['fxch_sti'] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import X87_ADDRESS_PLACEMENTS
SPLIT_ENTRY_POINTS = {}
_address_cuts = {}
for _raw, _, _ in X87_ADDRESS_PLACEMENTS:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                and row[3] <= _start and _start + 4 <= row[3] + row[4])
    _address_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + 4 - _row[3]))
for _name, _cuts in _address_cuts.items():
    _row = next(row for row in ROUTINES if row[0] == _name)
    SPLIT_ENTRY_POINTS.setdefault(_name, _row[3])
    _split_assembly_c_slices(_name, sorted(_cuts), 'slot_address')
    if min(start for start, _ in _cuts) == 0:
        continue
    _retained = f'{_name}_slot_address_retained_0'
    _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
    ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
    GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
    DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import X87_TEMP_ADDRESS_SITES
for _raw in X87_TEMP_ADDRESS_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                and row[3] <= _start and _start + 3 <= row[3] + row[4])
    _name = _row[0]
    _split_assembly_c_slices(_name, ((_start - _row[3], _start + 3 - _row[3]),), 'temporary_address')
    if _start > _row[3]:
        _retained = f'{_name}_temporary_address_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

_row = next(row for row in ROUTINES if row[0] == 'extend_double')
_split_assembly_c_slices('extend_double', tuple(
    (start - 0x25600 - _row[3], start + size - 0x25600 - _row[3])
    for start, size in ((0x8f248, 5), (0x8f252, 4))), 'extended_store')
_retained = 'extend_double_extended_store_retained_0'
_index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
ROUTINES[_index] = ('extend_double', *ROUTINES[_index][1:])
GROUP_SLICES['extend_double'] = GROUP_SLICES.pop(_retained)
DATA_POINTER_SITES['extend_double'] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import WORD_OP_SITES
_word_cuts = {}
for _raw, _ in WORD_OP_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith(('runtime/fpu_', 'runtime/software_float'))
                and row[3] <= _start and _start + 2 <= row[3] + row[4])
    _word_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + 2 - _row[3]))
for _name, _cuts in _word_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'word_op')
    _retained = f'{_name}_word_op_retained_0'
    _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
    ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
    GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
    DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import EXPONENT_BIAS_SITES
for _raw, _ in EXPONENT_BIAS_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                and row[3] <= _start and _start + 5 <= row[3] + row[4])
    _name = _row[0]
    _split_assembly_c_slices(_name, ((_start - _row[3], _start + 5 - _row[3]),), 'exponent_bias')
    if _start > _row[3]:
        _retained = f'{_name}_exponent_bias_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import EXTENDED_SIGN_SITES
_sign_cuts = {}
for _raw, _ in EXTENDED_SIGN_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith('runtime/fpu_')
                and row[3] <= _start and _start + 4 <= row[3] + row[4])
    _sign_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + 4 - _row[3]))
for _name, _cuts in _sign_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'extended_sign')
    _retained = f'{_name}_extended_sign_retained_0'
    _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
    ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
    GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
    DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import EXTENDED_BIT_SITES
_bit_cuts = {}
for _raw, _length in EXTENDED_BIT_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith(('runtime/fpu_', 'runtime/software_float'))
                and row[3] <= _start and _start + _length <= row[3] + row[4])
    _bit_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + _length - _row[3]))
for _name, _cuts in _bit_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'extended_bits')
    if min(start for start, _ in _cuts) > 0:
        _retained = f'{_name}_extended_bits_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import FP_IMMEDIATE_SITES
_immediate_cuts = {}
for _raw, _length in FP_IMMEDIATE_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith(('runtime/fpu_', 'runtime/software_float'))
                and row[3] <= _start and _start + _length <= row[3] + row[4])
    _immediate_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + _length - _row[3]))
for _name, _cuts in _immediate_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'fp_immediate')
    if min(start for start, _ in _cuts) > 0:
        _retained = f'{_name}_fp_immediate_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import MORE_FIELD_SITES
_more_field_cuts = {}
for _raw, _length in MORE_FIELD_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith(('runtime/fpu_', 'runtime/software_float'))
                and row[3] <= _start and _start + _length <= row[3] + row[4])
    _more_field_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + _length - _row[3]))
for _name, _cuts in _more_field_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'more_fields')
    if min(start for start, _ in _cuts) > 0:
        _retained = f'{_name}_more_fields_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import EXTENDED_STORE_SITES
_extended_store_cuts = {}
for _raw, _length in EXTENDED_STORE_SITES:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1].startswith(('runtime/fpu_', 'runtime/software_float'))
                and row[3] <= _start and _start + _length <= row[3] + row[4])
    _extended_store_cuts.setdefault(_row[0], []).append((_start - _row[3], _start + _length - _row[3]))
for _name, _cuts in _extended_store_cuts.items():
    _split_assembly_c_slices(_name, sorted(_cuts), 'extended_store')
    if min(start for start, _ in _cuts) > 0:
        _retained = f'{_name}_extended_store_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

from verify_c_leaf import COORDINATE_READS
for _raw, _, _ in COORDINATE_READS:
    _start = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[1] == 'runtime/graphics_line_clip.asm'
                and row[3] <= _start and _start + 3 <= row[3] + row[4])
    _name = _row[0]
    _split_assembly_c_slices(_name, ((_start - _row[3], _start + 3 - _row[3]),), 'coordinate_read')
    if _start > _row[3]:
        _retained = f'{_name}_coordinate_read_retained_0'
        _index = next(i for i, row in enumerate(ROUTINES) if row[0] == _retained)
        ROUTINES[_index] = (_name, *ROUTINES[_index][1:])
        GROUP_SLICES[_name] = GROUP_SLICES.pop(_retained)
        DATA_POINTER_SITES[_name] = DATA_POINTER_SITES.pop(_retained)

_split_assembly_c_slices('probe_fpu', ((0x29, 0x3e),), 'type_update',
                         {0x2b: 0x94498, 0x34: 0x941a8, 0x3a: 0x941a9})
_split_assembly_c_slices('probe_fpu_type_update_retained_0', ((0xb, 0x11),),
                         'presence_store', {0xd: 0x941a9})
_split_assembly_c_slices('probe_fpu_type_update_retained_0_presence_store_retained_0',
                         ((1, 7),), 'type_load', {3: 0x941a8})
_split_assembly_c_slices('probe_fpu_type_update_retained_0_presence_store_retained_0_type_load_retained_suffix',
                         ((0, 2),), 'type_test')
_split_assembly_c_slices('probe_fpu_type_update_retained_0_presence_store_retained_suffix',
                         ((0xb, 0x18),), 'type_select')

from verify_c_leaf import _X87_EXTRA_ADDRESSES
for _raw, _ in _X87_EXTRA_ADDRESSES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 4 - _row[3]),), f'slot_address_{_raw:x}')

_row = next(row for row in ROUTINES if row[3] <= 0x697a5 and 0x697aa <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((0x697a5 - _row[3], 0x697aa - _row[3]),), 'unordered_result')

from verify_c_leaf import _EXTENDED_COMPARE_FIELDS
for _symbol, _raw, *_ in _EXTENDED_COMPARE_FIELDS:
    _address = _raw - 0x25600
    _size = __import__('verify_c_leaf').LEAVES[_symbol][1]
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + _size - _row[3]),),
                             f'compare_field_{_raw:x}')

from verify_c_leaf import _EXTENDED_COMPARE_EQUALITIES
for _symbol, _raw, _, _lo, _hi, _ in _EXTENDED_COMPARE_EQUALITIES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _hi - _lo <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + _hi - _lo - _row[3]),),
                             f'compare_equal_{_raw:x}')

from verify_c_leaf import _EXTENDED_HIGH_BIT_SITES
for _raw in _EXTENDED_HIGH_BIT_SITES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 5 - _row[3]),),
                             f'high_bit_{_raw:x}')

_address = 0x8f1ec - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
if _address == _row[3]:
    SPLIT_ENTRY_POINTS[_row[0]] = _address
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 5 - _row[3]),),
                         'binary64_exponent_limit')

for _raw, _size in ((0x8698c, 5), (0x86a69, 6), (0x86b4b, 5), (0x86d02, 6),
                    (0x8f192, 1), (0x8f1a2, 1), (0x8f1a3, 1), (0x8f1ab, 1), (0x8f1d5, 3)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _label = 'integer_frame' if _raw >= 0x8f192 else 'open_frame'
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + _size - _row[3]),),
                             f'{_label}_{_raw:x}')

for _raw in (0x8f39e, 0x8f39f, 0x8f3e0, 0x8f3e1, 0x8f3e2):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 1 <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 1 - _row[3]),),
                             f'single_frame_{_raw:x}')

# The signed floor conversion reads the high exponent byte into BH.
_address = 0x8f0d4 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
if _address == _row[3]:
    SPLIT_ENTRY_POINTS[_row[0]] = _address
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 3 - _row[3]),), 'sign_byte')

# Width limits and sign extraction in integer packing.
for _raw, _size in ((0x8f124, 2), (0x8f129, 2), (0x8f12b, 3)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + _size - _row[3]),),
                             f'integer_limit_{_raw:x}')

from verify_c_leaf import PRESENTATION_EXTENTS
for _symbol, _raw, _public in PRESENTATION_EXTENTS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    if _address == _row[3]:
        SPLIT_ENTRY_POINTS[_row[0]] = _address
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 3 - _row[3]),),
                             f'presentation_extent_{_raw:x}')

from verify_c_leaf import RENDER_NATIVE_SLICES
for _symbol, _raw, _public, _lo, _hi, _size, _object in RENDER_NATIVE_SLICES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _hi - _lo <= row[3] + row[4])
    # Preserve the entry even when the first replacement lies inside the routine.
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _relocations = {}
    if _public == 'select_crtc_bank_' and _lo in (2, 20):
        _field = _address - _row[3] + (2 if _lo == 2 else 1)
        _relocations[_field] = 0x309249
    elif _public in ('action_in_ebx_', 'action_in_esi_'):
        _relocations[_address - _row[3] + 3] = 0x96c9f
    elif _public in ('drawing_is_replace_', 'pattern_is_opaque_'):
        _relocations[_address - _row[3] + 2] = 0x96c9f if _public == 'drawing_is_replace_' else 0x96c95
    elif _public == 'read_graphics_bank_':
        _relocations[_address - _row[3] + 1] = 0x309249
    elif _public in ('read_bank_shift_', 'bank_shift_is_sixteen_'):
        _relocations[_address - _row[3] + 2] = 0x309248
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + _hi - _lo - _row[3]),),
                             f'render_native_{_raw:x}', _relocations)

# The text-row frame supplies the BIOS page address adjustment and load.
_address = 0x94f09 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 7 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 7 - _row[3]),),
                         'text_page_address')

# The line renderer's opcode writes are emitted by the C helper.
_address = 0x99017 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 12 <= row[3] + row[4])
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 12 - _row[3]),),
                         'line_opcodes')

for _raw in (0x99026, 0x990c6, 0x9912d):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 3 - _row[3]),),
                             f'line_byte_{_raw:x}')

for _raw in (0x990aa, 0x990c9):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 8 <= row[3] + row[4])
    _split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 8 - _row[3]),),
                             f'line_prefix_{_raw:x}')

# The five capture flush paths share the cursor reset and result comparison.
_flush_steps = {}
for _raw in (0x71d1d, 0x71d63, 0x71d95, 0x71de1, 0x71e3b):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 7 <= row[3] + row[4])
    _flush_steps.setdefault(_row[0], []).append((_address - _row[3], _address + 7 - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _flush_steps.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'flush_complete')


# The loop branches to the comparison after the initial index increment.
_address = 0x71dee - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 7 <= row[3] + row[4])
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 7 - _row[3]),),
                         'vga_palette_next')


# The VGA palette index setup precedes the component reader.
_address = 0x71daa - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 10 <= row[3] + row[4])
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 10 - _row[3]),),
                         'vga_palette_start')


# The VGA palette reader supplies the port input and the PCX byte store.
_address = 0x71db6 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 16 <= row[3] + row[4])
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_address - _row[3], _address + 16 - _row[3]),),
                         'vga_palette', {_address - _row[3] + 12: 0x25da5f})


# Reuse the verified C cursor steps in the two graphics renderers.
_cursor_steps = {}
for _raw in (630031, 630173, 631740, 631770, 631843, 631884):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 6 <= row[3] + row[4])
    _cursor_steps.setdefault(_row[0], []).append((_address - _row[3], _address + 6 - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _cursor_steps.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'cursor_steps')



# Full PCX buffer writes use the same C call sequence.
_write_steps = {}
for _raw in (0x71d0a, 0x71d50, 0x71d82, 0x71dce, 0x71e28):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 19 <= row[3] + row[4])
    _start = _address - _row[3]
    _entry = _write_steps.setdefault(_row[0], ([], {}))
    _entry[0].append((_start, _start + 19))
    _entry[1][_start + 6] = 0x25da60
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, (_slices, _relocs) in _write_steps.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'full_write', _relocs)


# Planar capture reads use the same C call on both paths.
_pixel_reads = {}
for _raw in (0x71bde, 0x71c43):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 9 <= row[3] + row[4])
    _pixel_reads.setdefault(_row[0], []).append((_address - _row[3], _address + 9 - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _pixel_reads.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'pixel_read')


# Planar page width loads and shifts have intervening register updates.
_planar_counts = {}
for _raw, _size, _reloc in (
        (0x70cbd, 6, True), (0x70cc7, 5, False),
        (0x70d21, 6, True), (0x70d28, 5, False),
        (0x70d82, 6, True), (0x70d8b, 5, False),
        (0x70de5, 6, True), (0x70dee, 5, False)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    _entry = _planar_counts.setdefault(_row[0], ([], {}))
    _entry[0].append((_start, _start + _size))
    if _reloc:
        _entry[1][_start + 2] = 0x307e90
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, (_slices, _relocs) in _planar_counts.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'planar_count', _relocs)


# Four planar page paths share the C-generated pixel packing sequence.
_planar_packs = {}
for _raw in (0x70cce, 0x70d2f, 0x70d92, 0x70df5):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 14 <= row[3] + row[4])
    _planar_packs.setdefault(_row[0], []).append((_address - _row[3], _address + 14 - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _planar_packs.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'planar_pack')


# The planar packing loops share C-generated register updates.
_planar_steps = {}
for _size, _raws in (
        (3, (462068, 462165, 462264, 462363)),
        (3, (462074, 462171, 462270, 462369)),
        (3, (462088, 462185, 462284, 462383)),
        (3, (462071, 462168, 462267, 462366)),
        (1, (462094, 462191, 462290, 462389)),
        (3, (462046, 462143, 462242, 462341)),
        (3, (462049, 462146, 462245, 462344)),
):
    for _raw in _raws:
        _address = _raw - 0x25600
        _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
        _planar_steps.setdefault(_row[0], []).append((_address - _row[3], _address + _size - _row[3]))
        SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _planar_steps.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'planar_step')


# Interleaved planar byte loads and destination stores.
_planar_parts = {}
for _base in (0x70ce8, 0x70d49, 0x70dac, 0x70e0f):
    for _offset, _size in (
            (0, 3),
            (3, 3),
            (6, 3),
            (9, 3),
            (21, 2),
            (23, 3),
            (26, 3),
            (29, 3),
            (35, 3),
            (39, 3),
    ):
        _address = _base + _offset - 0x25600
        _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
        _planar_parts.setdefault(_row[0], []).append((_address - _row[3], _address + _size - _row[3]))
        SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _planar_parts.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'planar_part')


# Presentation row loads and subsequent pointer arithmetic.
_present_rows = {}
for _raw, _size, _pointers in (
        *((raw, 14, {3: 0x306bb0, 10: 0x26afe0}) for raw in (0x69918, 0x69964, 0x69a1d, 0x69a8e)),
        *((raw, 6, {}) for raw in (0x6992e, 0x6997a, 0x699d6, 0x69a33))):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    _entry = _present_rows.setdefault(_row[0], ([], {}))
    _entry[0].append((_start, _start + _size))
    _entry[1].update({_start + k: v for k, v in _pointers.items()})
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, (_slices, _relocs) in _present_rows.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'row_copy', _relocs)


_address = 0x699c0 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 14 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 14),), 'row_load_b',
                         {_start + 3: 0x306bb0, _start + 10: 0x26afe0})


# Byte and dword count instructions in the presentation copy paths.
_copy_parts = {}
for _raw in (432436, 432512, 432604, 432697, 432811, 432883, 433155, 433304, 432442, 432518, 432610, 432703, 432817, 432889, 433161, 433310):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    _copy_parts.setdefault(_row[0], []).append((_address - _row[3], _address + 3 - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _copy_parts.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'copy_parts')


_queue_offsets = {}
for _raw, _size in ((0x70b55, 10), (0x70f65, 10), (0x71011, 10), (0x71034, 7)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _queue_offsets.setdefault(_row[0], []).append((_address - _row[3], _address + _size - _row[3]))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _queue_offsets.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'queue_offset')


# Indexed presentation queue flag loads.
_flag_slices = {}
for _raw in (0x70b5f, 0x70b74, 0x70f6f, 0x70f80, 0x7101b):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 9 <= row[3] + row[4])
    _start = _address - _row[3]
    _entry = _flag_slices.setdefault(_row[0], ([], {}))
    _entry[0].append((_start, _start + 9))
    _entry[1][_start + 2] = 0x211763
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, (_slices, _relocs) in _flag_slices.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'queue_flag', _relocs)


# Widened presentation queue bytes.
_byte_slices = {}
for _raw in (0x70b68, 0x70b83, 0x70f78, 0x70f89, 0x71024):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 6 <= row[3] + row[4])
    _start = _address - _row[3]
    _byte_slices.setdefault(_row[0], []).append((_start, _start + 6))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _byte_slices.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'queue_byte')

# Presentation row timer interval tests.
_tick_slices = {}
for _raw in (0x69905, 0x69951, 0x699ad, 0x69a0a, 0x69a7b):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
    _start = _address - _row[3]
    _tick_slices.setdefault(_row[0], []).append((_start, _start + 4))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _tick_slices.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'row_tick')

# Exclusive presentation row limits.
_limit_slices = {}
for _raw in (0x698fe, 0x69a03, 0x69a70):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    _start = _address - _row[3]
    _limit_slices.setdefault(_row[0], []).append((_start, _start + 3))
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
for _symbol, _slices in _limit_slices.items():
    _split_assembly_c_slices(_symbol, tuple(sorted(_slices)), 'row_limit')

# Packed-pixel alignment.
_row = next(row for row in ROUTINES if row[3] <= 0x976eb - 0x25600 < row[3] + row[4])
_start = 0x976eb - 0x25600 - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3), (_start + 5, _start + 6)), 'pixel_alignment')

# Inclusive text window height.
_row = next(row for row in ROUTINES if row[3] <= 0x94be8 - 0x25600 < row[3] + row[4])
_start = 0x94be8 - 0x25600 - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 15),), 'text_scroll_count',
                         {_start + 3: 0x309240, _start + 10: 0x309244})

# VGA plane masks and capture byte widening.
for _raw, _size, _label in ((0x70cb4, 5, 'plane_mask'), (0x70d14, 5, 'plane_mask'),
                           (0x70d75, 5, 'plane_mask'), (0x70dd8, 5, 'plane_mask'),
                           (0x71cc9, 6, 'capture_byte')):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), _label + '_' + format(_raw, 'x'))

# Video ROM search cursor and remaining-length updates.
for _raw, _size, _label in ((0x985f6, 2, 'cursor'), (0x985fc, 15, 'advance'), (0x98684, 17, 'second')):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'rom_scan_' + _label)

# Video adapter result codes.
for _raw in (0x985ec, 0x98676, 0x986d0, 0x987e8):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'adapter_result_' + format(_raw, 'x'))

# DOS text-write chunk cursor reset.
for _raw in (0x881d5, 0x8821b):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 8 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 8),), 'write_reset_' + format(_raw, 'x'))

# DOS text-write source cursor saved by the compiled loop.
_address = 0x881ed - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'write_source_cursor')

# DOS text-write flush arguments.
_address = 0x881fb - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 7 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 7),), 'write_chunk_prepare')

# DOS text-write tail arguments.
_address = 0x8822c - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 8 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 8),), 'write_tail_prepare')

# Reuse the same argument setup when flushing after a carriage return.
_address = 0x881a1 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 7 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 7),), 'write_cr_chunk_prepare')

# DOS text-write copy cursor loads.
_address = 0x881dd - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 12 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 12),), 'write_copy_prepare')

# Insert a carriage return in the text output buffer.
for _raw, _size in ((0x88195, 3),):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'write_insert_cr_' + format(_raw, 'x'))

# DOS text-write frame slot initialization.
for _raw, _size in ((0x88172, 6), (0x88178, 3), (0x8817e, 3)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'write_slots_' + format(_raw, 'x'))

# Reuse matching text-write frame loads in the other paths.
for _raw in (0x880d4, 0x8810d, 0x88181):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'write_frame_load_' + format(_raw, 'x'))

# DOS text-read chunk frame updates.
for _raw, _size in ((0x86cdd, 14), (0x86ced, 4)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'read_chunk_slots_' + format(_raw, 'x'))

# DOS text-read chunk preparation.
_address = 0x86c93 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 17 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 17),), 'read_chunk_prepare')

# DOS read argument and result slots.
for _raw, _size in ((0x86c65, 11), (0x86c7a, 8)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'read_slots_' + format(_raw, 'x'))

# Reuse DOS read handle and result moves in the binary path.
for _raw, _size in ((0x86c35, 3), (0x86c42, 2)):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _size),), 'read_binary_' + format(_raw, 'x'))

# Reuse the allocator's C field accessors in the free-list path.
for _raw in (0x8a6be,):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'free_heap_field_' + format(_raw, 'x'))

# Descriptor mode frame setup.
_address = 0x86c08 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 6 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 6),), 'read_mode_frame')

# The binary partial-write result is saved by C.
_address = 0x8813a - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'partial_write_count')

# Preserve the surrounding binary-write instructions.
_address = 0x8811e - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'binary_write_result')

# The two text-write chunk results are compiled from C.
for _raw in (0x881b0, 0x8820a):
    for _lo, _hi in ((2, 5),):
        _address = _raw - 0x25600 + _lo
        _row = next(row for row in ROUTINES if row[3] <= _address and _address + _hi - _lo <= row[3] + row[4])
        _start = _address - _row[3]
        SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
        _split_assembly_c_slices(_row[0], ((_start, _start + _hi - _lo),), 'text_result_' + format(_raw, 'x'))

_address = 0x86cfe - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 4),), 'read_return_count')

_address = 0x86c44 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 4),), 'read_binary_count')

_address = 0x9012f - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'sqrt_special_exponent')



# The generated row-copy prologue saves ESI, EDI and ES.
_address = 0x98f88 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'graphics_row_register_saves')


# Native binary64 exponent assignments.
for _raw in (0x8f1fa, 0x8f22f):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 4),), 'extended_exponent_' + format(_raw, 'x'))

from verify_c_leaf import FP_WORD_SITES
for _symbol, _raw, _object in FP_WORD_SITES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 4),), 'fp_word_' + format(_raw, 'x'))

from verify_c_leaf import FP_CONSTANT_SITES
for _symbol, _raw in FP_CONSTANT_SITES:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'fp_constant_' + format(_raw, 'x'))

# Merge the selected x87 stack-top bits into the status word.
from x87_top_placements import RAW_OFFSETS as X87_TOP_OFFSETS
_top_groups = {}
for _raw in X87_TOP_OFFSETS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _top_groups.setdefault(_row[0], []).append((_address - _row[3], _address - _row[3] + 5))
for _name, _ranges in _top_groups.items():
    _row = next(row for row in ROUTINES if row[0] == _name)
    SPLIT_ENTRY_POINTS.setdefault(_name, _row[3])
    _split_assembly_c_slices(_name, tuple(sorted(_ranges)), 'x87_top')

from x87_top_placements import CLEAR_TAG_OFFSETS, SET_TAG_OFFSETS
for _raw in sorted(CLEAR_TAG_OFFSETS + SET_TAG_OFFSETS):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'x87_tag')

from x87_top_placements import TOP_TABLE_OFFSETS, CLEAR_TABLE_OFFSETS, EMPTY_TABLE_OFFSETS
for _raw in sorted(TOP_TABLE_OFFSETS + CLEAR_TABLE_OFFSETS + EMPTY_TABLE_OFFSETS):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 8 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _target = (0x67a52 if _raw in TOP_TABLE_OFFSETS else
               0x67a9e if _raw in CLEAR_TABLE_OFFSETS else 0x67aa6)
    _relocs = {_start + 4: _target} if _start + 4 in _row[5] else {}
    _split_assembly_c_slices(_row[0], ((_start, _start + 8),), 'x87_table', _relocs)

# DPMI region services load the same four stack words.
_split_assembly_c_slices('lock_memory_region', ((12, 28),), 'dpmi_words')
_split_assembly_c_slices('unlock_memory_region', ((12, 28),), 'dpmi_words')

# The text writer tests the signed length in SI.
_address = 0x93f25 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'length_test')

# The text writer tests its output-enable flag in DI.
_address = 0x93f97 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'output_enabled')

from x87_top_placements import STATUS_DX_OFFSETS
for _raw in sorted(STATUS_DX_OFFSETS):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'x87_status_dx')

from x87_top_placements import TOP_INDEX_OFFSETS
for _raw in TOP_INDEX_OFFSETS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 13 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 13),), 'x87_top_index')

from open_result_placements import OPEN_RESULT_OFFSETS
for _raw in OPEN_RESULT_OFFSETS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 6 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 6),), 'open_result_test')

from x87_top_placements import STATUS_STORE_DX_OFFSETS, TAG_MERGE_AX_OFFSETS
for _raw in sorted(STATUS_STORE_DX_OFFSETS + TAG_MERGE_AX_OFFSETS):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'x87_store_merge')

from fpu_word_compare_placements import SPECIAL_CX, BOUNDARY_DX
for _raw in sorted(SPECIAL_CX + BOUNDARY_DX):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 5),), 'fpu_word_compare')

_address = 0x8c6aa - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 14 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 14),), 'interrupt_register_save')

_address = 0x8c6df - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 17 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 17),), 'interrupt_register_load')

from planar_selector_placements import PLACEMENTS as PLANAR_SELECTORS
_selector_groups = {}
for _raw, _size, *_ in PLANAR_SELECTORS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _size <= row[3] + row[4])
    _selector_groups.setdefault(_row[0], []).append((_address - _row[3], _address - _row[3] + _size))
for _symbol, _slices in _selector_groups.items():
    _row = next(row for row in ROUTINES if row[0] == _symbol)
    SPLIT_ENTRY_POINTS.setdefault(_symbol, _row[3])
    _split_assembly_c_slices(_symbol, sorted(_slices), 'planar_selector')

from planar_step_placements import PLACEMENTS as PLANAR_STEP
# The length byte and the conditional branch remain in the assembly source.
_planar_source = 'runtime/graphics_planar_device.asm'
_planar_binary = 'graphics_planar_device.bin'
NON_ROUTINE_UNITS.append(('step_interleaved_down_fragment_length', _planar_source,
                          _planar_binary, 0x72209, 1, {}))
GROUP_SLICES['step_interleaved_down_fragment_length'] = (0xd3, 361)
ROUTINES.append(('step_interleaved_down', _planar_source, _planar_binary, 0x7220a, 17, {}))
GROUP_SLICES['step_interleaved_down'] = (0xd4, 361)
_split_assembly_c_slices('step_interleaved_down',
    tuple((raw - 0x9780a, raw - 0x9780a + hi - lo) for raw, lo, hi in PLANAR_STEP),
    'planar_step')

NON_ROUTINE_UNITS.append(('step_interleaved_up_fragment_length', _planar_source,
                          _planar_binary, 0x721f7, 1, {}))
GROUP_SLICES['step_interleaved_up_fragment_length'] = (0xc1, 361)
ROUTINES.append(('step_interleaved_up', _planar_source, _planar_binary, 0x721f8, 17, {}))
GROUP_SLICES['step_interleaved_up'] = (0xc2, 361)
_split_assembly_c_slices('step_interleaved_up', ((12, 16),), 'planar_step')

# Direct stack-relative limit comparison from the C read loop.
_address = 0x86cd7 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 4 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 4),), 'read_loop_limit')

_address = 0x86cb3 - 0x25600
_row = next(row for row in ROUTINES if row[3] <= _address and _address + 3 <= row[3] + row[4])
_start = _address - _row[3]
SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
_split_assembly_c_slices(_row[0], ((_start, _start + 3),), 'read_seek_handle')

# The signed packing flags are emitted by the C compiler.
SPLIT_ENTRY_POINTS.setdefault('pack_integer_with_sign_flag', 0x8f0ce - 0x25600)
_split_assembly_c_slices('pack_integer_with_sign_flag', ((1, 3),), 'signed_pack_flags')

# The DPMI timer vector number is supplied by the C constant helper.
for _raw in (0x8a3fe, 0x8a413, 0x8a4fa):
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 2 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 2),), f'timer_vector_number_{_raw:x}')

from graphics_port_placements import PORTS as GRAPHICS_PORTS
for _, _, _sites in GRAPHICS_PORTS:
    for _raw in _sites:
        _address = _raw - 0x25600
        _row = next(row for row in ROUTINES if row[3] <= _address and _address + 5 <= row[3] + row[4])
        _start = _address - _row[3]
        SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
        _split_assembly_c_slices(_row[0], ((_start, _start + 5),), f'graphics_port_{_raw:x}')

from planar_scan_setup_placements import placements as scan_setup_placements
for _raw, _, _lo, _hi in scan_setup_placements():
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + _hi - _lo <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + _hi - _lo),), f'scan_setup_{_raw:x}')

from planar_constant_placements import PLACEMENTS as PLANAR_CONSTANTS
for _raw, _ in PLANAR_CONSTANTS:
    _address = _raw - 0x25600
    _row = next(row for row in ROUTINES if row[3] <= _address and _address + 2 <= row[3] + row[4])
    _start = _address - _row[3]
    SPLIT_ENTRY_POINTS.setdefault(_row[0], _row[3])
    _split_assembly_c_slices(_row[0], ((_start, _start + 2),), f'planar_constant_{_raw:x}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('c_inventory', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.executable.read_bytes(), args.directory,
                    json.loads(args.c_inventory.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f"PASS: {result['routines']} assembly routines, {result['unique_code_bytes']} bytes, "
          f"{result['le_pointers']} LE pointers; no overlap with C inventory")
