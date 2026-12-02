"""Pure Banker's Algorithm logic with structured results and strict validation.

Zero console I/O or formatting dependencies: CLI and GUI consume the returned
dataclasses and render traces independently.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

GRANT = 'GRANT'
WAIT = 'WAIT'
ERROR = 'ERROR'

EXAMPLE_STATES: dict[int, dict[str, list[int] | list[list[int]]]] = {
    1: {
        'total': [10, 5, 7],
        'alloc': [
            [0, 1, 0],
            [2, 0, 0],
            [3, 0, 2],
            [2, 1, 1],
            [0, 0, 2],
        ],
        'maxim': [
            [7, 5, 3],
            [3, 2, 2],
            [9, 0, 2],
            [2, 2, 2],
            [4, 3, 3],
        ],
    },
    2: {
        'total': [7, 5, 5],
        'alloc': [
            [1, 0, 0],
            [2, 1, 2],
            [2, 2, 1],
            [1, 1, 1],
        ],
        'maxim': [
            [2, 1, 1],
            [5, 3, 4],
            [5, 4, 3],
            [4, 3, 3],
        ],
    },
    3: {
        'total': [8, 6, 7, 5],
        'alloc': [
            [1, 0, 2, 0],
            [2, 1, 1, 1],
            [1, 2, 0, 2],
            [2, 1, 2, 1],
        ],
        'maxim': [
            [4, 2, 4, 1],
            [3, 2, 2, 2],
            [3, 4, 3, 3],
            [5, 3, 4, 3],
        ],
    },
}

EXAMPLE_STATE: dict[str, list[int] | list[list[int]]] = EXAMPLE_STATES[1]


@dataclass(frozen=True)
class SafetyStep:
    step: int
    work_before: tuple[int, ...]
    checks: tuple[tuple[int, bool], ...]
    picked: int | None
    released: tuple[int, ...] | None
    work_after: tuple[int, ...]


@dataclass(frozen=True)
class SafetyResult:
    safe: bool
    sequence: tuple[int, ...]
    blocked: tuple[int, ...]
    work_start: tuple[int, ...]
    work_end: tuple[int, ...]
    finish_start: tuple[bool, ...]
    finish_end: tuple[bool, ...]
    steps: tuple[SafetyStep, ...]


@dataclass(frozen=True)
class RequestResult:
    status: str
    reason: str
    pid: int
    request: tuple[int, ...]
    need_ok: bool
    avail_ok: bool | None
    alloc: list[list[int]]
    tentative_alloc: list[list[int]] | None
    tentative_need: list[list[int]] | None
    tentative_avail: list[int] | None
    safety: SafetyResult | None
    completed: bool


@dataclass(frozen=True)
class ReleaseResult:
    ok: bool
    reason: str
    pid: int
    released: tuple[int, ...]
    alloc: list[list[int]]


def _is_nonneg_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _copy_matrix(matrix: Sequence[Sequence[int]]) -> list[list[int]]:
    return [list(row) for row in matrix]


def _validate_vector(vec: Sequence[int], expected_len: int, label: str) -> str | None:
    if len(vec) != expected_len:
        return f'{label}: expected {expected_len} values, got {len(vec)}'
    for r, value in enumerate(vec):
        if not _is_nonneg_int(value):
            return f'{label} R{r}: must be a non-negative integer'
    return None


def validate_dimensions(
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
    maxim: Sequence[Sequence[int]],
) -> str | None:
    """Validate non-empty, non-negative, rectangular shapes for Total, Allocation, and Max."""
    m = len(total)
    if m == 0:
        return 'Total must contain at least 1 resource'
    err = _validate_vector(total, m, 'Total')
    if err:
        return err

    n = len(alloc)
    if n == 0:
        return 'Allocation must contain at least 1 process'
    if len(maxim) != n:
        return f'Max row count ({len(maxim)}) does not match Allocation ({n})'

    for p in range(n):
        err = _validate_vector(alloc[p], m, f'Allocation P{p}')
        if err:
            return err
        err = _validate_vector(maxim[p], m, f'Max P{p}')
        if err:
            return err
    return None


def check_totals(
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
) -> str | None:
    """Return an error message, or None if Allocation is well-formed and fits in Total."""
    m = len(total)
    if m == 0:
        return 'Total must contain at least 1 resource'
    err = _validate_vector(total, m, 'Total')
    if err:
        return err
    if len(alloc) == 0:
        return 'Allocation must contain at least 1 process'
    for p, row in enumerate(alloc):
        err = _validate_vector(row, m, f'Allocation P{p}')
        if err:
            return err
    for r in range(m):
        used = sum(row[r] for row in alloc)
        if used > total[r]:
            return f'R{r}: allocated {used} exceeds total {total[r]}'
    return None


def check_max(
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
    maxim: Sequence[Sequence[int]],
) -> str | None:
    """Return an error message, or None if Allocation <= Max <= Total."""
    err = validate_dimensions(total, alloc, maxim)
    if err:
        return err
    for p in range(len(alloc)):
        for r in range(len(total)):
            if maxim[p][r] < alloc[p][r]:
                return f'P{p} R{r}: Max {maxim[p][r]} is below Allocation {alloc[p][r]}'
            if maxim[p][r] > total[r]:
                return f'P{p} R{r}: Max {maxim[p][r]} exceeds Total {total[r]}'
    return None


def validate_state(
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
    maxim: Sequence[Sequence[int]],
) -> str | None:
    """Validate all Banker's Algorithm state invariants."""
    return (
        validate_dimensions(total, alloc, maxim)
        or check_totals(total, alloc)
        or check_max(total, alloc, maxim)
    )


