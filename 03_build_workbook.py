"""
03_build_workbook.py
Builds Health_Claims_Reserving_Model.xlsx : triangles are inputs (blue); every factor, ultimate,
IBNR, BF, validation and reconciliation cell is a live Excel formula. ALL DATA IS SIMULATED.
"""
import json
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

AYS = list(range(2018, 2026))
N = 8
truth = pd.read_csv("data/simulation_truth.csv")
paid = pd.read_csv("data/paid_triangle.csv", index_col=0).to_numpy()
inc = pd.read_csv("data/incurred_triangle.csv", index_col=0).to_numpy()
cnt = pd.read_csv("data/count_triangle.csv", index_col=0).to_numpy()
meta = json.load(open("data/summary.json"))
dq = meta["data_quality"]

FONT = "Arial"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=14, bold=True, color="1F3A5F")
f_sub = Font(name=FONT, size=10, italic=True, color="595959")
f_input = Font(name=FONT, size=10, color="0000FF")
f_link = Font(name=FONT, size=10, color="008000")
f_hdr = Font(name=FONT, size=10, bold=True, color="FFFFFF")
fill_hdr = PatternFill("solid", fgColor="1F3A5F")
fill_key = PatternFill("solid", fgColor="FFFF00")
fill_tot = PatternFill("solid", fgColor="DDE6F0")
fill_sec = PatternFill("solid", fgColor="EEF2F7")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

INR = '#,##0;(#,##0);"-"'
FAC = '0.0000'
PCT = '0.0%;(0.0%);"-"'
PCT2 = '0.00%;(0.00%);"-"'
NUM1 = '#,##0.0'

wb = Workbook()

def put(ws, ref, value, font=f_norm, fmt=None, fill=None, bold=False, align=None, border=True):
    c = ws[ref]
    c.value = value
    c.font = Font(name=font.name, size=font.size, bold=(bold or font.bold), italic=font.italic, color=font.color)
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if align: c.alignment = align
    if border: c.border = box
    return c

def header(ws, row, labels, start_col=1):
    for k, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + k, value=lab)
        c.font = f_hdr; c.fill = fill_hdr; c.border = box
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def title(ws, text, sub=None):
    ws["A1"].value = text; ws["A1"].font = f_title
    if sub:
        ws["A2"].value = sub; ws["A2"].font = f_sub
    ws.sheet_view.showGridLines = False

def col(j):          # 0-based -> column letter
    return chr(65 + j)

# =====================================================================  ASSUMPTIONS
ws = wb.active; ws.title = "Assumptions"
title(ws, "Health Claims Reserving Model - Assumptions & Guide",
      "SIMULATED data for a group medical book, accident years 2018-2025, valued at 31-Dec-2025. Amounts in INR.")
put(ws, "A4", "Assumption", f_hdr, fill=fill_hdr); put(ws, "B4", "Value", f_hdr, fill=fill_hdr); put(ws, "C4", "Note", f_hdr, fill=fill_hdr)
rows = [
    (5, "Valuation year", 2025, "0", "Latest calendar year of data (31-Dec-2025)."),
    (6, "A priori expected loss ratio (BF)", 0.80, "0.0%", "Pricing-style assumption for Bornhuetter-Ferguson. Change it and watch the BF result move."),
    (7, "Tail factor - paid", 1.000, FAC, "Development year 8 to ultimate. 1.000 because simulated claims are fully paid by development year 8."),
    (8, "Tail factor - incurred", 1.000, FAC, "As above for incurred."),
    (9, "Tail factor - claim counts", 1.000, FAC, "As above for reported counts."),
    (10, "Selected method (1, 2 or 3)", 1, "0", "1 = Chain-ladder incurred, 2 = Bornhuetter-Ferguson, 3 = Chain-ladder paid. Drives IBNR on Reserve_Summary."),
    (11, "Dev 7-8 factor, 2024 vintage", 1.000, FAC, "Not observable at the 2024 valuation (needs the 2025 diagonal), so assumed 1.000. Used on PY_Reconciliation."),
]
for r, lab, val, fmt, note in rows:
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", val, f_input, fmt, fill_key)
    put(ws, f"C{r}", note, align=Alignment(wrap_text=True, vertical="top"))
