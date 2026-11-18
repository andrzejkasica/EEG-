# FIX_LOG: Round 7

## Batch P-R7-1_2_3: APPLIED
- Lock check passed. Snapshot: `snapshots/P-R7-1_2_3/`.
- Pre-checks all passed:
  - C48 and C49 were 15p C0G / CL10C150JB8NNNC / C1644.
  - Y1 had CL 12pF, ESR <=60R and C0 <=3pF, with no MPN or LCSC.
  - J3 had no MPN.
- **Command:** EP on stm32.kicad_sch with `scripts/upd_stm32.json`, dry run then real. Result: `Done: 15 properties changed (9 updated, 6 added)`.
- **P-R7-1 Y1:**
  - CL 12pF → 10pF; ESR <=60R → <=350R; Datasheet → the TXC URL.
  - Added MPN 7V-8.000MDDQ-T, Manufacturer TXC, and BOM Comments.
  - C0 unchanged.
- **P-R7-2 C48/C49:** Value 15p C0G → 10p C0G; MPN → CL10C100JB8NNNC; LCSC C1644 → C1634.
- **P-R7-3 J3:** added MPN MTP125-1105S1, Manufacturer MINTRON, LCSC C358687.
- **Diff:** only the property lines of these 4 symbols changed (+57 / −9 lines). The other sheets are byte-identical.
