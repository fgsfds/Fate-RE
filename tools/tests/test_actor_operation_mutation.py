"""Metadata mutation isolation without cloning unrelated compiler context."""
from copy import deepcopy
import unittest
from check_board_actor_indexed import _operation_mutation

class ActorOperationMutation(unittest.TestCase):
    def test_nested_changes_are_isolated_and_match_full_copy(self):
        layout=dict(context={'records':[1,2]},phases=[{'address':10}],operations=[
            dict(original_start=10,live_in_bitmasks={'eax':65535},fields=['x'],writes=[[0,1,2,3]],interleaved_slot_setup=[{'slot':1}]),
            dict(original_start=20,live_in_bitmasks={'edx':0xffffffff})])
        baseline=deepcopy(layout);full=deepcopy(layout)
        changed,target=_operation_mutation(layout,10)
        for row in (target,full['operations'][0]):
            row['live_in_bitmasks']['eax']=0xffffffff
            row['fields'].pop();row['writes'][0][3]=99;row['interleaved_slot_setup'][0]['slot']=2
        self.assertEqual(changed,full)
        self.assertEqual(layout,baseline)
        self.assertIs(changed['context'],layout['context'])
        self.assertIs(changed['operations'][1],layout['operations'][1])

    def test_missing_row_is_rejected(self):
        with self.assertRaises(KeyError):_operation_mutation({'operations':[]},99)
