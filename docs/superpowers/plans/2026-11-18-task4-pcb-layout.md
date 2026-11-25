# Task 4: PCB Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. In this project every task below runs as one **kicad-review-loop** round: Reviewer, then Fixer plan, then per-fix user approval, then Fixer apply, then a fresh Verifier. Round folders are `.kicad-review/task4-<n>/`.

**Goal:** Take `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb` from a synced, unplaced 2-layer board to a fully routed 4-layer board. It must have a clean isolation barrier, 0 DRC errors, 0 unconnected items, and no blocking findings from the kicad-happy PCB, cross-domain or EMC analyzers.

**Architecture:**
- **Phase:** USB only (no wireless this phase).
- **Two copper domains split by a vertical barrier:**
  - the USB/primary side on the left (nets in netclass `PRI`);
  - the isolated patient side on the right (everything else).
- **What crosses the barrier:** only U9 (ADuM3160) and U7 (IF0505S-2WR3) bridge it, plus a milled slot under U7.
- **Signal flow, right to left:** electrodes (J4, right edge) → ESD and input filters → ADS1299 → STM32 → barrier → USB-C (left edge).

**Tech Stack:** KiCad 9.0.9 (kicad-cli, Pcbnew GUI), KiCAD-MCP-Server (IPC backend), kicad-happy analyzers (`analyze_pcb.py`, `cross_analysis.py`, `analyze_emc.py`), JLCPCB 4-layer fab.

**Spec:** the agreed defaults in chat (2026-11-18), plus these documents:
- `docs/ORDERING_AND_DECISIONS.md` (sections 2.1 and 2.2)
- `.kicad-review/task3/MANUAL_ACTIONS.md` (M-T3-1, M-T3-5)
- master plan `docs/superpowers/plans/2026-10-23-eeg-board-completion.md`, Task 4

## Global Constraints

- **Paths:**
  - PCB: `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb`
  - project file: `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pro`
  - custom rules: `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_dru`
- **Coordinates:** all coordinates are KiCad board coordinates in mm.
  - The board outline is the rectangle (100,100)–(180,160), i.e. 80 × 60 mm, with 1 mm corner radius allowed.
  - The barrier centre line is **x = 121**.
- **Stackup:** 4 layers, JLCPCB **JLC04161H-7628**, 1.6 mm.
  - F.Cu: signals and all SMD parts
  - In1.Cu: ground planes
  - In2.Cu: power pours
  - B.Cu: signals, no components
- **Assembly:** single-sided, all parts on F.Cu. U7 is through-hole.
- **Barrier rules:**
  - Between any `PRI` copper and any other copper: clearance ≥ 6.0 mm and creepage ≥ 6.0 mm, on every layer.
  - **Only exceptions**, both at U7:
    - U7's own pads (2↔4): clearance ≥ 3.4 mm. Creepage there is restored to ≥ 6 mm by the slot.
    - Tracks inside the `U7_ESCAPE` rule area against U7 pads: clearance ≥ 4.8 mm (tracks only; vias and zones stay at 6 mm).
    - **Amendment 2026-11-25 (user decision, option A):** `U7_ESCAPE` also covers a strip x 116.9–117.6, y 138.2–142.7 (L-shape). U7.2 has no straight escape because pin 1 (+5V_PRI) sits 1.04 mm west of it, so its `GND_PRI` track runs west to x = 117.2 and north to y = 138.4. There it is 5.4 mm (not 6 mm) from U7.4; creepage stays > 6 mm because the path goes around the slot.
  - No zone, track, via or Y-capacitor may cross x = 118…124.
- **Netclass `PRI`:** exactly these 11 nets:
  - `+5V_PRI`, `GND_PRI`
  - `/USBC/D+`, `/USBC/D-`, `/USBC/UD+`, `/USBC/UD-`
  - `/USBC/VDD1_ISO1`
  - `Net-(J1-CC1)`, `Net-(J1-CC2)`
  - `Net-(U9-UD+)`, `Net-(U9-UD-)`
- **Primary-side parts** (left of the barrier): J1, U8, R7, R8, R21, R22, C30, C50, C51, C53, plus U9 pins 1–8 and U7 pins 1–2.
- **Netclasses:**

  | Netclass | Track | Clearance | Notes |
  |---|---|---|---|
  | Default | 0.20 mm | 0.15 mm | |
  | `Power` | 0.40 mm | 0.20 mm | `+5V`, `+5V_PRI`, `/POWER_SUPPLY/5V_REG`, `/POWER_SUPPLY/5V_L1`, `+3V3`, `+2V5`, `-2V5`, `-5V`, `GND`, `GND_PRI` |
  | USB diff | from the JLCPCB impedance calculator | | 90 Ω differential, F.Cu over In1.Cu, for JLC04161H-7628 |

