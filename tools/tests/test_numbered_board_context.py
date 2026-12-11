"""Numbered-board complete context, typed operands, branches and private ABI."""
from pathlib import Path
from hashlib import sha256
import copy
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_numbered_board as board

def fixture(**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/numbered-board.hex').read_text())
        if mutate:mutate(raw)
    blob,model=common_fixture(board,mutate=fill,**kwargs)
    model['sha256']=board.MODEL['sha256']
    return blob,model

class NumberedBoardContext(unittest.TestCase):
    def setUp(self):
        board.verify_context.cache_clear()
        board.verify_destination_context.cache_clear()
    tearDown=setUp

    def test_complete_context_and_four_selected_operations(self):
        blob,model=fixture();rows=[]
        with patch.dict(board.MODEL,model):
            raw,fields=board.verify_context(blob)
            self.assertEqual((len(raw),len(fields)),(931,95))
            self.assertEqual(raw[-3:],bytes.fromhex('c20400'))
            for (symbol,a,b,address),expected in zip(board.SECTIONS,((373,30),(52,5),(14,2),(29,2),(18,2),(103,8),(7,0))):
                body,refs=board.bind_section(blob,symbol,address,{})
                self.assertEqual((len(body),len(refs)),expected)
                rows.append(dict(symbol=symbol,bytes=len(body),raw_offset=hex(address+0x25600),
                    sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(board.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):board.verified_context_tables(blob,[])

    def test_all_omf_fields_reject_missing_target_or_frame_changes(self):
        for site,*_ in board.MODEL['fixups']:
            for change in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                board.verify_context.cache_clear();blob,model=fixture(**change)
                with patch.dict(board.MODEL,model),self.assertRaises(ValueError):board.verify_context(blob)

    def test_excluded_motion_and_callee_cleanup_stay_frozen(self):
        for at in (0,431,500,700,928,929,930):
            board.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(board.MODEL,model),self.assertRaises(ValueError):board.verify_context(blob)

    def test_selected_branches_cannot_change_continuations(self):
        for index in range(len(board.MODEL['branches'])):
            board.verify_context.cache_clear();blob,model=fixture()
            branches=copy.deepcopy(board.MODEL['branches']);branches[index][2]+=1
            with patch.dict(board.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):
                board.verify_context(blob)

    def test_relative_calls_cannot_change_opcode_or_zero_addend(self):
        for site,_,relative,_ in board.MODEL['fixups']:
            if not relative:continue
            for at in (site-1,site):
                board.verify_context.cache_clear()
                blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(board.MODEL,model),self.assertRaises(ValueError):board.verify_context(blob)

    def test_public_owner_and_placement_cannot_expand(self):
        blob,model=fixture(extra_public=True)
        with patch.dict(board.MODEL,model),self.assertRaises(ValueError):board.verify_context(blob)
        blob,model=fixture()
        with patch.dict(board.MODEL,dict(model,owner_bounds=[0x276e5,0x27a90])),self.assertRaises(ValueError):
            board.verify_context(blob)
        symbol,a,b,address=board.SECTIONS[0]
        with patch.dict(board.MODEL,model),self.assertRaises(ValueError):
            board.bind_section(blob,symbol,address+1,{})

    def test_initial_scan_entry_stays_at_cmp_after_the_increment(self):
        sections=tuple((symbol,a,b,address+1 if symbol=='numbered_board_scan_advance' else address)
                       for symbol,a,b,address in board.SECTIONS)
        blob,model=fixture()
        with patch.dict(board.MODEL,model),patch.object(board,'SECTIONS',sections),self.assertRaisesRegex(
                ValueError,'^Numbered scan initial CMP entry differs$'):
            board.verify_context(blob)

    def test_destination_owner_slices_and_combined_attribution(self):
        blob,_=fixture();rows=[]
        raw,fields=board.verify_destination_context(blob)
        self.assertEqual((len(raw),len(fields)),(931,95))
        for (symbol,a,b,address),expected in zip(
                board.DESTINATION_SECTIONS,((117,9),(52,5))):
            body,refs=board.bind_section(blob,symbol,address,{})
            self.assertEqual((len(body),len(refs)),expected)
            rows.append(dict(symbol=symbol,bytes=len(body),
                raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),
                le_pointers=len(refs)))
        primary=[]
        for symbol,a,b,address in board.SECTIONS:
            body,refs=board.bind_section(blob,symbol,address,{})
            primary.append(dict(symbol=symbol,bytes=len(body),
                raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),
                le_pointers=len(refs)))
        self.assertEqual(board.verified_context_tables(blob,primary+rows),())

    def test_destination_branch_and_placement_guards(self):
        blob,_=fixture();model=copy.deepcopy(board.DESTINATION_MODEL)
        model['branches'][0][2]+=1
        with patch.dict(board.DESTINATION_MODEL,model),self.assertRaises(ValueError):
            board.verify_destination_context(blob)
        board.verify_destination_context.cache_clear()
        symbol,a,b,address=board.DESTINATION_SECTIONS[0]
        with self.assertRaisesRegex(ValueError,'placement'):
            board.bind_section(blob,symbol,address+1,{})
