# Health Claims Development & IBNR Reserving Model (Simulated Data)

An end-to-end reserving exercise for a simulated group medical insurance book
(accident years 2018-2025, valued at 31-Dec-2025, amounts in INR).

**All data is simulated.** No real insurer or claimant data is used. The simulation lets the
reserving methods be tested against the true ultimate cost, which is never available in real life.

## What it does

1. **Simulates** ~84,000 claim records (5 claim types, reporting and payment delays, medical inflation, premium growth).
2. **Checks and cleans** the extract: duplicate claim IDs, missing claim types, payment dates before report dates. Cleaned row count is reconciled to a control total.
3. **Builds triangles**: cumulative paid, incurred (paid + case estimates) and reported claim counts.
4. **Reserves** with chain-ladder (paid and incurred) and Bornhuetter-Ferguson, in Python and in an Excel workbook with live formulas.
5. **Analyses trends**: frequency, severity, pure premium and loss ratio, with counts developed to ultimate.
6. **Validates** each method against the simulated true ultimate.
7. **Reconciles to the prior valuation** (2024 vs 2025): actual vs expected emergence, and the change in ultimates split into an experience effect and a factor-update effect (zero residual).

## Key results (simulation seed 2026)

| Item | Result |
|---|---|
| Reported incurred / paid | INR 1,001.6m / INR 900.0m |
| Case reserve | INR 101.6m |
| IBNR (chain-ladder incurred) | INR 25.7m (INR 2.57 crore) |
| Total unpaid (chain-ladder incurred) | INR 127.3m |
| Total ultimate error vs true: CL paid / CL incurred / BF | -0.75% / +0.31% / +0.21% |
| Latest accident year (2025) error: CL paid / CL incurred / BF | -3.2% / +1.1% / +0.6% |
| Trend (2018-2025 CAGR): frequency / severity / pure premium | +1.2% / +7.5% / +8.8% |
| Premium per member CAGR | +6.0% (so loss ratios drift upward) |

## Files

| File | Purpose |
|---|---|
| `01_generate_claims.py` | Simulates the claim-level data and injects data issues |
| `02_reserving_analysis.py` | Cleaning, triangles, chain-ladder, BF, validation, reconciliation, charts |
| `03_build_workbook.py` | Builds the Excel model (triangles as inputs, everything else formulas) |
| `Health_Claims_Reserving_Model.xlsx` | The Excel tool: change the a priori ELR, tail factors or selected factors and results update |
| `charts/` | Development patterns, estimated vs true ultimates, trends |
| `data/` | Raw and cleaned claims, triangles, result tables |

## Run it

```bash
pip install numpy pandas scipy matplotlib openpyxl
python 01_generate_claims.py
python 02_reserving_analysis.py
python 03_build_workbook.py
```

## Limitations

- Development patterns are stable by construction, so the methods look more accurate than they would on a real book.
- No tail extrapolation, large-loss treatment, inflation adjustment or stochastic reserving (ranges).
- Case estimates are assumed to be held until payment.
- Extensions: Mack standard errors, bootstrap ranges, a Cape Cod method, and a claims-count x average-cost method.
