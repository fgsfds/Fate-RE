"""Guard and select exact heading/title regions from a complete menu context."""
from hashlib import sha256
from bind_melee_group import bind_switch_group
from verify_c_leaf import parsed_leaf_object

PUBLIC = 'draw_menu_entries_'
SECTIONS = (('menu_entries_heading_',0x22,0x46,0x38ac6),
            ('menu_entries_title_',0x95,0x137,0x38b33))
GROUP_SIZE = 1384
CONTEXT_SHA256 = '8640fef317debee2d1e8799aaac1b7f4d599828c58793692837942f2cb05dd9f'
EXTERNALS = (None, '_presentation_height', '_presentation_width', 'rotatesprite_', '_options_entries', '_difficulty_entries', '_demo_entries', '_help_entries', '_confirm_entries', '_controller_entries', '_mouse_entries', '_mouse_button_entries', '_menu_row_height', '_audio_entries', '_limits_entries', '_help_extra_entries', '_key_confirm_entries', '_menu_first_row_y', '_editing_save_slot_name', '_menu_color_frame', 'draw_menu_text_', 'strlen_', '_small_text_character_widths', '_menu_plain_row_height', '_pause_entries', '_tilesizx', '_menu_on_caption', '_menu_off_caption')
FLAT_GROUPS = [2]
DATA = {'_presentation_height': 2653836, '_presentation_width': 2653840, '_options_entries': 1523728, '_difficulty_entries': 1525200, '_demo_entries': 1525084, '_help_entries': 1525100, '_confirm_entries': 1523688, '_controller_entries': 1523920, '_mouse_entries': 1525180, '_mouse_button_entries': 1525168, '_audio_entries': 1525224, '_limits_entries': 1525256, '_help_extra_entries': 1525120, '_key_confirm_entries': 1524192, '_editing_save_slot_name': 78158, '_menu_color_frame': 77284, '_small_text_character_widths': 77300, '_pause_entries': 1523752, '_tilesizx': 2039840, '_menu_first_row_y': 77276, '_menu_row_height': 77312, '_menu_plain_row_height': 77324, '_menu_on_caption': 3311, '_menu_off_caption': 3315}
FUNCTIONS = {'draw_menu_text_': 231123, 'rotatesprite_': 356737, 'strlen_': 394113, 'small_text_return_': 231117}
FIXUPS = [
    [1, 0, 4, 9, False, [1, 2], [0, 1], 0, None, 713],
    [1, 4, 4, 9, False, [1, 2], [0, 1], 0, None, 1221],
    [1, 8, 4, 9, False, [1, 2], [0, 1], 0, None, 979],
    [1, 12, 4, 9, False, [1, 2], [0, 1], 0, None, 845],
    [1, 16, 4, 9, False, [1, 2], [0, 1], 0, None, 845],
    [1, 20, 4, 9, False, [1, 2], [0, 1], 0, None, 904],
    [1, 24, 4, 9, False, [1, 2], [0, 1], 0, None, 920],
    [1, 80, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 87, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 127, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 156, 4, 9, False, [1, 2], [2, 4], 0, '_options_entries', 0],
    [1, 174, 4, 9, False, [1, 2], [2, 5], 0, '_difficulty_entries', 0],
    [1, 189, 4, 9, False, [1, 2], [2, 6], 0, '_demo_entries', 0],
    [1, 204, 4, 9, False, [1, 2], [2, 7], 0, '_help_entries', 0],
    [1, 219, 4, 9, False, [1, 2], [2, 8], 0, '_confirm_entries', 0],
    [1, 234, 4, 9, False, [1, 2], [2, 9], 0, '_controller_entries', 0],
    [1, 242, 4, 9, False, [1, 2], [2, 10], 0, '_mouse_entries', 0],
    [1, 250, 4, 9, False, [1, 2], [2, 11], 0, '_mouse_button_entries', 0],
    [1, 263, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 271, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 307, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 349, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 366, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 414, 4, 9, False, [1, 2], [2, 13], 0, '_audio_entries', 0],
    [1, 422, 4, 9, False, [1, 2], [2, 14], 0, '_limits_entries', 0],
    [1, 437, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 446, 4, 9, False, [1, 2], [2, 15], 0, '_help_extra_entries', 0],
    [1, 454, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 486, 4, 9, False, [1, 2], [2, 16], 0, '_key_confirm_entries', 0],
    [1, 493, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 522, 4, 9, False, [1, 2], [2, 17], 0, '_menu_first_row_y', 0],
    [1, 600, 4, 9, False, [1, 2], [2, 18], 0, '_editing_save_slot_name', 0],
    [1, 624, 4, 9, False, [1, 2], [2, 19], 0, '_menu_color_frame', 0],
    [1, 632, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 639, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 683, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 709, 4, 9, False, [1, 2], [0, 1], 0, None, 0],
    [1, 737, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 749, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 766, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 791, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 809, 4, 9, False, [1, 2], [2, 23], 0, '_menu_plain_row_height', 0],
    [1, 825, 4, 9, False, [1, 2], [2, 24], 0, '_pause_entries', 0],
    [1, 848, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 865, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 911, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 923, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 937, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 982, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 996, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1036, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1054, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 1063, 4, 9, False, [1, 2], [2, 25], 0, '_tilesizx', 4332],
    [1, 1068, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 1075, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 1123, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 1144, 4, 9, False, [1, 2], [2, 25], 0, '_tilesizx', 4332],
    [1, 1165, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 1172, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 1215, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 1234, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1257, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1271, 4, 9, False, [1, 2], [2, 26], 0, '_menu_on_caption', 0],
    [1, 1278, 4, 9, False, [1, 2], [2, 27], 0, '_menu_off_caption', 0],
    [1, 1285, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 1301, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1329, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1347, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
]
TABLE_TARGETS = (713, 1221, 979, 845, 845, 904, 920)
BINDING_COUNTS = (45, 8, 15)

def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics != ((1,28,PUBLIC),) or len(segments)<2
            or segments[1]['cls']!='CODE' or len(segments[1]['data'])!=GROUP_SIZE
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=list(EXTERNALS) or sorted(groups)!=FLAT_GROUPS):
        raise ValueError('Menu entry compiler layout differs')
    raw=segments[1]['data']
    if sha256(raw).hexdigest()!=CONTEXT_SHA256:
        raise ValueError('Menu entry complete CODE context differs')
    observed=[]
    for f in fixups:
        if f.target[0]==2 and not 0<f.target[1]<len(names):
            raise ValueError('Menu entry external index differs')
        observed.append([f.segment,f.offset,f.width,f.location,f.relative,
                         list(f.frame),list(f.target),f.displacement,
                         names[f.target[1]] if f.target[0]==2 else None,
                         int.from_bytes(segments[f.segment]['data'][f.offset:f.offset+f.width],'little')])
    if observed!=FIXUPS:
        raise ValueError('Menu entry complete fixup records differ')
    if tuple(int.from_bytes(raw[i:i+4],'little') for i in range(0,28,4))!=TABLE_TARGETS:
        raise ValueError('Menu entry excluded table differs')

