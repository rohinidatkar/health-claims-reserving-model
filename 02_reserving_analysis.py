"""
02_reserving_analysis.py
Data checks -> cleaning -> triangles -> chain-ladder (paid & incurred) -> Bornhuetter-Ferguson
-> validation against simulated truth -> prior-year (2024 vs 2025) reconciliation -> charts.
ALL DATA IS SIMULATED.
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VAL = 2025
AYS = list(range(2018, 2026))
N = len(AYS)
A_PRIORI_ELR = 0.80     # pricing assumption (input)
TAIL = 1.000            # claims fully run-off by development year 8 in this simulation

raw = pd.read_csv("data/claims_raw.csv", parse_dates=["accident_date", "report_date", "paid_date"])
truth = pd.read_csv("data/simulation_truth.csv")

# ------------------------------------------------------------------ 1. DATA QUALITY
dq = {"raw_rows": int(len(raw))}
dq["duplicate_rows"] = int(raw.duplicated().sum())
dq["duplicate_claim_ids"] = int(raw.duplicated("claim_id").sum())
dq["missing_claim_type"] = int(raw["claim_type"].isna().sum())
dq["paid_before_report"] = int((raw["paid_date"] < raw["report_date"]).sum())
dq["report_before_accident"] = int((raw["report_date"] < raw["accident_date"]).sum())
dq["paid_status_but_no_amount"] = int(((raw.status == "Paid") & raw.paid_amount.isna()).sum())

# de-duplicate by claim_id, keeping the most complete / consistent record of each claim
raw["_issues"] = raw["claim_type"].isna().astype(int) + (raw["paid_date"] < raw["report_date"]).astype(int)
clean = (raw.sort_values(["claim_id", "_issues"]).drop_duplicates("claim_id", keep="first")
            .drop(columns="_issues").copy())
raw = raw.drop(columns="_issues")
clean["claim_type"] = clean["claim_type"].fillna("Unknown")
bad = clean["paid_date"] < clean["report_date"]
clean.loc[bad, "paid_date"] = clean.loc[bad, "report_date"]     # treat as same-day payment
dq["clean_rows"] = int(len(clean))
dq["expected_rows_from_truth"] = int(truth["reported_claims_at_valuation"].sum())
dq["row_reconciliation_ok"] = dq["clean_rows"] == dq["expected_rows_from_truth"]

clean["ay"] = clean["accident_date"].dt.year
clean["ry"] = clean["report_date"].dt.year
clean["py"] = clean["paid_date"].dt.year
clean.to_csv("data/claims_clean.csv", index=False, date_format="%Y-%m-%d")

# ------------------------------------------------------------------ 2. TRIANGLES
def build_triangles(df, V):
    d = df[df.ry <= V]
    paid = np.full((N, N), np.nan)
    inc = np.full((N, N), np.nan)
    cnt = np.full((N, N), np.nan)
    for i, ay in enumerate(AYS):
        sub = d[d.ay == ay]
        for j in range(N):
            y = ay + j
            if y > V:
                continue
            rep = sub[sub.ry <= y]
            is_paid = rep.py <= y
            p = rep.loc[is_paid, "paid_amount"].sum()
            o = rep.loc[~is_paid, "case_estimate"].sum()
            paid[i, j] = p
            inc[i, j] = p + o
            cnt[i, j] = len(rep)
    return paid, inc, cnt

def chain_ladder(tri, tail=TAIL):
    n = tri.shape[0]
    vw = np.zeros(n - 1)
    simple = np.zeros(n - 1)
    for j in range(n - 1):
        rows = [i for i in range(n) if not np.isnan(tri[i, j + 1])]
        vw[j] = tri[rows, j + 1].sum() / tri[rows, j].sum()
        simple[j] = np.mean([tri[i, j + 1] / tri[i, j] for i in rows])
    cdf = np.zeros(n)
    cdf[-1] = tail
    for j in range(n - 2, -1, -1):
        cdf[j] = vw[j] * cdf[j + 1]
    latest_idx = np.array([np.max(np.where(~np.isnan(tri[i]))[0]) for i in range(n)])
    latest = np.array([tri[i, latest_idx[i]] for i in range(n)])
    ult = latest * cdf[latest_idx]
    return dict(vw=vw, simple=simple, cdf=cdf, latest_idx=latest_idx, latest=latest, ult=ult)

paid25, inc25, cnt25 = build_triangles(clean, 2025)
paid24, inc24, cnt24 = build_triangles(clean, 2024)

for name, arr in [("paid_triangle", paid25), ("incurred_triangle", inc25), ("count_triangle", cnt25)]:
    pd.DataFrame(arr, index=AYS, columns=[f"Dev{j+1}" for j in range(N)]).round(0).to_csv(f"data/{name}.csv")

cl_paid = chain_ladder(paid25)
cl_inc = chain_ladder(inc25)
cl_cnt = chain_ladder(cnt25)

# ------------------------------------------------------------------ 3. BORNHUETTER-FERGUSON
prem = truth["earned_premium"].to_numpy(float)
unreported_pct = 1 - 1 / cl_inc["cdf"][cl_inc["latest_idx"]]
bf_ult = cl_inc["latest"] + A_PRIORI_ELR * prem * unreported_pct

# ------------------------------------------------------------------ 4. RESULTS TABLE
paid_latest = cl_paid["latest"]
inc_latest = cl_inc["latest"]
res = pd.DataFrame({
    "AY": AYS,
    "earned_premium": prem,
    "paid_to_date": paid_latest,
    "reported_incurred": inc_latest,
    "case_reserve": inc_latest - paid_latest,
    "cl_paid_ult": cl_paid["ult"],
    "cl_inc_ult": cl_inc["ult"],
    "bf_ult": bf_ult,
    "true_ult": truth["true_ultimate_cost"].to_numpy(float),
})
res["ibnr_cl_inc"] = res.cl_inc_ult - res.reported_incurred
res["unpaid_cl_inc"] = res.cl_inc_ult - res.paid_to_date
res["err_cl_paid"] = res.cl_paid_ult / res.true_ult - 1
res["err_cl_inc"] = res.cl_inc_ult / res.true_ult - 1
res["err_bf"] = res.bf_ult / res.true_ult - 1
res.to_csv("data/reserving_results.csv", index=False)

tot_true = res.true_ult.sum()
summary = {
    "total_reported_incurred": float(res.reported_incurred.sum()),
    "total_paid": float(res.paid_to_date.sum()),
    "total_case_reserve": float(res.case_reserve.sum()),
    "total_ibnr_cl_inc": float(res.ibnr_cl_inc.sum()),
    "total_unpaid_cl_inc": float(res.unpaid_cl_inc.sum()),
    "total_cl_paid_ult": float(res.cl_paid_ult.sum()),
    "total_cl_inc_ult": float(res.cl_inc_ult.sum()),
    "total_bf_ult": float(res.bf_ult.sum()),
    "total_true_ult": float(tot_true),
    "total_err_cl_paid": float(res.cl_paid_ult.sum() / tot_true - 1),
    "total_err_cl_inc": float(res.cl_inc_ult.sum() / tot_true - 1),
    "total_err_bf": float(res.bf_ult.sum() / tot_true - 1),
    "mape_cl_paid": float(res.err_cl_paid.abs().mean()),
    "mape_cl_inc": float(res.err_cl_inc.abs().mean()),
    "mape_bf": float(res.err_bf.abs().mean()),
    "vw_factors_incurred": cl_inc["vw"].round(4).tolist(),
    "vw_factors_paid": cl_paid["vw"].round(4).tolist(),
    "cdf_incurred": cl_inc["cdf"].round(4).tolist(),
}

# ------------------------------------------------------------------ 5. FREQUENCY / SEVERITY TRENDS
ult_cnt = cl_cnt["ult"]
member_years = truth["member_years"].to_numpy(float)
freq = ult_cnt / member_years * 1000
sev = cl_inc["ult"] / ult_cnt
pp = cl_inc["ult"] / member_years
prem_pm = prem / member_years
trend = pd.DataFrame({"AY": AYS, "member_years": member_years, "ult_claims": ult_cnt,
                      "freq_per_1000": freq, "severity": sev, "pure_premium": pp,
                      "premium_per_member": prem_pm, "loss_ratio": cl_inc["ult"] / prem})
trend.to_csv("data/trend_analysis.csv", index=False)
cagr = lambda a, b, n: (b / a) ** (1 / n) - 1
summary["cagr_frequency"] = float(cagr(freq[0], freq[-1], N - 1))
summary["cagr_severity"] = float(cagr(sev[0], sev[-1], N - 1))
summary["cagr_pure_premium"] = float(cagr(pp[0], pp[-1], N - 1))
summary["cagr_premium_per_member"] = float(cagr(prem_pm[0], prem_pm[-1], N - 1))

# ------------------------------------------------------------------ 6. PRIOR-YEAR RECONCILIATION (2024 -> 2025, incurred CL)
vw24 = np.zeros(N - 1)
for j in range(N - 2):                      # factors observable at 2024 valuation (dev1->2 ... dev6->7)
    rows = [i for i in range(N) if not np.isnan(inc24[i, j + 1])]
    vw24[j] = inc24[rows, j + 1].sum() / inc24[rows, j].sum()
vw24[N - 2] = 1.0                           # dev7->8 not yet observable at 2024: assume 1.000
cdf24 = np.zeros(N)
cdf24[-1] = TAIL
for j in range(N - 2, -1, -1):
    cdf24[j] = vw24[j] * cdf24[j + 1]

rec = []
for i in range(N - 1):                      # AY2018..2024
    d24 = (2024 - AYS[i])                   # 0-based dev index at 2024
    act24 = inc24[i, d24]
    exp25 = act24 * vw24[d24]
    act25 = inc25[i, d24 + 1]
    ult24 = act24 * cdf24[d24]
    ult25 = cl_inc["ult"][i]
    ave_eff = (act25 - exp25) * cl_inc["cdf"][d24 + 1]
    assump_eff = exp25 * (cl_inc["cdf"][d24 + 1] - cdf24[d24 + 1])
    rec.append(dict(AY=AYS[i], act24=act24, exp25=exp25, act25=act25, ave=act25 - exp25,
                    ult24=ult24, ult25=ult25, delta_ult=ult25 - ult24,
                    ave_effect=ave_eff, assumption_effect=assump_eff,
                    check=ult25 - ult24 - ave_eff - assump_eff))
rec = pd.DataFrame(rec)
rec.to_csv("data/prior_year_reconciliation.csv", index=False)
summary["rec_total_ult24"] = float(rec.ult24.sum())
summary["rec_total_ult25"] = float(rec.ult25.sum())
summary["rec_total_delta"] = float(rec.delta_ult.sum())
summary["rec_total_ave_effect"] = float(rec.ave_effect.sum())
summary["rec_total_assumption_effect"] = float(rec.assumption_effect.sum())
summary["rec_max_abs_check"] = float(rec.check.abs().max())
summary["rec_total_ave"] = float(rec.ave.sum())
summary["rec_total_exp25"] = float(rec.exp25.sum())

# ------------------------------------------------------------------ 7. CHARTS
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for i, ay in enumerate(AYS):
    ax[0].plot(range(1, N + 1), paid25[i] / res.true_ult[i], marker="o", ms=3, label=str(ay))
    ax[1].plot(range(1, N + 1), inc25[i] / res.true_ult[i], marker="o", ms=3, label=str(ay))
ax[0].set_title("Paid as % of true ultimate"); ax[1].set_title("Incurred as % of true ultimate")
for a in ax:
    a.set_xlabel("Development year"); a.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); a.grid(alpha=.3)
ax[1].legend(ncol=2, fontsize=7, title="Accident year")
fig.suptitle("Claims development patterns (simulated health book)")
fig.tight_layout(); fig.savefig("charts/development_patterns.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.8))
w = 0.2
x = np.arange(N)
ax.bar(x - 1.5 * w, res.true_ult / 1e6, w, label="True (simulated)", color="#444")
ax.bar(x - 0.5 * w, res.cl_paid_ult / 1e6, w, label="Chain-ladder paid")
ax.bar(x + 0.5 * w, res.cl_inc_ult / 1e6, w, label="Chain-ladder incurred")
ax.bar(x + 1.5 * w, res.bf_ult / 1e6, w, label="Bornhuetter-Ferguson")
ax.set_xticks(x); ax.set_xticklabels(AYS); ax.set_ylabel("Ultimate cost (INR million)")
ax.set_title("Estimated vs true ultimate by accident year"); ax.legend(fontsize=7); ax.grid(axis="y", alpha=.3)
fig.tight_layout(); fig.savefig("charts/validation_ultimates.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.8))
base = trend.iloc[0]
for col, lab in [("freq_per_1000", "Frequency"), ("severity", "Severity"),
                 ("pure_premium", "Pure premium"), ("premium_per_member", "Premium per member")]:
    ax.plot(AYS, trend[col] / base[col] * 100, marker="o", ms=3, label=lab)
ax.set_ylabel("Index (2018 = 100)"); ax.set_title("Frequency, severity and premium trends"); ax.legend(fontsize=8); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig("charts/trends.png", dpi=160); plt.close(fig)

# ------------------------------------------------------------------ 8. SAVE + PRINT
with open("data/summary.json", "w") as f:
    json.dump({"data_quality": dq, "summary": summary}, f, indent=2)

pd.set_option("display.width", 220); pd.set_option("display.float_format", lambda v: f"{v:,.4f}" if abs(v) < 10 else f"{v:,.0f}")
print(json.dumps(dq, indent=2))
print(res[["AY", "paid_to_date", "reported_incurred", "cl_paid_ult", "cl_inc_ult", "bf_ult", "true_ult"]].to_string(index=False))
print(res[["AY", "err_cl_paid", "err_cl_inc", "err_bf"]].to_string(index=False))
print(json.dumps(summary, indent=2))
print(rec.to_string(index=False))
print(trend.to_string(index=False))
