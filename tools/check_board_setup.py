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
from check_compiled_runs import reject_corruption


def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except AssertionError:
        return
    raise AssertionError(f'Mutation accepted by {fn.__module__}.{fn.__name__}')


def check(executable, build):
    memory, objects = check_board_loader.check(executable, build, board_setup)
    reject_corruption(board_setup, objects, (b'_input_mode', b'_input_mood'), (b'loadboard_', b'loadboart_'))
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