put(ws, "A13", "Colour legend", f_bold, border=False)
put(ws, "A14", "Blue text = hardcoded input / data", f_input, border=False)
put(ws, "A15", "Black text = formula on the same sheet", f_norm, border=False)
put(ws, "A16", "Green text = link to another sheet", f_link, border=False)
put(ws, "A17", "Yellow fill = key assumption (edit these)", f_norm, fill=fill_key, border=False)

put(ws, "A19", "Sheet guide", f_bold, border=False)
guide = [
    ("Data_Quality", "Checks run on the raw claim extract and how each issue was treated."),
    ("Exposure_Premium", "Member-years and earned premium by accident year."),
    ("Paid_Triangle / Incurred_Triangle / Count_Triangle", "Cumulative triangles aggregated from the cleaned claim-level file, with link ratios, selected factors, CDFs and chain-ladder ultimates."),
    ("Reserve_Summary", "Case reserve, IBNR and total unpaid by accident year under chain-ladder paid, chain-ladder incurred and Bornhuetter-Ferguson."),
    ("Trend_Analysis", "Frequency, severity, pure premium and loss ratio trends (counts developed to ultimate)."),
    ("Validation", "Each method's ultimate compared with the simulated TRUE ultimate (only possible because the data is simulated)."),
    ("PY_Reconciliation", "2024 vs 2025 valuation: actual vs expected emergence and the movement in ultimates."),
]
for k, (a, b) in enumerate(guide):
    put(ws, f"A{20+k}", a, f_bold, align=Alignment(wrap_text=True, vertical="top"))
    put(ws, f"B{20+k}", b, align=Alignment(wrap_text=True, vertical="top"))
    ws.merge_cells(start_row=20 + k, start_column=2, end_row=20 + k, end_column=3)
put(ws, "A28", "Limitations", f_bold, border=False)
lims = [
    "Simulated data: development patterns are stable by construction, so errors are far smaller than a real book would show.",
    "The true ultimate is known only because the data is simulated; in practice it is never observable.",
    "No tail extrapolation, trend/inflation adjustment of the triangles, large-loss treatment or stochastic (range) estimates.",
    "Case estimates are assumed to be held until payment; no separate case-reserve strengthening is modelled.",
]
for k, t in enumerate(lims):
    put(ws, f"A{29+k}", f"{k+1}. {t}", border=False)
ws.column_dimensions["A"].width = 42; ws.column_dimensions["B"].width = 14; ws.column_dimensions["C"].width = 95
for r in range(5, 12): ws.row_dimensions[r].height = 28
for k in range(7): ws.row_dimensions[20 + k].height = 28

# =====================================================================  DATA QUALITY
ws = wb.create_sheet("Data_Quality")
title(ws, "Data Quality Checks - Raw Claim Extract", "Counts produced by 02_reserving_analysis.py on claims_raw.csv (hardcoded results, blue).")
header(ws, 4, ["Check", "Records", "Treatment"])
dq_rows = [
    ("Raw rows in extract", dq["raw_rows"], "-"),
    ("Duplicate claim IDs", dq["duplicate_claim_ids"], "Removed; kept the most complete record per claim ID."),
    ("Missing claim type", dq["missing_claim_type"], "Set to 'Unknown' (cost kept in the triangles)."),
    ("Paid date earlier than report date", dq["paid_before_report"], "Treated as a same-day payment (paid date set to report date)."),
    ("Report date earlier than accident date", dq["report_before_accident"], "None found."),
    ("Paid status but no paid amount", dq["paid_status_but_no_amount"], "None found."),
    ("Clean rows used for triangles", dq["clean_rows"], "-"),
    ("Expected clean rows (simulation control total)", dq["expected_rows_from_truth"], "Control total available only because the data is simulated."),
]
for k, (a, b, c) in enumerate(dq_rows):
    r = 5 + k
    put(ws, f"A{r}", a); put(ws, f"B{r}", b, f_input, '#,##0'); put(ws, f"C{r}", c)
