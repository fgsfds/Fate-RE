"""Check initial map setup in every complete compiler context and in the final layout."""
import argparse
from pathlib import Path

import board_setup
import check_board_loader
import check_board_setup_prefix
import check_board_players
import check_board_initial_state
import check_board_sector_callback
import check_board_final_state
from check_runtime_copy_interiors import mutate_code, mutate_external
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details


def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except AssertionError:
        return
    raise AssertionError(f'Mutation accepted by {fn.__module__}.{fn.__name__}')


def reject_corruption(objects):
    # Bind a placed run from each context. Both the private function and
    # its original OMF references must be pinned, even outside the run.
    runs = list(board_setup.placements())
    for unit, blob in objects.items():
        symbol, _, start, _, _ = next(r for r in runs if r[1] == unit)
        size = board_setup.PUBLICS[unit][1]
        for altered in (mutate_code(blob, 0, 0xcb), mutate_code(blob, size - 1, 0xcb),
                        mutate_external(blob, b'_input_mode', b'_input_mood'),
                        mutate_external(blob, b'loadboard_', b'loadboart_')):
            try:
                bind_leaf_details(altered, symbol, DATA_OFFSETS, address=board_setup.ENTRY + start,
                                  functions=FUNCTION_ADDRESSES)
            except ValueError as error:
                assert str(error) in ('Compiler private context digest differs',
                                      'Compiler context fixup records differ'), str(error)
            else:
                raise AssertionError(f'Corrupt object accepted for {unit}')


def check(executable, build):
    memory, objects = check_board_loader.check(executable, build, board_setup)
    reject_corruption(objects)
    for phase in (check_board_setup_prefix, check_board_players, check_board_initial_state,
                  check_board_sector_callback, check_board_final_state):
        phase.check(memory, reject)
    print('PASS: ordered access, signed branches, partial registers, ABI and corruption checks.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