- **Vias:** 0.3 mm drill, 0.6 mm pad.
- **Do not change the schematic.** Values, footprints and nets are frozen (see `docs/ORDERING_AND_DECISIONS.md`). If the layout seems to need a schematic change, stop and raise it with the user.
- **Locks:** before any MCP write, there must be no `~EEG_Kicad_Project.kicad_pcb.lck` and no Pcbnew open with unsaved edits (`mcp__kicad__is_dirty` false). F8 and GUI work are the user's.
- **DRC command** used by every verification step:
  `kicad-cli pcb drc --schematic-parity --severity-all --format json -o <out>.json hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb`

- **Barrier checks** (every verification step from Task 2 on; DRC alone is not enough):
  - **Canary (N-1):** a broken `.kicad_dru` makes `kicad-cli` drop all custom rules silently. On a scratch copy, remove the U7 slot and expect a creepage error (3.58 mm, U7 2–4); add a `GND` track near a PRI pad and expect an `isolation_clearance` error. If either is missing, the rules are not active and the DRC result is void.
  - **Side check (N-3):** DRC clearance is per layer. Parse the `.kicad_pcb`: all PRI copper has x ≤ 118 and all other copper has x ≥ 124, on every layer, with filled zone polygons. Exceptions: U7/U9 pads; J1's no-net pads on the left.
  - **No no-net zones (N-5):** every copper zone has a net. Rule areas are the only exception.

## Review Focus

1. **The barrier is silently bridged** by a zone fill, via, track or mounting hole. Expected: any PRI-to-isolated copper closer than 6 mm on the same layer is a DRC error, apart from the two U7 exceptions in Global Constraints. Pinned by the `.kicad_dru` rules (Task 1) and by DRC in every later task.
2. **U9 or U7 is rotated wrong**, putting primary pins on the isolated side. Expected: every PRI pad has x < 121 and every other pad has x > 121. Pinned by the pad-side check in Task 2.
3. **A decoupling cap has a via or a long trace between it and its IC pin.** Expected: each IC supply pin has its cap within 3 mm on F.Cu. Pinned by the decoupling check in Task 2 (placement) and Task 4 (routing).
4. **A USB pair runs over the wrong ground or crosses the plane gap.** Expected: the UD±/D± pair runs entirely over the In1.Cu `GND_PRI` pour, and the DD± pair over `GND`. Pinned by the return-path check in Task 4.
5. **The charge pump (U2) or U7 switching noise couples into the analog inputs.** Expected: U2 and U7 are ≥ 25 mm from U3 and from J4, and no power track runs between J4 and U3. Pinned by the distance check in Task 2.

---

### Task 1: Board setup — F8 refresh, 4-layer stackup, outline, holes, rules

**Files:**
- Modify: `EEG_Kicad_Project.kicad_pcb` (stackup, Edge.Cuts, holes)
- Modify: `EEG_Kicad_Project.kicad_pro` (netclasses, assignments, design rules)
- Create: `EEG_Kicad_Project.kicad_dru`

**Interfaces:**
- **Produces for later tasks:**
  - netclass names `PRI`, `Power` and `USB` (the diff class);
  - the barrier rule names `isolation_clearance`, `isolation_creepage`, `u7_internal`, `u7_escape_sec` and `u7_escape_pri`;
  - the barrier band x 118…124;
  - mounting holes H1–H4.

- [x] **Step 1 (user):** F8 in Pcbnew, so the board picks up the C48/C49 `10p C0G` and Y1 field changes. Save.
  - Check: DRC `schematic_parity` is empty.