def derive(
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
    maxim: Sequence[Sequence[int]],
) -> tuple[list[list[int]], list[int]]:
    """Return (need, avail) after verifying state invariants."""
    err = validate_state(total, alloc, maxim)
    if err:
        raise ValueError(err)
    m = len(total)
    need = [[maxim[p][r] - alloc[p][r] for r in range(m)] for p in range(len(alloc))]
    avail = [total[r] - sum(row[r] for row in alloc) for r in range(m)]
    return need, avail


def _validate_safety_inputs(
    need: Sequence[Sequence[int]],
    alloc: Sequence[Sequence[int]],
    avail: Sequence[int],
) -> None:
    m = len(avail)
    if m == 0:
        raise ValueError('Available must contain at least 1 resource')
    err = _validate_vector(avail, m, 'Available')
    if err:
        raise ValueError(err)
    n = len(need)
    if n == 0:
        raise ValueError('Need must contain at least 1 process')
    if len(alloc) != n:
        raise ValueError(f'Allocation row count ({len(alloc)}) does not match Need ({n})')
    for p in range(n):
        err = _validate_vector(need[p], m, f'Need P{p}')
        if err:
            raise ValueError(err)
        err = _validate_vector(alloc[p], m, f'Allocation P{p}')
        if err:
            raise ValueError(err)


def safety(
    need: Sequence[Sequence[int]],
    alloc: Sequence[Sequence[int]],
    avail: Sequence[int],
) -> SafetyResult:
    """Run Banker's safety check and return a structured step-by-step trace."""
    _validate_safety_inputs(need, alloc, avail)
    n = len(need)
    m = len(avail)
    work = list(avail)
    work_start = tuple(work)
    done = [False] * n
    finish_start = tuple(done)
    seq: list[int] = []
    steps: list[SafetyStep] = []
    step_num = 0

    while not all(done):
        step_num += 1
        work_before = tuple(work)
        checks: list[tuple[int, bool]] = []
        pick: int | None = None

        for p in range(n):
            if done[p]:
                continue
            ok = all(need[p][r] <= work[r] for r in range(m))
            checks.append((p, ok))
            if ok:
                pick = p
                break

        if pick is None:
            steps.append(SafetyStep(
                step=step_num,
                work_before=work_before,
                checks=tuple(checks),
                picked=None,
                released=None,
                work_after=work_before,
            ))
            break

        released = tuple(alloc[pick])
        work = [work[r] + alloc[pick][r] for r in range(m)]
        done[pick] = True
        seq.append(pick)
        steps.append(SafetyStep(
            step=step_num,
            work_before=work_before,
            checks=tuple(checks),
            picked=pick,
            released=released,
            work_after=tuple(work),
        ))

    blocked = tuple(p for p in range(n) if not done[p])
    return SafetyResult(
        safe=len(blocked) == 0,
        sequence=tuple(seq),
        blocked=blocked,
        work_start=work_start,
        work_end=tuple(work),
        finish_start=finish_start,
        finish_end=tuple(done),
        steps=tuple(steps),
    )