put(ws, "A13", "Row reconciliation (clean = expected)", f_bold)
put(ws, "B13", "=IF(B11=B12,\"OK\",\"CHECK\")", f_bold)
ws.column_dimensions["A"].width = 46; ws.column_dimensions["B"].width = 14; ws.column_dimensions["C"].width = 70

# =====================================================================  EXPOSURE
ws = wb.create_sheet("Exposure_Premium")
title(ws, "Exposure and Earned Premium", "Inputs from the simulated policy book (blue).")
header(ws, 4, ["Accident year", "Member-years", "Earned premium (INR)", "Premium per member-year (INR)"])
for i, ay in enumerate(AYS):
    r = 5 + i
    put(ws, f"A{r}", ay, f_bold, "0")
    put(ws, f"B{r}", int(truth.member_years[i]), f_input, '#,##0')
    put(ws, f"C{r}", int(truth.earned_premium[i]), f_input, INR)
    put(ws, f"D{r}", f"=C{r}/B{r}", f_norm, INR)
put(ws, "A14", "Source: simulation_truth.csv (simulated). Premium rises 6% a year; members grow 4% a year.", f_sub, border=False)
for c, w in zip("ABCD", (14, 16, 22, 26)): ws.column_dimensions[c].width = w

# =====================================================================  TRIANGLE SHEETS
def build_tri(name, label, data, tail_ref, fmt, reserve_label, ult_label):
    ws = wb.create_sheet(name)
    title(ws, f"{label}: Cumulative Triangle & Chain-Ladder",
          "Blue = data aggregated from claims_clean.csv at 31-Dec-2025 (simulated). Black = formulas. Yellow selected factors can be overwritten.")
    header(ws, 4, ["Accident year"] + [f"Dev {j+1}" for j in range(N)])
    for i, ay in enumerate(AYS):
        r = 5 + i
        put(ws, f"A{r}", ay, f_bold, "0")
        for j in range(N):
            v = data[i, j]
            if not np.isnan(v):
                put(ws, f"{col(j+1)}{r}", float(v), f_input, fmt)
            else:
                put(ws, f"{col(j+1)}{r}", None, f_norm, fmt)
    # link ratios rows 16-22
    put(ws, "A14", "Age-to-age (link) factors", f_bold, border=False)
    header(ws, 15, ["Accident year"] + [f"{j+1}-{j+2}" for j in range(N - 1)])
    for i in range(N - 1):
        r = 16 + i
        put(ws, f"A{r}", AYS[i], f_bold, "0")
        for j in range(N - 1):
            c0, c1 = col(j + 1), col(j + 2)
            put(ws, f"{c0}{r}", f'=IF(ISNUMBER({c1}{5+i}),{c1}{5+i}/{c0}{5+i},"")', f_norm, FAC)
    put(ws, "A23", "Simple average", f_bold); put(ws, "A24", "Volume-weighted average", f_bold); put(ws, "A25", "Selected factor", f_bold)
    for j in range(N - 1):
        c0, c1 = col(j + 1), col(j + 2)
        n = (N - 1) - j
        put(ws, f"{c0}23", f'=IFERROR(AVERAGE({c0}16:{c0}22),"")', f_norm, FAC)
        put(ws, f"{c0}24", f"=SUM({c1}5:{c1}{4+n})/SUM({c0}5:{c0}{4+n})", f_norm, FAC)
        put(ws, f"{c0}25", f"={c0}24", f_norm, FAC, fill_key)
    put(ws, "A27", "Tail factor (dev 8 to ultimate)", f_bold)
    put(ws, "B27", f"={tail_ref}", f_link, FAC)
    put(ws, "A29", "Cumulative development factors to ultimate (CDF)", f_bold, border=False)
    header(ws, 29, ["CDF by development year"] + [f"Dev {j+1}" for j in range(N)])
    put(ws, "A30", "CDF", f_bold); put(ws, "A31", "% developed (1/CDF)", f_bold)
    put(ws, f"{col(N)}30", "=$B$27", f_norm, FAC)
    for j in range(N - 2, -1, -1):
        c0, c1 = col(j + 1), col(j + 2)
        put(ws, f"{c0}30", f"={c0}25*{c1}30", f_norm, FAC)
    for j in range(N):
        put(ws, f"{col(j+1)}31", f"=1/{col(j+1)}30", f_norm, PCT)
    put(ws, "A32", "Results", f_bold, border=False)
    header(ws, 33, ["Accident year", "Latest cumulative", "Latest dev year", "CDF", ult_label, reserve_label])
    for i, ay in enumerate(AYS):
        r = 34 + i
        rng_ = f"$B{5+i}:$I{5+i}"
        put(ws, f"A{r}", ay, f_bold, "0")
        put(ws, f"B{r}", f"=INDEX({rng_},COUNT({rng_}))", f_norm, fmt)
        put(ws, f"C{r}", f"=COUNT({rng_})", f_norm, "0")
        put(ws, f"D{r}", f"=INDEX($B$30:$I$30,C{r})", f_norm, FAC)
        put(ws, f"E{r}", f"=B{r}*D{r}", f_norm, fmt)
        put(ws, f"F{r}", f"=E{r}-B{r}", f_norm, fmt)
    put(ws, "A42", "Total", f_bold, fill=fill_tot)
    for c in "BEF":
        put(ws, f"{c}42", f"=SUM({c}34:{c}41)", f_bold, fmt, fill_tot)
    for c in "CD": put(ws, f"{c}42", None, fill=fill_tot)
    ws.column_dimensions["A"].width = 30
    for j in range(1, 10): ws.column_dimensions[col(j)].width = 17
    ws.freeze_panes = "B5"
    return ws

