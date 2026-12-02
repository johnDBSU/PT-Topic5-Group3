# Banker's Algorithm

A deadlock avoidance simulator written in Python with a Tkinter desktop GUI.

*Topic 5 - Group 3*

Enter the system's resources and each process's allocation and maximum claim. The simulator validates all state invariants, computes `Need` and `Available`, checks whether the state is safe, and evaluates resource requests and releases with step-by-step traces.

## Requirements

- Python 3.12+ with Tkinter (no external packages)

## Run

From the project folder:

```bash
pythonw bankers_gui.pyw                   # GUI (light theme by default, no console)
pythonw bankers_gui.pyw --theme dark      # GUI (dark theme)
python test_bankers.py -v                 # Automated test suite
```

## Controls

| Control | Action |
|---|---|
| `Rebuild` | Resize the grid (1–12 processes, 1–10 resources) while keeping overlapping values |
| `Load example` | Load the 5-process, 3-resource textbook example and run the safety check |
| `Clear` | Clear all input boxes (`Total`, `Allocation`, `Max`, and `Vector`) |
| `Check safety` | Run the safety algorithm (`Ctrl+Enter` or `F5`) |
| `Request` | Evaluate a resource request for the selected process (`Enter` in vector fields) |
| `Release` | Return specified resources held by the selected process |
| `Dark theme` / `Light theme` | Switch live between light and dark palettes |
| `Clear log` | Clear the trace pane |

`Need`, `Available`, and cell-level constraint violations (`Allocation > Max`, `Max > Total`, `sum(Allocation) > Total`) update live as cells are edited. The matrix viewport scrolls automatically (scrollbars, mouse wheel, and `Shift` + wheel) when larger than the panel.

## Request results

| Result | Meaning |
|---|---|
| `GRANT` | Request fits `Need` and `Available`, and the tentative state is safe |
| `WAIT` | Insufficient `Available`, or granting would leave an unsafe state (rolled back) |
| `ERROR` | Request exceeds `Need`, is all-zero, or has invalid values/process ID |

## Example

Total is `10 5 7`.

| Process | Allocation | Max | Need |
|---|---|---|---|
| P0 | 0 1 0 | 7 5 3 | 7 4 3 |
| P1 | 2 0 0 | 3 2 2 | 1 2 2 |
| P2 | 3 0 2 | 9 0 2 | 6 0 0 |
| P3 | 2 1 1 | 2 2 2 | 0 1 1 |
| P4 | 0 0 2 | 4 3 3 | 4 3 1 |

Available is `3 3 2`. Safe sequence: `P1 -> P3 -> P0 -> P2 -> P4`.

Requests in order:

| Process | Request | Result |
|---|---|---|
| P1 | 1 0 2 | `GRANT` |
| P4 | 3 3 0 | `WAIT` - not enough Available |
| P0 | 0 2 0 | `WAIT` - unsafe, rolled back |
| P3 | 5 0 0 | `ERROR` - exceeds maximum claim |

## Project structure

| File | Responsibility |
|---|---|
| `bankers_gui.pyw` | Main entry point — Tkinter desktop GUI (light theme default, live validation, trace viewer) |
| `bankers_algo.py` | Pure validation, `derive`, `safety`, `check_request`, `release`, and structured result dataclasses |
| `test_bankers.py` | Standard-library `unittest` suite covering algorithm logic and GUI checks |
