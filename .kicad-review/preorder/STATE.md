# KiCad Review Loop: STATE (pre-order round, 2026-12-02)

- **Mode:** Pre-fab check (Phases 0, 1, 6). Fixes only after per-ID user approval (Phases 2–5 then run for approved IDs only).
- **Phase:** 6 (REVIEW.md written 2026-12-02; PO-003 E_BIAS via fixed by the user at 21:08 and verified). Phase 1 result: CRITICAL 0, HIGH 0, MEDIUM 3 (PO-001, PO-002, PO-010 firmware), LOW 3, INFO 4. Only PO-003 is mcp-approval; awaiting the user's decision. No fixes approved or applied.
- **Iteration:** 1 of max 3.
- **Paused 2026-12-02 ~21:45 at the user's request.** Resume from REVIEW.md's last update (21:35): RESET via move, optional GND via, revision, then re-check and regenerate fab files.
- **Handoff folder for this round:** `.kicad-review/preorder/` (BASELINE.md, FINDINGS.md, analysis/ go here). Earlier rounds' files in `.kicad-review/` and its subfolders are history; read them for context only.

## Project
- Repo: `/home/andrzej/Documents/Repos/EEG-`, branch `task2-schematic-gaps` (merged to main at 21ecaf9).
- Project: `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pro`; root sheet `EEG_Kicad_Project.kicad_sch`, sheets `analog_in`, `stm32`, `power`, `usb`.
- PCB: `EEG_Kicad_Project.kicad_pcb`, saved 2026-12-02 20:17 by the user with zones refilled (D+/D- widened 0.2 → 0.28 mm). Uncommitted.
- Fab files: `hardware/fab/` (EEG_gerbers.zip, EEG_JLC_BOM.csv, EEG_JLC_CPL.csv, EEG_HAND_SOLDER.csv, jlc_bom_cpl.py). **They are from 2026-11-29 and predate the D+/D- change: stale but otherwise representative.**
- Fab target: JLCPCB 4-layer 1.6 mm, Economic PCBA top-side SMD only; user hand-solders 32 parts (bottom side, THT, U3, J1, U2, U6, Y1).
- Working tree dirty with the user's own work (board, docs, firmware DFU files). Review is read-only, so no checkpoint commit is needed.

## Tooling
- KiCad 9 GUI is OPEN (pid 11917). Do not write design files.
- **Run kicad-cli only on a scratch copy** of `hardware/EEG_Kicad_Project/` (it rewrites `.kicad_pro`). Scratch: `/tmp/claude-1000/-home-andrzej-Documents-Repos-EEG-/cd62b767-d8e8-4247-a37d-0cfef398cfd4/scratchpad/`.
- kicad-cli DRC cannot refill zones: run it on the saved file (zones were refilled at 20:17).
- pcbnew Python and MCP `open_board` segfault on this machine. Prefer kicad-cli plus kicad-happy scripts and direct file parsing.
- kicad-happy scripts: `/home/andrzej/.claude/plugins/marketplaces/kicad-happy/skills/kicad/scripts/` (`analyze_schematic.py`, `analyze_pcb.py`, `analyze_gerbers.py`, `fab_release_gate.py`, `cross_analysis.py`). Other skills: `emc`, `jlcpcb`, `bom`, `datasheets`, `spice`.
- JLC parts DB (catalog 2026-12-01): `/home/andrzej/.local/share/kicad-mcp/jlcpcb_parts.db` (table `components`).
- Datasheets: `docs/datasheets/`.

## Must-read context
- `docs/REVIEW_HANDOFF.md`, `docs/ORDERING_AND_DECISIONS.md` (decision log; decisions there are NOT findings unless evidence shows they are wrong), `~/.claude/skills/pcb-design-guide/lessons.md`.

## Known non-issues (verified 2026-12-02; do not raise)
- DRC on the saved board: 0 errors, 0 unconnected, 0 parity. Remaining 6 are excluded: 5 `lib_footprint_mismatch` (J1, U10–U12, TP6) and U7 `silk_edge_clearance`.
- Schematic MPN/LCSC vs BOM/hand-solder CSVs: 0 mismatches. C64–C72, R43 DNP by design.
- GND/GNDA merged on purpose. USB full speed only, no impedance control (decided 2026-11-29). R21–R24 24 Ω are the USB termination.
- Fab files stale because of the D+/D- change: already known; raise only other staleness.
