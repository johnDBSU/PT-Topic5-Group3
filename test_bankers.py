"""Unit and integration tests for Banker's Algorithm modules."""
from __future__ import annotations

import ast
import py_compile
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from bankers_algo import (
    ERROR,
    EXAMPLE_STATE,
    EXAMPLE_STATES,
    GRANT,
    WAIT,
    check_max,
    check_request,
    check_totals,
    derive,
    find_safe_sequences,
    release,
    safety,
    validate_state,
)


def _example_copy() -> tuple[list[int], list[list[int]], list[list[int]]]:
    total = list(EXAMPLE_STATE['total'])  # type: ignore[arg-type]
    alloc = [list(row) for row in EXAMPLE_STATE['alloc']]  # type: ignore[union-attr]
    maxim = [list(row) for row in EXAMPLE_STATE['maxim']]  # type: ignore[union-attr]
    return total, alloc, maxim


class TestValidationAndDerive(unittest.TestCase):
    def test_valid_example_derives_expected_need_and_available(self) -> None:
        total, alloc, maxim = _example_copy()
        self.assertIsNone(validate_state(total, alloc, maxim))
        need, avail = derive(total, alloc, maxim)
        self.assertEqual(avail, [3, 3, 2])
        self.assertEqual(
            need,
            [[7, 4, 3], [1, 2, 2], [6, 0, 0], [0, 1, 1], [4, 3, 1]],
        )

    def test_rejects_allocation_exceeding_total(self) -> None:
        err = check_totals([5, 5], [[3, 2], [3, 1]])
        self.assertIsNotNone(err)
        self.assertIn('R0', err or '')

    def test_rejects_max_below_alloc_and_max_above_total(self) -> None:
        err_low = check_max([5, 5], [[2, 1]], [[1, 3]])
        self.assertIsNotNone(err_low)
        self.assertIn('below Allocation', err_low or '')

        err_high = check_max([5, 5], [[2, 1]], [[6, 3]])
        self.assertIsNotNone(err_high)
        self.assertIn('exceeds Total', err_high or '')

    def test_rejects_negative_boolean_empty_and_ragged(self) -> None:
        self.assertIsNotNone(validate_state([], [[0]], [[0]]))
        self.assertIsNotNone(validate_state([5], [], []))
        self.assertIsNotNone(validate_state([-1], [[0]], [[0]]))
        self.assertIsNotNone(validate_state([5], [[-1]], [[1]]))
        self.assertIsNotNone(validate_state([True], [[0]], [[1]]))  # type: ignore[list-item]
        self.assertIsNotNone(validate_state([5, 5], [[1]], [[2, 2]]))
        self.assertIsNotNone(validate_state([5, 5], [[1, 1]], [[2, 2], [1, 1]]))
        with self.assertRaises(ValueError):
            derive([5], [[6]], [[6]])