build_tri("Paid_Triangle", "Paid Claims (INR)", paid, "Assumptions!$B$7", INR, "Unpaid to ultimate", "Chain-ladder ultimate")
build_tri("Incurred_Triangle", "Incurred Claims (INR) = paid + case estimates", inc, "Assumptions!$B$8", INR, "IBNR (ultimate - reported)", "Chain-ladder ultimate")
build_tri("Count_Triangle", "Reported Claim Counts", cnt, "Assumptions!$B$9", '#,##0', "Claims yet to be reported", "Ultimate claim count")

# =====================================================================  RESERVE SUMMARY
ws = wb.create_sheet("Reserve_Summary")
title(ws, "Reserve Summary by Accident Year (INR)", "Chain-ladder (paid, incurred) and Bornhuetter-Ferguson. Method used for IBNR is set on Assumptions!B10.")
header(ws, 4, ["Accident year", "Earned premium", "Paid to date", "Reported incurred", "Case reserve (incurred - paid)",
               "CL paid ultimate", "CL incurred ultimate", "Incurred CDF (latest)", "BF ultimate", "Selected ultimate",
               "IBNR (selected - reported)", "Total unpaid (selected - paid)", "Ultimate loss ratio"])
ws.row_dimensions[4].height = 42
for i, ay in enumerate(AYS):
    r = 5 + i; t = 34 + i
    put(ws, f"A{r}", ay, f_bold, "0")
    put(ws, f"B{r}", f"=Exposure_Premium!C{r}", f_link, INR)
    put(ws, f"C{r}", f"=Paid_Triangle!B{t}", f_link, INR)
    put(ws, f"D{r}", f"=Incurred_Triangle!B{t}", f_link, INR)
    put(ws, f"E{r}", f"=D{r}-C{r}", f_norm, INR)
    put(ws, f"F{r}", f"=Paid_Triangle!E{t}", f_link, INR)
    put(ws, f"G{r}", f"=Incurred_Triangle!E{t}", f_link, INR)
    put(ws, f"H{r}", f"=Incurred_Triangle!D{t}", f_link, FAC)
    put(ws, f"I{r}", f"=D{r}+Assumptions!$B$6*B{r}*(1-1/H{r})", f_norm, INR)
    put(ws, f"J{r}", f"=CHOOSE(Assumptions!$B$10,G{r},I{r},F{r})", f_norm, INR)
    put(ws, f"K{r}", f"=J{r}-D{r}", f_norm, INR)
    put(ws, f"L{r}", f"=J{r}-C{r}", f_norm, INR)
    put(ws, f"M{r}", f"=J{r}/B{r}", f_norm, PCT)