def find_safe_sequences(
    need: Sequence[Sequence[int]],
    alloc: Sequence[Sequence[int]],
    avail: Sequence[int],
    limit: int = 100,
) -> tuple[list[tuple[int, ...]], bool]:
    """Enumerate up to `limit` distinct safe sequences.

    Returns (sequences, truncated) where `truncated` is True if more than
    `limit` valid safe sequences exist.
    """
    _validate_safety_inputs(need, alloc, avail)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError('limit must be a positive integer')

    n = len(need)
    m = len(avail)
    work = list(avail)
    done = [False] * n
    path: list[int] = []
    results: list[tuple[int, ...]] = []
    truncated = False

    def backtrack() -> None:
        nonlocal truncated
        if truncated:
            return
        if len(path) == n:
            if len(results) < limit:
                results.append(tuple(path))
            else:
                truncated = True
            return
        for p in range(n):
            if done[p]:
                continue
            if all(need[p][r] <= work[r] for r in range(m)):
                done[p] = True
                for r in range(m):
                    work[r] += alloc[p][r]
                path.append(p)
                backtrack()
                path.pop()
                for r in range(m):
                    work[r] -= alloc[p][r]
                done[p] = False
                if truncated:
                    return

    backtrack()
    return results, truncated


def check_request(
    pid: int,
    req: Sequence[int],
    total: Sequence[int],
    alloc: Sequence[Sequence[int]],
    maxim: Sequence[Sequence[int]],
) -> RequestResult:
    """Evaluate a resource request for process `pid`.

    `result.alloc` reflects the updated allocation only when `status == GRANT`.
    """
    need, avail = derive(total, alloc, maxim)
    n = len(alloc)
    m = len(total)
    safe_alloc = _copy_matrix(alloc)

    if not isinstance(pid, int) or isinstance(pid, bool) or not (0 <= pid < n):
        return RequestResult(
            status=ERROR,
            reason=f'invalid process id {pid} (expected 0..{n - 1})',
            pid=pid if isinstance(pid, int) and not isinstance(pid, bool) else -1,
            request=tuple(req) if all(_is_nonneg_int(x) for x in req) else (),
            need_ok=False,
            avail_ok=None,
            alloc=safe_alloc,
            tentative_alloc=None,
            tentative_need=None,
            tentative_avail=None,
            safety=None,
            completed=False,
        )

    vec_err = _validate_vector(req, m, 'Request')
    if vec_err:
        return RequestResult(
            status=ERROR,
            reason=vec_err,
            pid=pid,
            request=(),
            need_ok=False,
            avail_ok=None,
            alloc=safe_alloc,
            tentative_alloc=None,
            tentative_need=None,
            tentative_avail=None,
            safety=None,
            completed=False,
        )

    req_tuple = tuple(req)
    if all(x == 0 for x in req_tuple):
        return RequestResult(
            status=ERROR,
            reason='request vector must contain at least one positive value',
            pid=pid,
            request=req_tuple,
            need_ok=False,
            avail_ok=None,
            alloc=safe_alloc,
            tentative_alloc=None,
            tentative_need=None,
            tentative_avail=None,
            safety=None,
            completed=False,
        )

    need_ok = all(req_tuple[r] <= need[pid][r] for r in range(m))
    if not need_ok:
        return RequestResult(
            status=ERROR,
            reason='request exceeds the maximum claim',
            pid=pid,
            request=req_tuple,
            need_ok=False,
            avail_ok=None,
            alloc=safe_alloc,
            tentative_alloc=None,
            tentative_need=None,
            tentative_avail=None,
            safety=None,
            completed=False,
        )

    avail_ok = all(req_tuple[r] <= avail[r] for r in range(m))
    if not avail_ok:
        return RequestResult(
            status=WAIT,
            reason='not enough Available',
            pid=pid,
            request=req_tuple,
            need_ok=True,
            avail_ok=False,
            alloc=safe_alloc,
            tentative_alloc=None,
            tentative_need=None,
            tentative_avail=None,
            safety=None,
            completed=False,
        )

    tentative_alloc = _copy_matrix(alloc)
    for r in range(m):
        tentative_alloc[pid][r] += req_tuple[r]
    tentative_need, tentative_avail = derive(total, tentative_alloc, maxim)
    trace = safety(tentative_need, tentative_alloc, tentative_avail)

    if trace.safe:
        completed = all(v == 0 for v in tentative_need[pid])
        return RequestResult(
            status=GRANT,
            reason='granted',
            pid=pid,
            request=req_tuple,
            need_ok=True,
            avail_ok=True,
            alloc=tentative_alloc,
            tentative_alloc=tentative_alloc,
            tentative_need=tentative_need,
            tentative_avail=tentative_avail,
            safety=trace,
            completed=completed,
        )

    return RequestResult(
        status=WAIT,
        reason='unsafe, rolled back',
        pid=pid,
        request=req_tuple,
        need_ok=True,
        avail_ok=True,
        alloc=safe_alloc,
        tentative_alloc=tentative_alloc,
        tentative_need=tentative_need,
        tentative_avail=tentative_avail,
        safety=trace,
        completed=False,
    )