class TestSafetyAndSequences(unittest.TestCase):
    def test_example_safety_sequence(self) -> None:
        total, alloc, maxim = _example_copy()
        need, avail = derive(total, alloc, maxim)
        res = safety(need, alloc, avail)
        self.assertTrue(res.safe)
        self.assertEqual(res.sequence, (1, 3, 0, 2, 4))
        self.assertEqual(res.blocked, ())
        self.assertEqual(res.work_start, (3, 3, 2))
        self.assertEqual(res.work_end, (10, 5, 7))
        self.assertEqual(res.finish_end, (True, True, True, True, True))

    def test_builtin_examples_1_2_3(self) -> None:
        # Example 1: 5x3 textbook safe state
        ex1 = EXAMPLE_STATES[1]
        n1, a1 = derive(ex1['total'], ex1['alloc'], ex1['maxim'])  # type: ignore[arg-type]
        s1 = safety(n1, ex1['alloc'], a1)  # type: ignore[arg-type]
        self.assertEqual(a1, [3, 3, 2])
        self.assertTrue(s1.safe)
        self.assertEqual(s1.sequence, (1, 3, 0, 2, 4))

        # Example 2: 4x3 unsafe state (P0 finishes, P1/P2/P3 blocked)
        ex2 = EXAMPLE_STATES[2]
        n2, a2 = derive(ex2['total'], ex2['alloc'], ex2['maxim'])  # type: ignore[arg-type]
        s2 = safety(n2, ex2['alloc'], a2)  # type: ignore[arg-type]
        self.assertEqual(a2, [1, 1, 1])
        self.assertFalse(s2.safe)
        self.assertEqual(s2.sequence, (0,))
        self.assertEqual(s2.blocked, (1, 2, 3))

        # Example 3: 4x4 safe state
        ex3 = EXAMPLE_STATES[3]
        n3, a3 = derive(ex3['total'], ex3['alloc'], ex3['maxim'])  # type: ignore[arg-type]
        s3 = safety(n3, ex3['alloc'], a3)  # type: ignore[arg-type]
        self.assertEqual(a3, [2, 2, 2, 1])
        self.assertTrue(s3.safe)
        self.assertEqual(s3.sequence, (1, 0, 2, 3))

    def test_unsafe_state_reports_blocked_processes(self) -> None:
        total = [3, 3]
        alloc = [[2, 0], [0, 2]]
        maxim = [[3, 2], [2, 3]]
        need, avail = derive(total, alloc, maxim)
        res = safety(need, alloc, avail)
        self.assertFalse(res.safe)
        self.assertEqual(res.sequence, ())
        self.assertEqual(res.blocked, (0, 1))
        self.assertEqual(res.steps[-1].picked, None)

    def test_single_process_safe_and_unsafe(self) -> None:
        need, avail = derive([10], [[4]], [[10]])
        self.assertTrue(safety(need, [[4]], avail).safe)

        res_unsafe = safety([[7]], [[4]], [6])
        self.assertFalse(res_unsafe.safe)
        self.assertEqual(res_unsafe.blocked, (0,))

    def test_find_safe_sequences_and_limit_truncation(self) -> None:
        total, alloc, maxim = _example_copy()
        need, avail = derive(total, alloc, maxim)
        all_seqs, truncated = find_safe_sequences(need, alloc, avail, limit=100)
        self.assertFalse(truncated)
        self.assertEqual(len(all_seqs), 16)
        self.assertIn((1, 3, 0, 2, 4), all_seqs)
        self.assertEqual(len(set(all_seqs)), len(all_seqs))

        capped, truncated_cap = find_safe_sequences(need, alloc, avail, limit=5)
        self.assertTrue(truncated_cap)
        self.assertEqual(len(capped), 5)

        unsafe_seqs, unsafe_trunc = find_safe_sequences([[2, 2], [2, 2]], [[1, 0], [0, 1]], [1, 1])
        self.assertEqual(unsafe_seqs, [])
        self.assertFalse(unsafe_trunc)