put(ws, "A13", "Total", f_bold, fill=fill_tot)
for c in "BCDEFGIJKL":
    put(ws, f"{c}13", f"=SUM({c}5:{c}12)", f_bold, INR, fill_tot)
put(ws, "H13", None, fill=fill_tot)
put(ws, "M13", "=J13/B13", f_bold, PCT, fill_tot)
put(ws, "A15", "Notes", f_bold, border=False)
put(ws, "A16", "BF ultimate = reported incurred + a priori ELR x premium x (1 - 1/CDF). It leans on the a priori for immature years and on actual experience for mature years.", border=False)
put(ws, "A17", "Reserve (IBNR) here is incurred-basis: claims not yet reported plus any further development on reported claims. Case reserve is shown separately.", border=False)
ws.column_dimensions["A"].width = 14
for j in range(1, 13): ws.column_dimensions[col(j)].width = 17
ws.freeze_panes = "B5"

# =====================================================================  TREND ANALYSIS
ws = wb.create_sheet("Trend_Analysis")
title(ws, "Frequency, Severity and Premium Trends", "Claim counts developed to ultimate; cost = chain-ladder incurred ultimate. YoY = change on previous accident year.")
header(ws, 4, ["Accident year", "Member-years", "Reported claims", "Ultimate claims", "Frequency per 1,000 member-yrs",
               "Ultimate incurred (INR)", "Severity (INR per claim)", "Pure premium (INR per member-yr)",
               "Premium per member-yr (INR)", "Loss ratio", "YoY frequency", "YoY severity", "YoY pure premium", "YoY premium"])
ws.row_dimensions[4].height = 44
for i, ay in enumerate(AYS):
    r = 5 + i; t = 34 + i
    put(ws, f"A{r}", ay, f_bold, "0")
    put(ws, f"B{r}", f"=Exposure_Premium!B{r}", f_link, '#,##0')
    put(ws, f"C{r}", f"=Count_Triangle!B{t}", f_link, '#,##0')
    put(ws, f"D{r}", f"=Count_Triangle!E{t}", f_link, '#,##0')
    put(ws, f"E{r}", f"=D{r}/B{r}*1000", f_norm, NUM1)
    put(ws, f"F{r}", f"=Reserve_Summary!G{r}", f_link, INR)
    put(ws, f"G{r}", f"=F{r}/D{r}", f_norm, INR)
    put(ws, f"H{r}", f"=F{r}/B{r}", f_norm, INR)
    put(ws, f"I{r}", f"=Exposure_Premium!D{r}", f_link, INR)
    put(ws, f"J{r}", f"=H{r}/I{r}", f_norm, PCT)
    if i == 0:
        for c in "KLMN": put(ws, f"{c}{r}", None)
    else:
        put(ws, f"K{r}", f"=E{r}/E{r-1}-1", f_norm, PCT)
        put(ws, f"L{r}", f"=G{r}/G{r-1}-1", f_norm, PCT)
        put(ws, f"M{r}", f"=H{r}/H{r-1}-1", f_norm, PCT)
        put(ws, f"N{r}", f"=I{r}/I{r-1}-1", f_norm, PCT)