- [x] **Step 2:** Get the 90 Ω differential width and gap from the JLCPCB impedance calculator: JLC04161H-7628, outer layer, reference In1.Cu, 1 oz.
  - Record both values in `.kicad-review/task4-1/STATE.md`.
  - Result: **0.28 mm width, 0.20 mm gap** (90–91 Ω, own field solver with JLCPCB's stackup; confirm in the JLCPCB calculator before ordering).
- [x] **Step 3:** Set the stackup to 4 copper layers.
  - Use `mcp__kicad__add_layer`/`set_stackup_layer`, or the GUI in Board Setup → Physical Stackup if the tools can't do it.
  - Dielectric values: JLC04161H-7628.
  - Board thickness: 1.6 mm.
- [x] **Step 4:** Draw the outline (100,100)–(180,160) with `mcp__kicad__add_board_outline`.
- [x] **Step 5:** Add 4 NPTH mounting holes, `MountingHole:MountingHole_3.2mm_M3` (no pad, no net), as H1–H4 at (104,104), (176,104), (104,156) and (176,156). Set `board_only` (otherwise 4 parity issues) and lock them.
- [x] **Step 6:** Set up the netclasses in the `.kicad_pro`.
  - Create `PRI`, `Power` and `USB` (diff).
  - Assign them by exact net name, as listed in Global Constraints.
  - Defaults: 0.20 mm track, 0.15 mm clearance; via 0.3 / 0.6 mm.
- [x] **Step 7:** Write `EEG_Kicad_Project.kicad_dru`:
  ```
  (version 1)
  # PRI copper vs everything else, incl. no-net copper. J1 is wholly primary; its A8/B8 pads have no net.
  (rule "isolation_clearance" (constraint clearance (min 6mm))
    (condition "A.hasNetclass('PRI') && !B.hasNetclass('PRI') && !B.memberOfFootprint('J1')"))
  # Creepage conditions may only use net properties: KiCad evaluates them per net, not per item.
  (rule "isolation_creepage" (constraint creepage (min 6mm))
    (condition "A.hasNetclass('PRI') && !B.hasNetclass('PRI') && B.NetName != ''"))
  (rule "u7_internal" (constraint clearance (min 3.4mm))
    (condition "A.memberOfFootprint('U7') && B.memberOfFootprint('U7') && A.hasNetclass('PRI') && !B.hasNetclass('PRI')"))
  (rule "u7_escape_sec" (constraint clearance (min 4.8mm))
    (condition "A.memberOfFootprint('U7') && A.hasNetclass('PRI') && B.Type == 'Track' && !B.hasNetclass('PRI') && B.intersectsArea('U7_ESCAPE')"))
  (rule "u7_escape_pri" (constraint clearance (min 4.8mm))
    (condition "A.memberOfFootprint('U7') && !A.hasNetclass('PRI') && B.Type == 'Track' && B.hasNetclass('PRI') && B.intersectsArea('U7_ESCAPE')"))
  ```
  KiCad applies the later rule with priority. Corrected 2026-11-24 after scratch-board tests (`.kicad-review/task4-1/FINDINGS.md`, F-41-1/2/3). The `u7_escape_*` rules do nothing until the `U7_ESCAPE` rule area exists (Task 2 Step 3).
- [x] **Step 8 (verify):** Run DRC.
  - Expected: no `invalid_outline` and no rule-syntax errors.
  - Isolation `clearance`/`creepage` errors and `copper_edge_clearance` errors from unplaced parts are expected until Task 2, but none between two pads of the same footprint.
  - 12 `silk_edge_clearance` warnings are expected (2 from the H1/H2 texts, 10 from unplaced D1, D2, D4 and Y1).
  - One J1 `lib_footprint_mismatch` warning is expected (library NPTH pads are `F&B.Cu`, board `*.Cu`).
  - `unconnected_items` is still about 363, because nothing is routed yet.
  - `schematic_parity` is 0.
  - `kicad-cli pcb export gerbers` for In1/In2 succeeds, which confirms the 4-layer stack.
- [x] **Step 9:** Commit:
  `git commit -m "Task 4.1: 4-layer stackup, outline, holes, netclasses, isolation rules"`

### Task 2: Placement

**Files:**
- Modify: `EEG_Kicad_Project.kicad_pcb` (footprint positions and rotations, the U7 slot, silkscreen)

**Interfaces:**
- **Consumes:** the Task 1 outline, barrier band and netclasses.
- **Produces:** fixed positions of U3, U1, U9, U7, J1 and J4. Routing in Tasks 3–5 assumes these don't move.

**Regions** (x and y ranges in mm; grouping by schematic sheet, with the overrides below):

| Group | Parts | Region |
|---|---|---|
| Primary | J1, U8, R7, R8, R21, R22, C30, C50, C51, C53 | x 101–117. J1 is on the left edge at y ≈ 130, with the receptacle opening flush with x = 100. |
| Barrier | U9 at (121, 116), rotated so pins 1–8 are at x < 121. U7 with its pin row along x, pin 1 leftmost, and the pin 2/4 midpoint at (121, 142): pads 1 / 2 / 4 / 6 at x 115.92 / 118.46 / 123.54 / 128.62. C52, R23 and R24 sit just right of U9; C73 at U7 pins 4/6; R43 near C73. | |
| Power (/POWER_SUPPLY/ minus U7, C53, C73, R43) | U2, U4, U5, U6, L1–L4, D3, R41, C10–C29, TP8, TP9 | x 126–148, y 136–158. **U2 ≥ 25 mm from U3.** |
| MCU (/STM32/) | U1 at about (137, 120); Y1, C48 and C49 within 5 mm of U1 pins 5/6; J3, J2 and J5 along the top edge at y ≈ 103, x 128–172; SW1, JP1, LEDs, TP1–6 | x 125–150, y 102–134 |
| AFE | U3 at about (158, 130); C31–C47 at their pins; C41, C43 and TP7 | x 150–166 |
| Input | J4 vertical on the right edge at x ≈ 177, y ≈ 130, pin 1 at the top; U10–U12, R25–R33, C55–C72, R34, R35, C63 between J4 and U3 | x 166–179 |

R9–R18 and R38–R40 (pulls on the ADS1299 control lines) go between U3 and U1.

- [ ] **Step 1:** Run the batch placement with `mcp__kicad__batch_move_components`, using the regions and rotations above.
  - Decoupling caps go on F.Cu, ≤ 3 mm from the supply pin they serve. Use `analog_in`/`stm32` sheet pairings, or the analyzer DC-DET pairing.
- [ ] **Step 2:** Add the U7 slot on Edge.Cuts: an oval 1.0 mm wide and 9.0 mm long, centred at (121, 142) and oriented along y, i.e. perpendicular to the pin row. Clear of every pad edge by ≥ 1.0 mm.
- [ ] **Step 3:** Add a keep-out rule area on all copper layers covering x 118–124, y 100–160. It blocks tracks, vias and zones but **not** footprints or pads.
  - Also add a rule area named exactly `U7_ESCAPE` (all copper layers, everything allowed) over x 116.9–125.1, y 141.3–142.7. Tracks to U7.2 must end at x ≤ 117.75 and tracks to U7.4 at x ≥ 124.25, so they stay outside the band. Leave with one straight segment until 6 mm from the opposite U7 pads: a second segment is checked at 6 mm (N-6).
  - DRC clearance is per layer, so this keep-out is what keeps the inner layers clear.
- [ ] **Step 3b:** Add a circular rule area, radius 4 mm, around each of H1–H4 on all copper layers (no tracks, vias or pours), so no pour ends up under a screw head and a metal chassis cannot bridge the barrier.
- [ ] **Step 4:** Add a U7 body keep-out: no other part or copper within 1.5 mm of the 19.65 × 7.0 mm body outline, on the side away from the pins (M-T3-1).
- [ ] **Step 5:** Add silkscreen (and hide the H1–H4 reference texts: H1/H2 are off the board, N-4):
  - J4 pin labels: CH1…CH8, REF, BIAS. Check the pin-to-net map from the netlist (E_CH1…E_CH8, E_REF, E_BIAS).
  - "ISOLATION BARRIER — no copper", along x = 121.
  - The J2/J3 warning "Patient side: no mains-powered debug with electrodes attached".
- [ ] **Step 6 (verify): pad-side check.** For every pad, compare its x with 121 using its netclass (from `mcp__kicad__get_pads`).
  - Expected: all PRI pads have x < 121 and all non-PRI pads have x > 121. Only U9 and U7 have pads on both sides.
- [ ] **Step 7 (verify): distance check.**
  - Centre-to-centre distance from U2 to U3 ≥ 25 mm, and from U7 to U3 ≥ 25 mm.
  - Each IC supply pin has its decoupling cap ≤ 3 mm away (analyzer DC-DET distances, `analyze_pcb.py`).
  - Accepted exceptions 2026-11-24 (F-42-3, centre to centre): U3 AVSS pins 20/23/25/32/57/58 ≤ 3.5 mm; U3 VCAP1–C43 5.2 mm; U1 NRST–C7 6.0 mm; U7.1–C53 3.1 mm; U9.12/13/14 (strap pins on the VDD2 net; C52 is 1.5 mm from pin 16) 5.4/4.3/3.3 mm.
- [ ] **Step 8 (verify):** Run DRC.
  - Expected: `courtyards_overlap` 0, `items_not_allowed` 0, `clearance` 0, `creepage` 0.
  - No `PRI` vs non-PRI violation.
  - Barrier checks from Global Constraints pass (canary, side check, no no-net zones).
  - Band check: no track, via or zone on any copper layer within x 118–124 (parse the `.kicad_pcb`).
- [ ] **Step 9 (user):** Fine-tune the placement in Pcbnew, keeping the fixed parts U3, U1, U9, U7, J1 and J4. Save, then re-run Steps 6–8.
- [ ] **Step 10:** Commit:
  `git commit -m "Task 4.2: placement with isolation barrier and U7 slot"`

### Task 3: Ground planes and power pours

**Files:**
- Modify: `EEG_Kicad_Project.kicad_pcb` (zones)

**Interfaces:**
- **Consumes:** Task 2 placement and the barrier keep-out.
- **Produces:** the zones `In1_GND_PRI`, `In1_GND`, `In2_5V_PRI`, `In2_PWR_*` and `F/B_GND`. Routing assumes they exist.

- [ ] **Step 1:** In1.Cu: add a `GND_PRI` zone over x 100–118 and a `GND` zone over x 124–180. Each covers the full height of the board. Near U7 the fill must stay ≥ 6 mm from the opposite pads (`GND`: x ≥ 125.21 at y = 142; mirrored for `GND_PRI`), so U7.2 and U7.4 connect by their escape tracks (N-6).
- [ ] **Step 2:** In2.Cu:
  - left side: a `+5V_PRI` zone over x 100–118;
  - right side: a `+3V3` pour under the MCU region;
  - a `+5V` pour under the power region;
  - `+2V5` and `-2V5` pours under U3 and the AFE caps only, so the analog supply never shares area with the digital `+3V3`.
- [ ] **Step 3:** Add F.Cu and B.Cu `GND` and `GND_PRI` fills in free space, each on its own side of the keep-out, stitched to In1 with vias at ≤ 5 mm pitch along the board edges and around U3.
- [ ] **Step 4:** Route the wide power tracks (netclass `Power`):
  - VBUS → U8 → U7.1
  - U7.6 → L1 → U2/U4/U5
  - U2 → L2 → U6
  - U4 → L3 → `+2V5`
  - D3/U6 → L4 → `-2V5`
- [ ] **Step 5:** Refill zones. Use `mcp__kicad__refill_zones`, which needs explicit approval, or have the user press **B**.
- [ ] **Step 6 (verify):** Run DRC.
  - Expected: no `PRI`/non-PRI clearance or creepage error, no zone in 118–124, `starved_thermal` 0 (it is an error in this project, N-7), and `isolated_copper` only as a warning.
  - Barrier checks from Global Constraints pass (canary, side check, no no-net zones).
  - The pad-side check from Task 2 Step 6 and the band check from Task 2 Step 8 still pass, using the **filled** zone polygons.
- [ ] **Step 7:** Commit:
  `git commit -m "Task 4.3: ground planes, power pours and supply routing"`

### Task 4: Critical signal routing

**Files:**
- Modify: `EEG_Kicad_Project.kicad_pcb` (tracks)

**Interfaces:**
- **Consumes:** the Task 3 planes.
- **Produces:** routed USB, clock, SPI and analog nets. Task 5 must not reroute them.

- [ ] **Step 1: USB pairs** on F.Cu, with the Task 1 width and gap.
  - Primary pair: J1 D± → U8 → R22/R21 → U9.7/U9.6 (`/USBC/D±`, `/USBC/UD±`, `Net-(U9-UD±)`), over In1 `GND_PRI` only.
  - Isolated pair: U9.10/U9.11 → R23/R24 → U1.45/U1.44 (`Net-(U9-DD±)`, `USB_OTG_FS_DP/DM`), over In1 `GND` only.
  - **U8 channels swapped in the schematic (2026-11-24, user decision; `.kicad-review/task4-2/`):** U8.1 = D−, U8.3 = D+, U8.4 = UD+, U8.6 = UD−. With J1 rotated 270° the order top to bottom is then the same at J1, U8, R21/R22 and U9.6/U9.7, so no D±/UD± line has to cross another.
  - The only crossing left is inherent to the connector: J1's contacts run D−, D+, D−, D+, so one pair needs one short B.Cu tie hop (via, B.Cu over In1 `GND_PRI`, via), left of x = 118 and close to J1 (space: x 107.9–109.8). Keep the pair length-matched.
  - Skew within each pair ≤ 0.5 mm.
  - `USB_OTG_FS_DP/DM` don't follow KiCad's +/− naming, so route them as a matched pair by hand or with `mcp__kicad__route_differential_pair`, with an explicit pair.
- [ ] **Step 2: Crystal.** Route Y1–C48/C49–U1.5/6 on F.Cu with no vias, as short as possible, with a `GND` guard pour around it.
- [ ] **Step 3: SPI and control.** Route U1 ↔ U3 (SCLK, DIN, DOUT, CS, DRDY, START, RESET, PWDN) on F.Cu/B.Cu, keeping it short and away from the input region (x > 166).
- [ ] **Step 4: Analog inputs.** Route J4 → U10–U12 → R25–R33 → C55–C62 → U3 IN1P–IN8P, SRB1, BIAS.
  - Keep all channels symmetric and on F.Cu over the In1 `GND` plane. Exception (F-42-2, accepted 2026-11-24): the U10–U12 pin order is mirrored relative to J4, so short E_CHx/E_REF/E_BIAS stubs to the ESD parts may use B.Cu.
  - No digital or power track may cross under them on In2 or B.Cu.
- [ ] **Step 5 (verify): return path.**
  - Run `python3 /home/andrzej/.claude/plugins/marketplaces/kicad-happy/skills/kicad/scripts/analyze_pcb.py hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb --full --schematic hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_sch --stage layout -o .kicad-review/task4-4/analysis/pcb.json`.
  - Expected: no return-path or plane-split finding on the USB and crystal nets.
  - The USB pair skew is reported ≤ 0.5 mm.
- [ ] **Step 6 (verify):** Run DRC.
  - Expected: 0 errors on the routed nets, and no diff-pair gap or skew violations.
  - Barrier checks from Global Constraints pass (canary, side check, no no-net zones).
- [ ] **Step 7:** Commit:
  `git commit -m "Task 4.4: USB, crystal, SPI and analog input routing"`

### Task 5: Remaining routing

**Files:**
- Modify: `EEG_Kicad_Project.kicad_pcb`

- [ ] **Step 1:** Route the rest: LEDs, headers, pulls, test points, BOOT0.
  - Do it via MCP route tools, or with Freerouting (`mcp__kicad__autoroute`) **only for the digital nets on the isolated side, and only with explicit approval.**
  - Lock the Task 4 tracks first.
- [ ] **Step 2:** Refill zones (approved MCP call, or the user presses B).
- [ ] **Step 3 (verify):** Run DRC.
  - **Expected: 0 errors and 0 `unconnected_items`.**
  - Barrier checks from Global Constraints pass (canary, side check, no no-net zones).
  - Warnings only from the accepted silkscreen classes.
  - `schematic_parity` 0.
- [ ] **Step 4:** Commit:
  `git commit -m "Task 4.5: complete routing"`

### Task 6: Layout verification and close-out

**Files:**
- Create: `.kicad-review/task4-6/` (analysis and REVIEW)
- Modify: `docs/superpowers/plans/2026-10-23-eeg-board-completion.md` (Task 4 checkboxes)
- Modify: `docs/ORDERING_AND_DECISIONS.md` (a layout section: stackup, impedance values, barrier distances)

- [ ] **Step 1:** Run `analyze_pcb.py --full --stage pre_fab` and `cross_analysis.py`.
  - Expected: no `CC-001`, `EG-001`, `DA-001` or `XV-00x` findings.
  - IB-DET not naming U7 is a known false positive.
- [ ] **Step 2:** Run `python3 /home/andrzej/.claude/plugins/marketplaces/kicad-happy/skills/emc/scripts/analyze_emc.py` on the board.
  - Expected: no CRITICAL findings on the barrier, the U2/U7 switching harmonics or the USB pair skew.
- [ ] **Step 3:** Run the final DRC: 0 errors, 0 unconnected, 0 parity issues.
  - Barrier checks from Global Constraints pass (canary, side check, no no-net zones).
- [ ] **Step 4:** Render the 3D view and a PDF of each copper layer (`kicad-cli pcb export pdf`) and check them by eye with the user.
  - In particular: no copper in x 118–124 on any layer, and the U7 slot is present.
- [ ] **Step 5:** Tick the master plan Task 4 steps and add the layout section to `docs/ORDERING_AND_DECISIONS.md`.
- [ ] **Step 6:** Commit:
  `git commit -m "Task 4: complete PCB layout and routing"`
