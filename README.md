# Banker's Algorithm — Deadlock Avoidance Simulator

A deadlock avoidance simulator written in Python with a Tkinter desktop GUI.

*Topic 5 — Group 3*

---

## User Guide

### 1. Execution

**Requirements**: Python 3.12+ with Tkinter (no external packages).

Launch from File Explorer or a terminal inside the project folder:

- **Double-click** `bankers_gui.pyw` (opens GUI directly with no console window on Windows).
- **From terminal**:
  ```bash
  pythonw bankers_gui.pyw                 # GUI (light theme default, no console)
  pythonw bankers_gui.pyw --theme dark    # GUI (dark theme)
  python test_bankers.py -v               # Run automated test suite (15 tests)
  ```

On startup, **Example 1** loads automatically and runs the initial safety check.

---

### 2. Inputs

All input cells accept non-negative whole numbers (up to 5 digits).

| Section | Field | Description |
|---|---|---|
| **Header** | `PROCESSES` / `RESOURCES` | Grid size (`1–12` processes, `1–10` resources). Click **Rebuild** to apply. |
| **Header** | `LOAD EXAMPLE` `1` `2` `3` | Loads one of three built-in presets and runs `Check safety` immediately. |
| **Header** | `Clear` | Empties all `Total`, `Allocation`, `Max`, and `Vector` boxes so you can enter custom values. |
| **System State** | `TOTAL` (`R0..Rm`) | Total instances of each resource type in the system. |
| **System State** | `ALLOCATION` (`P0..Pn`) | Resources currently held by each process. |
| **System State** | `MAX` (`P0..Pn`) | Maximum total resources each process may ever demand. |
| **Action Card** | `PROCESS` + `VECTOR` | Target process (`P#`) and resource quantities (`R0..Rm`) for **Request** or **Release**. |

**Input constraints (validated live as you type)**:
- `Allocation[p][r] <= Max[p][r]`
- `Max[p][r] <= Total[r]`
- `sum(Allocation[*][r]) <= Total[r]`

Any cell violating a constraint turns red immediately and prevents running the check until corrected.

**Shortcuts**: `Ctrl+Enter`, `F5`, or `Enter` in any matrix cell runs **Check safety**; `Enter` in any `VECTOR` cell runs **Request**.

---

### 3. Output Interpretation

- **Derived values (live)**:
  - `AVAILABLE = Total - sum(Allocation)` — currently free resources (`Work` starts equal to `Available`).
  - `NEED = Max - Allocation` — remaining resources each process still needs to finish.
- **Status Banner** (below the matrix):
  | Badge | Meaning |
  |---|---|
  | `SAFE` | Every process can finish; displays the safe execution sequence (e.g., `P1 -> P3 -> P0 -> P2 -> P4`). |
  | `UNSAFE` | No safe sequence exists; lists the blocked processes that cannot proceed. |
  | `GRANT` | Request passed all 3 checks (`<= Need`, `<= Available`, tentative state safe) and updated `Allocation`, or a `Release` succeeded. |
  | `WAIT` | Request was **not** granted — either insufficient `Available` or granting would create an unsafe state (rolled back; table unchanged). |
  | `ERROR` | Invalid input, `Request > Need` (exceeds maximum claim), all-zero vector, or `Release > Allocation`. |
- **Trace Panel** (right side):
  - Displays `Work = Available = (...)   Finish = [F ... F]`, every `Need <= Work` check (`yes` in green, `no` in red), each `Work + Allocation = new Work` update with `F[p]`, final `Finish` and `Work`, and the final `SAFE` / `UNSAFE` verdict.
  - Click **Clear log** to empty the trace pane.

---

## Built-in Examples (`LOAD EXAMPLE 1 2 3`)

| Button | Grid | Total | Available | Outcome |
|---|---|---|---|---|
| **Example 1** | 5×3 | `(10 5 7)` | `(3 3 2)` | **SAFE** — `P1 -> P3 -> P0 -> P2 -> P4` (classic textbook state) |
| **Example 2** | 4×3 | `(7 5 5)` | `(1 1 1)` | **UNSAFE** — `P0` finishes (`Work = (2 1 1)`), then `P1, P2, P3` are blocked |
| **Example 3** | 4×4 | `(8 6 7 5)` | `(2 2 2 1)` | **SAFE** — `P1 -> P0 -> P2 -> P3` (4-resource system) |

---

## Testing Evidence

Automated suite verification (`python test_bankers.py -v`): **15/15 tests passed (`OK`)**.

| Test Case | Input / Action | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| **TC1 — Safe State (Example 1)** | Load Example 1 (`5×3`, `Total=(10 5 7)`), run **Check safety** | `Available=(3 3 2)`, `SAFE`, sequence `P1 -> P3 -> P0 -> P2 -> P4`, final `Work=(10 5 7)` | `Available=(3 3 2)`, `SAFE`, sequence `P1 -> P3 -> P0 -> P2 -> P4`, final `Work=(10 5 7)` | PASS |
| **TC2 — Unsafe State (Example 2)** | Load Example 2 (`4×3`, `Total=(7 5 5)`), run **Check safety** | `Available=(1 1 1)`, `UNSAFE`, `P0` finishes then `P1, P2, P3` blocked, final `Work=(2 1 1)` | `Available=(1 1 1)`, `UNSAFE`, `P0` finishes then `P1, P2, P3` blocked, final `Work=(2 1 1)` | PASS |
| **TC3 — 4-Resource Safe State (Example 3)** | Load Example 3 (`4×4`, `Total=(8 6 7 5)`), run **Check safety** | `Available=(2 2 2 1)`, `SAFE`, sequence `P1 -> P0 -> P2 -> P3`, final `Work=(8 6 7 5)` | `Available=(2 2 2 1)`, `SAFE`, sequence `P1 -> P0 -> P2 -> P3`, final `Work=(8 6 7 5)` | PASS |
| **TC4 — Request Grant & Release (on Example 1)** | `P1` **Request** `(1 0 2)`, then `P1` **Release** `(1 0 2)` | Request: `GRANT`, `P1 Alloc=(3 0 2)`, `Available=(2 3 0)`, safe `P1 -> P3 -> P0 -> P2 -> P4`. Release: `P1 Alloc=(2 0 0)` | Request: `GRANT`, `P1 Alloc=(3 0 2)`, `Available=(2 3 0)`, safe `P1 -> P3 -> P0 -> P2 -> P4`. Release: `P1 Alloc=(2 0 0)` | PASS |
| **TC5 — Unsafe Request Rollback & Exceeds-Need Error (after TC4 grant)** | `P0` **Request** `(0 2 0)`; then `P3` **Request** `(5 0 0)` | `P0`: `WAIT` (`unsafe, rolled back`, all 5 blocked). `P3`: `ERROR` (`request exceeds the maximum claim`) | `P0`: `WAIT` (`unsafe, rolled back`, blocked `P0..P4`). `P3`: `ERROR` (`request exceeds the maximum claim`) | PASS |

---

## Project Structure

| File | Responsibility |
|---|---|
| `bankers_gui.pyw` | Main entry point — Tkinter desktop GUI (light theme default, 3 built-in examples, live validation, trace viewer) |
| `bankers_algo.py` | Pure validation, `EXAMPLE_STATES`, `derive`, `safety`, `check_request`, `release`, and structured result dataclasses |
| `test_bankers.py` | Standard-library `unittest` suite (15 tests covering algorithm logic, all 3 examples, and GUI integrity) |