put(ws, "A14", "CAGR 2018-2025", f_bold, fill=fill_tot)
for c in "BCDFJKLMN": put(ws, f"{c}14", None, fill=fill_tot)
for c in "EGHI":
    put(ws, f"{c}14", f"=({c}12/{c}5)^(1/($A$12-$A$5))-1", f_bold, PCT, fill_tot)
put(ws, "A16", "Reading the trend: pure premium (cost per member) grows faster than premium per member, so loss ratios drift upward - the pricing/reserving issue an actuary would flag.", border=False)
ws.column_dimensions["A"].width = 16
for j in range(1, 14): ws.column_dimensions[col(j)].width = 16
ws.freeze_panes = "B5"

# =====================================================================  VALIDATION
ws = wb.create_sheet("Validation")
title(ws, "Validation: Estimated vs True Ultimate", "True ultimate comes from the simulation (blue) and would be unknown in a real reserving exercise.")
header(ws, 4, ["Accident year", "TRUE ultimate (simulated)", "CL paid", "CL incurred", "Bornhuetter-Ferguson", "Selected",
               "Error: CL paid", "Error: CL incurred", "Error: BF", "Error: Selected"])
ws.row_dimensions[4].height = 32
for i, ay in enumerate(AYS):
    r = 5 + i
    put(ws, f"A{r}", ay, f_bold, "0")
    put(ws, f"B{r}", int(truth.true_ultimate_cost[i]), f_input, INR)
    put(ws, f"C{r}", f"=Reserve_Summary!F{r}", f_link, INR)
    put(ws, f"D{r}", f"=Reserve_Summary!G{r}", f_link, INR)
    put(ws, f"E{r}", f"=Reserve_Summary!I{r}", f_link, INR)
    put(ws, f"F{r}", f"=Reserve_Summary!J{r}", f_link, INR)
    for c, src in zip("GHIJ", "CDEF"):
        put(ws, f"{c}{r}", f"={src}{r}/$B{r}-1", f_norm, PCT2)
put(ws, "A13", "Total", f_bold, fill=fill_tot)
for c in "BCDEF": put(ws, f"{c}13", f"=SUM({c}5:{c}12)", f_bold, INR, fill_tot)
for c, src in zip("GHIJ", "CDEF"): put(ws, f"{c}13", f"={src}13/$B13-1", f_bold, PCT2, fill_tot)
put(ws, "A14", "Mean abs. error", f_bold, fill=fill_tot)
for c in "BCDEF": put(ws, f"{c}14", None, fill=fill_tot)
for c in "GHIJ": put(ws, f"{c}14", f"=SUMPRODUCT(ABS({c}5:{c}12))/COUNT({c}5:{c}12)", f_bold, PCT2, fill_tot)
put(ws, "A16", "Caution: simulated patterns are stable, so all methods look accurate. Real books are noisier. Use this sheet to compare methods, not to claim real-world accuracy.", border=False)
ws.column_dimensions["A"].width = 16
for j in range(1, 10): ws.column_dimensions[col(j)].width = 18
ws.freeze_panes = "B5"

# =====================================================================  PY RECONCILIATION
ws = wb.create_sheet("PY_Reconciliation")
title(ws, "Prior-Year Reconciliation: 2024 vs 2025 Valuation (Incurred Chain-Ladder)",
      "Compares what the 2024 factors expected to emerge during 2025 with what actually emerged, and splits the movement in ultimates.")
put(ws, "A4", "Factors at the 2024 valuation (drop the 2025 diagonal) vs 2025", f_bold, border=False)
header(ws, 5, ["Development year"] + [str(j + 1) for j in range(N)])
put(ws, "A6", "VW age-to-age, 2024 vintage", f_bold); put(ws, "A7", "CDF, 2024 vintage", f_bold); put(ws, "A8", "CDF, 2025 (from Incurred_Triangle)", f_bold)
for j in range(N - 1):
    c0 = col(j + 1)
    if j <= N - 3:
        n = (N - 2) - j
        num, den = col(j + 2), col(j + 1)
        put(ws, f"{c0}6", f"=SUM(Incurred_Triangle!{num}5:{num}{4+n})/SUM(Incurred_Triangle!{den}5:{den}{4+n})", f_link, FAC)
    else:
        put(ws, f"{c0}6", "=Assumptions!$B$11", f_link, FAC)