class TestRequestsAndReleases(unittest.TestCase):
    def test_textbook_request_sequence(self) -> None:
        total, alloc, maxim = _example_copy()

        r1 = check_request(1, [1, 0, 2], total, alloc, maxim)
        self.assertEqual(r1.status, GRANT)
        self.assertFalse(r1.completed)
        self.assertIsNotNone(r1.safety)
        assert r1.safety is not None
        self.assertEqual(r1.safety.sequence, (1, 3, 0, 2, 4))
        self.assertEqual(alloc[1], [2, 0, 0])  # caller input not mutated
        alloc = r1.alloc
        self.assertEqual(alloc[1], [3, 0, 2])

        r2 = check_request(4, [3, 3, 0], total, alloc, maxim)
        self.assertEqual(r2.status, WAIT)
        self.assertTrue(r2.need_ok)
        self.assertFalse(r2.avail_ok)
        self.assertEqual(r2.alloc, alloc)

        r3 = check_request(0, [0, 2, 0], total, alloc, maxim)
        self.assertEqual(r3.status, WAIT)
        self.assertTrue(r3.need_ok)
        self.assertTrue(r3.avail_ok)
        self.assertIsNotNone(r3.safety)
        assert r3.safety is not None
        self.assertFalse(r3.safety.safe)
        self.assertEqual(r3.alloc, alloc)  # rolled back cleanly

        r4 = check_request(3, [5, 0, 0], total, alloc, maxim)
        self.assertEqual(r4.status, ERROR)
        self.assertFalse(r4.need_ok)
        self.assertIsNone(r4.avail_ok)
        self.assertEqual(r4.alloc, alloc)

    def test_request_completion_flag(self) -> None:
        total, alloc, maxim = _example_copy()
        res = check_request(3, [0, 1, 1], total, alloc, maxim)
        self.assertEqual(res.status, GRANT)
        self.assertTrue(res.completed)

    def test_request_rejects_negative_zero_bad_pid_and_wrong_length(self) -> None:
        total, alloc, maxim = _example_copy()
        self.assertEqual(check_request(0, [-1, 0, 0], total, alloc, maxim).status, ERROR)
        self.assertEqual(check_request(0, [0, 0, 0], total, alloc, maxim).status, ERROR)
        self.assertEqual(check_request(99, [1, 0, 0], total, alloc, maxim).status, ERROR)
        self.assertEqual(check_request(-1, [1, 0, 0], total, alloc, maxim).status, ERROR)
        self.assertEqual(check_request(0, [1, 0], total, alloc, maxim).status, ERROR)

    def test_release_valid_and_invalid(self) -> None:
        _total, alloc, _maxim = _example_copy()
        ok_res = release(2, [1, 0, 2], alloc)
        self.assertTrue(ok_res.ok)
        self.assertEqual(ok_res.alloc[2], [2, 0, 0])
        self.assertEqual(alloc[2], [3, 0, 2])  # original unchanged

        over = release(2, [4, 0, 0], alloc)
        self.assertFalse(over.ok)
        self.assertEqual(over.alloc, alloc)

        neg = release(2, [-1, 0, 0], alloc)
        self.assertFalse(neg.ok)
        self.assertEqual(neg.alloc, alloc)

        zero = release(2, [0, 0, 0], alloc)
        self.assertFalse(zero.ok)

        wrong_len = release(2, [1, 0], alloc)
        self.assertFalse(wrong_len.ok)

        bad_pid = release(5, [1, 0, 0], alloc)
        self.assertFalse(bad_pid.ok)


class TestGUI(unittest.TestCase):
    def test_gui_module_compiles_and_uses_valid_algo_symbols(self) -> None:
        gui_path = ROOT / 'bankers_gui.pyw'
        py_compile.compile(str(gui_path), doraise=True)
        tree = ast.parse(gui_path.read_text(encoding='utf-8'))
        import bankers_algo

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == 'bankers_algo':
                for alias in node.names:
                    self.assertTrue(
                        hasattr(bankers_algo, alias.name),
                        f'bankers_gui.pyw imports missing symbol bankers_algo.{alias.name}',
                    )

    def test_gui_themes_define_matching_hex_palettes(self) -> None:
        gui_path = ROOT / 'bankers_gui.pyw'
        tree = ast.parse(gui_path.read_text(encoding='utf-8'))
        themes_node = None
        for node in tree.body:
            if (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id == 'THEMES'
            ):
                themes_node = node.value
                break
        self.assertIsNotNone(themes_node)
        themes = ast.literal_eval(themes_node)
        self.assertEqual(set(themes.keys()), {'dark', 'light'})
        self.assertEqual(set(themes['dark'].keys()), set(themes['light'].keys()))
        for name, palette in themes.items():
            for key, color in palette.items():
                self.assertRegex(
                    color,
                    r'^#[0-9a-fA-F]{6}$',
                    f'invalid hex color for {name}.{key}: {color!r}',
                )


if __name__ == '__main__':
    unittest.main()