def bind_section(blob,symbol,address=None,code_bindings=None):
    matches=[(a,b,target) for name,a,b,target in SECTIONS if name==symbol]
    if len(matches)!=1:
        raise ValueError('Unknown menu entry section')
    begin,end,target=matches[0]
    if address!=target:
        raise ValueError('Menu entry section placement differs')
    if not isinstance(code_bindings,dict) or code_bindings:
        raise ValueError('Menu entry binding requires empty CODE output')
    verify_context(blob)
    code,data,pointers,calls=bind_switch_group(
        blob,base=target-begin,loaded=False,symbol=PUBLIC,prefix_size=28,
        data_targets=DATA,call_targets=FUNCTIONS)
    if (len(data),len(pointers),len(calls))!=BINDING_COUNTS:
        raise ValueError('Menu entry binding inventory differs')
    for site in data.keys()|pointers.keys()|calls.keys():
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Menu entry fixup crosses section boundary')
    code_bindings.update({site-begin:value for site,value in pointers.items()
                          if begin<=site<end})
    refs={site-begin:value for site,value in (data|pointers).items()
          if begin<=site<end}
    return bytes(code[begin:end]),refs

def verified_context_tables(blob,rows):
    by_symbol={r['symbol']:r for r in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Menu entry attribution section inventory differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind_section(blob,symbol,address=address,code_bindings={})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Menu entry attribution section differs')
    return ((1,0,28),)
