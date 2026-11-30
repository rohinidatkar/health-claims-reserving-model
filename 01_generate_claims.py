"""
01_generate_claims.py
Simulates a group health (medical) insurance book, accident years 2018-2025,
valued at 31-Dec-2025. ALL DATA IS SIMULATED.

Outputs (in ./data):
  claims_raw.csv         claim-level data as an insurer would extract it (with data issues)
  simulation_truth.csv   per-accident-year truth (ultimate cost, exposure, premium).
                         In real life the true ultimate is NEVER known; it exists here
                         only so the reserving methods can be validated.
"""
import numpy as np
import pandas as pd

SEED = 2026
rng = np.random.default_rng(SEED)

AYS = list(range(2018, 2026))
VAL_YEAR = 2025

# ---- Book assumptions ----
BASE_MEMBERS = 10_000          # member-years in 2018
MEMBER_GROWTH = 0.04           # p.a.
BASE_FREQ = 0.90               # claims per member-year in 2018
FREQ_TREND = 0.01              # p.a.
SEV_TREND = 0.065              # p.a. medical inflation
BASE_PREMIUM = 11_000          # INR per member-year in 2018
PREMIUM_TREND = 0.06           # p.a. rate increases

# claim type: (share of claims, mean severity in 2018 INR, lognormal sigma)
TYPES = {
    "Inpatient":   (0.10, 55_000, 0.90),
    "Outpatient":  (0.50,  3_200, 0.70),
    "Pharmacy":    (0.25,  1_800, 0.60),
    "Maternity":   (0.02, 80_000, 0.40),
    "Diagnostics": (0.13,  2_600, 0.60),
}
type_names = list(TYPES)
type_probs = np.array([TYPES[t][0] for t in type_names])

# Reporting delay (development year in which claim is reported: 1..4)
REPORT_P = np.array([0.90, 0.08, 0.015, 0.005])
# Extra delay between report and payment (0..4 further years)
PAY_EXTRA_P = np.array([0.60, 0.28, 0.08, 0.03, 0.01])

rows = []
truth = []
claim_counter = 0

for ay in AYS:
    k = ay - 2018
    members = int(BASE_MEMBERS * (1 + MEMBER_GROWTH) ** k)
    freq = BASE_FREQ * (1 + FREQ_TREND) ** k
    n_claims = rng.poisson(freq * members)
    premium_pmpy = BASE_PREMIUM * (1 + PREMIUM_TREND) ** k

    ctype = rng.choice(len(type_names), size=n_claims, p=type_probs)
    amounts = np.empty(n_claims)
    for ti, t in enumerate(type_names):
        _, mean18, sigma = TYPES[t]
        mean_t = mean18 * (1 + SEV_TREND) ** k
        mu = np.log(mean_t) - sigma ** 2 / 2
        idx = ctype == ti
        amounts[idx] = rng.lognormal(mu, sigma, idx.sum())
    amounts = np.round(amounts).astype(int)
    amounts = np.maximum(amounts, 50)

    # initial case estimate = amount with noise (insurer's estimate on notification)
    case_est = np.round(amounts * np.exp(rng.normal(-0.03, 0.20, n_claims))).astype(int)

    # timing
    rd = rng.choice([1, 2, 3, 4], size=n_claims, p=REPORT_P)
    extra = rng.choice([0, 1, 2, 3, 4], size=n_claims, p=PAY_EXTRA_P)
    pd_ = rd + extra                       # payment development year (<= 8)
    ry = ay + rd - 1                       # calendar year reported
    py = ay + pd_ - 1                      # calendar year paid

    acc_doy = rng.integers(0, 365, n_claims)
    acc_date = pd.to_datetime(f"{ay}-01-01") + pd.to_timedelta(acc_doy, unit="D")

    rep_date = []
    paid_date = []
    for i in range(n_claims):
        if rd[i] == 1:
            end = pd.Timestamp(f"{ry[i]}-12-31")
            span = (end - acc_date[i]).days
            r = acc_date[i] if span <= 0 else acc_date[i] + pd.Timedelta(days=int(rng.integers(1, span + 1)))
        else:
            r = pd.Timestamp(f"{ry[i]}-01-01") + pd.Timedelta(days=int(rng.integers(0, 365)))
        rep_date.append(r)
        if py[i] == ry[i]:
            span = (pd.Timestamp(f"{py[i]}-12-31") - r).days
            p = r + pd.Timedelta(days=int(rng.integers(0, span + 1)))
        else:
            p = pd.Timestamp(f"{py[i]}-01-01") + pd.Timedelta(days=int(rng.integers(0, 365)))
        paid_date.append(p)

    df = pd.DataFrame({
        "claim_type": [type_names[c] for c in ctype],
        "accident_date": acc_date,
        "report_date": rep_date,
        "paid_date": paid_date,
        "amount": amounts,
        "case_estimate": case_est,
    })
    df["accident_year"] = ay

    truth.append({
        "accident_year": ay,
        "member_years": members,
        "earned_premium": round(members * premium_pmpy),
        "true_claim_count": n_claims,
        "true_ultimate_cost": int(amounts.sum()),
        "reported_claims_at_valuation": int((ry <= VAL_YEAR).sum()),
    })
    rows.append(df)

full = pd.concat(rows, ignore_index=True)
full["report_year"] = full["report_date"].dt.year
full["paid_year"] = full["paid_date"].dt.year

# ---- What the insurer actually sees at 31-Dec-2025 ----
seen = full[full["report_year"] <= VAL_YEAR].copy()
seen["status"] = np.where(seen["paid_year"] <= VAL_YEAR, "Paid", "Open")
seen["paid_amount"] = np.where(seen["status"] == "Paid", seen["amount"], np.nan)
seen.loc[seen["status"] == "Open", "paid_date"] = pd.NaT
seen = seen.sort_values("report_date").reset_index(drop=True)
seen["claim_id"] = ["CLM" + str(i + 1).zfill(7) for i in range(len(seen))]

out = seen[["claim_id", "claim_type", "accident_date", "report_date",
            "paid_date", "status", "paid_amount", "case_estimate"]].copy()
clean_row_count = len(out)

# ---- Inject realistic data issues ----
# 1) duplicated claim records (0.5%)
dups = out.sample(frac=0.005, random_state=SEED)
# 2) missing claim_type (0.3%)
miss_idx = out.sample(frac=0.003, random_state=SEED + 1).index
out.loc[miss_idx, "claim_type"] = np.nan
# 3) paid_date earlier than report_date (0.2% of claims paid in same year as reported)
same_year = out[(out.status == "Paid") &
                (out.paid_date.dt.year == out.report_date.dt.year)]
bad_idx = same_year.sample(frac=0.002 * len(out) / max(len(same_year), 1),
                           random_state=SEED + 2).index
out.loc[bad_idx, "paid_date"] = out.loc[bad_idx, "report_date"] - pd.to_timedelta(
    rng.integers(1, 20, len(bad_idx)), unit="D")
out = pd.concat([out, dups], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)

out.to_csv("data/claims_raw.csv", index=False, date_format="%Y-%m-%d")
pd.DataFrame(truth).to_csv("data/simulation_truth.csv", index=False)

print(f"Rows in raw extract: {len(out):,} (clean claims before issues: {clean_row_count:,})")
print(f"Injected: {len(dups)} duplicates, {len(miss_idx)} missing claim_type, {len(bad_idx)} date errors")
print(pd.DataFrame(truth).to_string(index=False))
