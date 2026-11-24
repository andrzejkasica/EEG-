# KiCad Review Loop: STATE (Task 4.1, board setup)

- **Phase:** closed. 6/6 PASS; N-1..N-7 in the plan (user approved plan text and commit, 2026-11-24).
- **Iteration:** 1 of 3
- **Base commit:** `70db6b7`
- **Plan:** `docs/superpowers/plans/2026-11-18-task4-pcb-layout.md`, Task 1.
- **Review by the Orchestrator** (as in task3-r7). All tests ran on a scratch copy, with `kicad-cli` 9.0.9.

## Approvals (user, 2026-11-24, via chat)
- Task 4 plan defaults: 80 x 60 mm and connector edges, barrier x=121 / 6 mm band, U7 slot 1 x 9 mm.
- APPROVED: P-41-1, P-41-2, P-41-3, P-41-4, P-41-5, P-41-6 ("approve all").
- U1 move: user said revert. Done (`git checkout`; copy in `snapshots/pre-revert/`).
- KiCad closed by the user; confirmed by process list.

## Tool notes
- `pcbnew.LoadBoard` segfaults here (system python and the MCP venv), so do not rely on the SWIG backend.
- MCP `is_dirty` says nothing about the GUI unless a board is loaded in the MCP session.
- 2026-11-24 20:27: the user's GUI saved a move of U1 (88.825,75.25) -> (55.75,57.175). Reverted on user request.

## USB impedance (90 ohm diff, outer layer over In1, JLC04161H-7628)
- JLCPCB inputs (jlcpcb.com/impedance): prepreg 0.2104 mm Dk 4.4, outer Cu 0.035 mm, mask C1/C2 1.2/0.6 mil Dk 3.8. Top width = base - 0.7 mil (calculator guide, which uses 1.6 mil outer Cu).
- JLCPCB's own calculator is JavaScript-only and was NOT run. Values below are from `scripts/impedance_fd.py` (2D field solver; within about 1% of Hammerstad-Jensen on single lines).
- **Proposed: width 0.28 mm, gap 0.20 mm** -> 91.3 ohm (35 um Cu) / 90.2 ohm (1.6 mil Cu).
- Alternative: 0.24 / 0.15 mm -> 90.9 / 89.5 ohm.