put(ws, f"{col(N)}6", None)
put(ws, f"{col(N)}7", "=Assumptions!$B$8", f_link, FAC)
for j in range(N - 2, -1, -1):
    put(ws, f"{col(j+1)}7", f"={col(j+1)}6*{col(j+2)}7", f_norm, FAC)
for j in range(N):
    put(ws, f"{col(j+1)}8", f"=Incurred_Triangle!{col(j+1)}30", f_link, FAC)

header(ws, 11, ["Accident year", "Dev year at 2024", "Actual incurred 2024", "Expected incurred 2025", "Actual incurred 2025",
                "Actual - Expected", "Ultimate est. 2024", "Ultimate est. 2025", "Change in ultimate",
                "of which: actual vs expected", "of which: factor update", "Check (should be 0)"])
ws.row_dimensions[11].height = 44
for i in range(N - 1):
    r = 12 + i
    rng_ = f"Incurred_Triangle!$B{5+i}:$I{5+i}"
    put(ws, f"A{r}", AYS[i], f_bold, "0")
    put(ws, f"B{r}", f"=Assumptions!$B$5-A{r}", f_norm, "0")
    put(ws, f"C{r}", f"=INDEX({rng_},B{r})", f_link, INR)
    put(ws, f"D{r}", f"=C{r}*INDEX($B$6:$I$6,B{r})", f_norm, INR)
    put(ws, f"E{r}", f"=INDEX({rng_},B{r}+1)", f_link, INR)
    put(ws, f"F{r}", f"=E{r}-D{r}", f_norm, INR)
    put(ws, f"G{r}", f"=C{r}*INDEX($B$7:$I$7,B{r})", f_norm, INR)
    put(ws, f"H{r}", f"=Incurred_Triangle!E{34+i}", f_link, INR)
    put(ws, f"I{r}", f"=H{r}-G{r}", f_norm, INR)
    put(ws, f"J{r}", f"=F{r}*INDEX($B$8:$I$8,B{r}+1)", f_norm, INR)
    put(ws, f"K{r}", f"=D{r}*(INDEX($B$8:$I$8,B{r}+1)-INDEX($B$7:$I$7,B{r}+1))", f_norm, INR)
    put(ws, f"L{r}", f"=I{r}-J{r}-K{r}", f_norm, '#,##0.00;(#,##0.00);"-"')
put(ws, "A19", "Total", f_bold, fill=fill_tot)
put(ws, "B19", None, fill=fill_tot)
for c in "CDEFGHIJKL": put(ws, f"{c}19", f"=SUM({c}12:{c}18)", f_bold, INR, fill_tot)
put(ws, "A20", "New accident year 2025 (ultimate)", f_bold)
put(ws, "H20", "=Incurred_Triangle!E41", f_link, INR)
put(ws, "A22", "How to read this", f_bold, border=False)
notes = [
    "Expected incurred 2025 = actual 2024 incurred x the 2024-vintage link ratio. Actual - Expected shows whether claims came in better or worse than assumed.",
    "Change in ultimate = (Actual - Expected) x 2025 CDF  +  Expected x (2025 CDF - 2024 CDF). The check column proves the split is exact.",
    "In this simulation the movements are small because the underlying development pattern never changes; real books show larger moves.",
]
for k, t in enumerate(notes): put(ws, f"A{23+k}", f"{k+1}. {t}", border=False)
ws.column_dimensions["A"].width = 36
for j in range(1, 12): ws.column_dimensions[col(j)].width = 18
ws.freeze_panes = "B12"

wb.move_sheet("Data_Quality", offset=0)
wb.save("Health_Claims_Reserving_Model.xlsx")
print("saved")
