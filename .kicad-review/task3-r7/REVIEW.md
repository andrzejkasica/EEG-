# REVIEW: Round 7 (Task 3: J3 and Y1), 2026-11-18

**Result:** 3/3 PASS. **BOM MPN coverage is 44/44 active lines.**

## Changes
- **Y1:** TXC 7V-8.000MDDQ-T, DigiKey 887-7V-8.000MDDQ-TCT-ND.
  - CL 10 pF, ESR ≤350 Ω, C0 ≤3 pF.
  - Worst-case gmcrit 0.60 mA/V, against the F446 Gm_crit_max of 1 mA/V.
  - Replaces the round-1 rule-of-thumb spec (ESR ≤60 Ω), which no stocked 8 MHz 3225 part meets.
- **C48/C49:** 15p → 10p C0G (CL10C100JB8NNNC, C1634).
- **J3:** MINTRON MTP125-1105S1 (C358687).

## Open
- **DigiKey/consigned list:** U2, U6, U10–U12 and Y1.
- **Bring-up:** confirm HSE start-up across temperature. The firmware should check that HSERDY is set within its timeout.