def release(
    pid: int,
    rel: Sequence[int],
    alloc: Sequence[Sequence[int]],
) -> ReleaseResult:
    """Release resources held by process `pid`."""
    safe_alloc = _copy_matrix(alloc)
    n = len(alloc)
    if n == 0:
        return ReleaseResult(
            ok=False,
            reason='Allocation must contain at least 1 process',
            pid=-1,
            released=(),
            alloc=safe_alloc,
        )
    if not isinstance(pid, int) or isinstance(pid, bool) or not (0 <= pid < n):
        return ReleaseResult(
            ok=False,
            reason=f'invalid process id {pid} (expected 0..{n - 1})',
            pid=pid if isinstance(pid, int) and not isinstance(pid, bool) else -1,
            released=(),
            alloc=safe_alloc,
        )

    m = len(alloc[pid])
    vec_err = _validate_vector(rel, m, 'Release')
    if vec_err:
        return ReleaseResult(
            ok=False,
            reason=vec_err,
            pid=pid,
            released=(),
            alloc=safe_alloc,
        )

    rel_tuple = tuple(rel)
    if all(x == 0 for x in rel_tuple):
        return ReleaseResult(
            ok=False,
            reason='release vector must contain at least one positive value',
            pid=pid,
            released=rel_tuple,
            alloc=safe_alloc,
        )

    if any(rel_tuple[r] > alloc[pid][r] for r in range(m)):
        return ReleaseResult(
            ok=False,
            reason=f'P{pid} cannot release more than it holds',
            pid=pid,
            released=rel_tuple,
            alloc=safe_alloc,
        )

    new_alloc = _copy_matrix(alloc)
    new_alloc[pid] = [alloc[pid][r] - rel_tuple[r] for r in range(m)]
    return ReleaseResult(
        ok=True,
        reason='released',
        pid=pid,
        released=rel_tuple,
        alloc=new_alloc,
    )
