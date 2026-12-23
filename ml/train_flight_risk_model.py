"""
Enterprise HR Attrition & Flight-Risk Analytics
Reproducible Flight-Risk Predictive Model (L2-Regularized Logistic Regression via IRLS)

Zero external dependencies (Python 3 standard library only).
- Reads raw Excel dataset directly from .xlsx (OOXML XML parser).
- Runs 5-fold Stratified Cross-Validation to verify out-of-sample ROC-AUC and tier calibration.
- Fits final L2 Logistic Regression (lambda = 20.0) on all 1,470 records.
- Outputs standardized feature weights (for Page 3 ML Drivers visual) and exact unstandardized
  coefficients (embedded directly inside Power Query M in Fact_HR_Attrition.tmdl for
  zero-dependency Power BI refresh).
"""

import json
import math
import statistics
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

EXCEL_PATH = Path(r"d:\ME\TP\GBS BI HUB - BI Analyst - HR Attrition Case Study (1) (1).xlsx")
SHEET_NAME = "WA_Fn-UseC_-HR-Employee-Attriti"
L2_LAMBDA = 20.0

NUMERIC_FEATURES = [
    "Age",
    "DailyRate",
    "DistanceFromHome",
    "Education",
    "EnvironmentSatisfaction",
    "HourlyRate",
    "JobInvolvement",
    "JobLevel",
    "JobSatisfaction",
    "MonthlyIncome",
    "MonthlyRate",
    "NumCompaniesWorked",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
]

BINARY_INDICATORS = [
    ("OverTime_Yes", lambda r: 1.0 if r["OverTime"] == "Yes" else 0.0),
    ("Travel_Freq", lambda r: 1.0 if r["BusinessTravel"] == "Travel_Frequently" else 0.0),
    ("Travel_Non", lambda r: 1.0 if r["BusinessTravel"] == "Non-Travel" else 0.0),
    ("Marital_Single", lambda r: 1.0 if r["MaritalStatus"] == "Single" else 0.0),
    ("Marital_Divorced", lambda r: 1.0 if r["MaritalStatus"] == "Divorced" else 0.0),
    ("Gender_Male", lambda r: 1.0 if r["Gender"] == "Male" else 0.0),
    ("Dept_Sales", lambda r: 1.0 if r["Department"] == "Sales" else 0.0),
    ("Dept_HR", lambda r: 1.0 if r["Department"] == "Human Resources" else 0.0),
    ("Role_SalesRep", lambda r: 1.0 if r["JobRole"] == "Sales Representative" else 0.0),
    ("Role_LabTech", lambda r: 1.0 if r["JobRole"] == "Laboratory Technician" else 0.0),
    ("Role_SalesExec", lambda r: 1.0 if r["JobRole"] == "Sales Executive" else 0.0),
    ("Role_ResSci", lambda r: 1.0 if r["JobRole"] == "Research Scientist" else 0.0),
    ("Role_HR", lambda r: 1.0 if r["JobRole"] == "Human Resources" else 0.0),
]

FEATURE_LABELS = {
    "OverTime_Yes": "OverTime = Yes",
    "Travel_Freq": "Frequent Travel",
    "YearsSinceLastPromotion": "Years Since Last Promotion",
    "JobSatisfaction": "Job Satisfaction",
    "EnvironmentSatisfaction": "Environment Satisfaction",
    "NumCompaniesWorked": "Prior Companies Worked",
    "Role_LabTech": "Role: Lab Technician",
    "JobInvolvement": "Job Involvement",
    "Marital_Single": "Marital Status: Single",
    "YearsInCurrentRole": "Years in Current Role",
    "YearsWithCurrManager": "Years with Manager",
    "DistanceFromHome": "Commute Distance",
    "Age": "Employee Age",
    "TotalWorkingYears": "Total Working Years",
    "Role_SalesRep": "Role: Sales Representative",
    "Dept_Sales": "Department: Sales",
    "StockOptionLevel": "Stock Option Level",
    "WorkLifeBalance": "Work-Life Balance",
    "RelationshipSatisfaction": "Relationship Satisfaction",
    "TrainingTimesLastYear": "Training Sessions / Yr",
    "Travel_Non": "Non-Travel",
    "YearsAtCompany": "Years at Company",
}


def load_excel_sheet(xlsx_path: Path, target_sheet: str):
    ns = {
        "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }
    with zipfile.ZipFile(xlsx_path, "r") as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rel_map = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        sheet_target = None
        for sh in wb.findall(".//main:sheet", ns):
            if sh.attrib["name"] == target_sheet:
                rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                sheet_target = "xl/" + rel_map[rid].lstrip("/")
                break
        if not sheet_target:
            raise ValueError(f"Sheet '{target_sheet}' not found in {xlsx_path}")

        shared_strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst.findall("main:si", ns):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//main:t", ns)))

        ws = ET.fromstring(z.read(sheet_target))
        rows = []
        for row in ws.findall(".//main:sheetData/main:row", ns):
            vals = {}
            for c in row.findall("main:c", ns):
                ref = c.attrib["r"]
                col_letters = "".join(ch for ch in ref if ch.isalpha())
                col_idx = 0
                for ch in col_letters:
                    col_idx = col_idx * 26 + (ord(ch.upper()) - ord("A") + 1)
                t = c.attrib.get("t")
                v_el = c.find("main:v", ns)
                if v_el is None:
                    val = ""
                elif t == "s":
                    val = shared_strings[int(v_el.text)]
                else:
                    raw = v_el.text
                    try:
                        f = float(raw)
                        val = int(f) if f.is_integer() else f
                    except (TypeError, ValueError):
                        val = raw
                vals[col_idx - 1] = val
            if vals:
                max_c = max(vals.keys())
                rows.append([vals.get(i, "") for i in range(max_c + 1)])

    headers = rows[0]
    return [dict(zip(headers, r)) for r in rows[1:]]


def extract_features(records):
    feature_names = list(NUMERIC_FEATURES) + [name for name, _ in BINARY_INDICATORS]
    X = []
    y = []
    for r in records:
        row_vec = [float(r[col]) for col in NUMERIC_FEATURES]
        for _, fn in BINARY_INDICATORS:
            row_vec.append(fn(r))
        X.append(row_vec)
        y.append(1.0 if r["Attrition"] == "Yes" else 0.0)
    return feature_names, X, y


def standardize_fit(X):
    n = len(X)
    p = len(X[0])
    means = [sum(X[i][j] for i in range(n)) / n for j in range(p)]
    stds = []
    for j in range(p):
        var = sum((X[i][j] - means[j]) ** 2 for i in range(n)) / n
        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)
    Xs = [[(X[i][j] - means[j]) / stds[j] for j in range(p)] for i in range(n)]
    return Xs, means, stds


def standardize_transform(X, means, stds):
    p = len(means)
    return [[(row[j] - means[j]) / stds[j] for j in range(p)] for row in X]


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def solve_linear_system(A, b):
    """Gaussian elimination with partial pivoting."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[pivot] = M[pivot], M[col]
        diag = M[col][col]
        if abs(diag) < 1e-12:
            diag = 1e-12
        for j in range(col, n + 1):
            M[col][j] /= diag
        for r in range(n):
            if r != col:
                factor = M[r][col]
                if factor != 0.0:
                    for j in range(col, n + 1):
                        M[r][j] -= factor * M[col][j]
    return [M[i][n] for i in range(n)]


def fit_logistic_irls(Xs, y, lam=L2_LAMBDA, max_iter=15, tol=1e-8):
    """Exact Newton-Raphson / IRLS solver for L2-regularized Logistic Regression."""
    n = len(Xs)
    p = len(Xs[0])
    d = p + 1  # index 0 = intercept (unpenalized)
    X_aug = [[1.0] + row for row in Xs]
    w = [0.0] * d

    for _ in range(max_iter):
        probs = [sigmoid(sum(w[k] * X_aug[i][k] for k in range(d))) for i in range(n)]
        grad = [0.0] * d
        H = [[0.0] * d for _ in range(d)]

        for i in range(n):
            err = probs[i] - y[i]
            wi = max(probs[i] * (1.0 - probs[i]), 1e-9)
            xi = X_aug[i]
            for j in range(d):
                xij = xi[j]
                grad[j] += xij * err
                w_xij = wi * xij
                for k in range(j, d):
                    H[j][k] += w_xij * xi[k]

        for j in range(d):
            for k in range(j):
                H[j][k] = H[k][j]

        # L2 regularization on feature weights only (not intercept)
        for j in range(1, d):
            grad[j] += lam * w[j]
            H[j][j] += lam

        step = solve_linear_system(H, grad)
        max_step = max(abs(s) for s in step)
        w = [w[j] - step[j] for j in range(d)]
        if max_step < tol:
            break

    return w[0], w[1:]


def predict_probs(Xs, intercept, weights):
    return [sigmoid(intercept + sum(weights[j] * row[j] for j in range(len(weights)))) for row in Xs]


def roc_auc_score(y_true, y_score):
    pairs = sorted(zip(y_score, y_true), key=lambda t: t[0])
    n_pos = sum(1 for _, y in pairs if y == 1.0)
    n_neg = len(pairs) - n_pos
    rank_sum = 0.0
    i = 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j + 2) / 2.0
        for k in range(i, j + 1):
            if pairs[k][1] == 1.0:
                rank_sum += avg_rank
        i = j + 1
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def stratified_k_fold_cv(X, y, k=5, lam=L2_LAMBDA):
    pos_idx = [i for i, yi in enumerate(y) if yi == 1.0]
    neg_idx = [i for i, yi in enumerate(y) if yi == 0.0]
    folds = [[] for _ in range(k)]
    for idx, i in enumerate(pos_idx):
        folds[idx % k].append(i)
    for idx, i in enumerate(neg_idx):
        folds[idx % k].append(i)

    oof = [0.0] * len(y)
    fold_aucs = []
    for f in range(k):
        val_set = set(folds[f])
        train_idx = [i for i in range(len(y)) if i not in val_set]
        val_idx = folds[f]
        X_tr = [X[i] for i in train_idx]
        y_tr = [y[i] for i in train_idx]
        X_va = [X[i] for i in val_idx]
        y_va = [y[i] for i in val_idx]

        Xs_tr, means, stds = standardize_fit(X_tr)
        Xs_va = standardize_transform(X_va, means, stds)
        b, w = fit_logistic_irls(Xs_tr, y_tr, lam=lam)
        p_va = predict_probs(Xs_va, b, w)
        fold_aucs.append(roc_auc_score(y_va, p_va))
        for idx_pos, orig_i in enumerate(val_idx):
            oof[orig_i] = p_va[idx_pos]

    return oof, roc_auc_score(y, oof), fold_aucs


def compute_tiered_cost(r):
    annual = r["MonthlyIncome"] * 12
    lvl = r["JobLevel"]
    mult = 0.5 if lvl <= 2 else (1.0 if lvl == 3 else 1.5)
    return annual * mult


def main():
    records = load_excel_sheet(EXCEL_PATH, SHEET_NAME)
    feature_names, X, y = extract_features(records)

    # 1. 5-Fold Stratified Cross-Validation
    oof_probs, oof_auc, fold_aucs = stratified_k_fold_cv(X, y, k=5, lam=L2_LAMBDA)

    # Top-15% Recall (out-of-fold)
    ranked_oof = sorted(range(len(y)), key=lambda i: oof_probs[i], reverse=True)
    top_15_n = int(round(len(y) * 0.15))
    top_15_hits = sum(int(y[i]) for i in ranked_oof[:top_15_n])
    top_15_recall = top_15_hits / sum(y)

    # Calibration by tier (out-of-fold)
    tiers = [("High Risk (>=35%)", lambda p: p >= 0.35),
             ("Medium Risk (15%-35%)", lambda p: 0.15 <= p < 0.35),
             ("Low Risk (<15%)", lambda p: p < 0.15)]
    oof_calibration = {}
    for label, cond in tiers:
        idxs = [i for i, p in enumerate(oof_probs) if cond(p)]
        exits = sum(int(y[i]) for i in idxs)
        oof_calibration[label] = {
            "count": len(idxs),
            "exits": exits,
            "rate": exits / len(idxs) if idxs else 0.0,
        }

    # 2. Fit Final Production Model on All 1,470 Rows
    Xs, means, stds = standardize_fit(X)
    b_std, w_std = fit_logistic_irls(Xs, y, lam=L2_LAMBDA)
    full_probs = predict_probs(Xs, b_std, w_std)
    full_auc = roc_auc_score(y, full_probs)

    # Exact unstandardized linear coefficients for native Power Query M scoring:
    # z = b_raw + sum(beta_raw[j] * x[j])
    beta_raw = [w_std[j] / stds[j] for j in range(len(feature_names))]
    b_raw = b_std - sum(w_std[j] * means[j] / stds[j] for j in range(len(feature_names)))

    # Verify exact mathematical equivalence (< 1e-12)
    max_diff = 0.0
    for i, row in enumerate(X):
        z_raw = b_raw + sum(beta_raw[j] * row[j] for j in range(len(feature_names)))
        p_raw = sigmoid(z_raw)
        max_diff = max(max_diff, abs(p_raw - full_probs[i]))
    assert max_diff < 1e-10, f"Unstandardized mismatch: {max_diff}"

    # Active Workforce Expected Loss Summary
    active_summary = {"High Risk": [0, 0, 0.0, 0.0], "Medium Risk": [0, 0, 0.0, 0.0], "Low Risk": [0, 0, 0.0, 0.0]}
    active_watchlist = []
    for r, prob in zip(records, full_probs):
        if r["Attrition"] == "No":
            cost = compute_tiered_cost(r)
            exp_loss = prob * cost
            hi_talent = 1 if (r["PerformanceRating"] == 4 or r["JobLevel"] >= 3) else 0
            tier = "High Risk" if prob >= 0.35 else ("Medium Risk" if prob >= 0.15 else "Low Risk")
            active_summary[tier][0] += 1
            active_summary[tier][1] += hi_talent
            active_summary[tier][2] += cost
            active_summary[tier][3] += exp_loss
            active_watchlist.append({
                "EmployeeNumber": r["EmployeeNumber"],
                "Department": r["Department"],
                "JobRole": r["JobRole"],
                "JobLevel": r["JobLevel"],
                "OverTime": r["OverTime"],
                "TalentTier": "High Talent" if hi_talent else "Standard",
                "FlightRiskProb": round(prob, 4),
                "ML_RiskTier": tier,
                "TieredCost": round(cost, 2),
                "ExpectedLoss": round(exp_loss, 2),
            })

    active_watchlist.sort(key=lambda d: d["ExpectedLoss"], reverse=True)

    # Top Standardized Drivers (for Page 3)
    drivers = sorted(
        [
            {
                "key": name,
                "label": FEATURE_LABELS.get(name, name),
                "std_coef": round(w_std[j], 4),
                "abs_coef": round(abs(w_std[j]), 4),
                "direction": "Increases Risk" if w_std[j] > 0 else "Reduces Risk",
            }
            for j, name in enumerate(feature_names)
        ],
        key=lambda d: d["abs_coef"],
        reverse=True,
    )

    # Print Executive Verification Report
    print("=" * 72)
    print("HR ATTRITION FLIGHT-RISK MODEL (L2 LOGISTIC REGRESSION Â· IRLS)")
    print("=" * 72)
    print(f"Dataset Size          : {len(records):,} employees ({int(sum(y))} exits = {sum(y)/len(y)*100:.2f}%)")
    print(f"5-Fold CV ROC-AUC     : {oof_auc:.4f} (folds: {[round(a, 4) for a in fold_aucs]})")
    print(f"Full-Fit ROC-AUC      : {full_auc:.4f}")
    print(f"OOF Top-15% Recall    : {top_15_recall*100:.1f}% ({top_15_hits}/{int(sum(y))} exits)")
    print(f"Raw M Formula MaxDiff : {max_diff:.2e}")
    print("\n--- Out-of-Fold Calibration by ML Risk Tier ---")
    for label, stats in oof_calibration.items():
        print(f"  {label:<22}: n={stats['count']:>4} | exits={stats['exits']:>3} | Actual Rate={stats['rate']*100:>5.1f}%")

    print("\n--- Active Workforce Expected Attrition Loss (n=1,233) ---")
    for tier, (cnt, ht, gross, exp_l) in active_summary.items():
        print(f"  {tier:<12}: {cnt:>4} active ({ht:>3} High-Talent) | Gross=${gross/1e6:>5.2f}M | Expected Loss=${exp_l/1e6:>4.2f}M")

    act_hi_med_cnt = active_summary["High Risk"][0] + active_summary["Medium Risk"][0]
    act_hi_med_ht = active_summary["High Risk"][1] + active_summary["Medium Risk"][1]
    act_hi_med_gross = active_summary["High Risk"][2] + active_summary["Medium Risk"][2]
    act_hi_med_exp = active_summary["High Risk"][3] + active_summary["Medium Risk"][3]
    ht_exp = sum(d["ExpectedLoss"] for d in active_watchlist if d["ML_RiskTier"] in ("High Risk", "Medium Risk") and d["TalentTier"] == "High Talent")
    print(f"  Actionable (>=15%): {act_hi_med_cnt} active ({act_hi_med_ht} High-Talent) | Gross=${act_hi_med_gross/1e6:.2f}M | ExpLoss=${act_hi_med_exp/1e6:.2f}M | HT ExpLoss=${ht_exp/1e6:.2f}M ({ht_exp/act_hi_med_exp*100:.1f}%)")

    print("\n--- Top 14 Standardized ML Drivers ---")
    for idx, d in enumerate(drivers[:14], 1):
        print(f"  {idx:>2}. {d['label']:<28} {d['std_coef']:>+7.4f}  ({d['direction']})")

    # Export JSON artifact for TMDL & PBIR builder scripts
    out_artifact = {
        "oof_auc": round(oof_auc, 4),
        "full_auc": round(full_auc, 4),
        "top_15_recall": round(top_15_recall, 4),
        "oof_calibration": oof_calibration,
        "b_raw": b_raw,
        "beta_raw": {name: beta_raw[j] for j, name in enumerate(feature_names)},
        "top_drivers": drivers[:14],
        "active_summary": {
            tier: {"count": v[0], "high_talent": v[1], "gross_cost": round(v[2], 2), "expected_loss": round(v[3], 2)}
            for tier, v in active_summary.items()
        },
        "top_10_watchlist": active_watchlist[:10],
    }
    scratch_dir = Path(r"C:\Users\Ahmed\.gemini\antigravity\brain\ac346bba-2bea-4bd2-babb-d9a4120628de\scratch")
    scratch_dir.mkdir(parents=True, exist_ok=True)
    out_path = scratch_dir / "ml_model_artifacts.json"
    out_path.write_text(json.dumps(out_artifact, indent=2), encoding="utf-8")
    print(f"\nSaved model artifacts -> {out_path}")


if __name__ == "__main__":
    main()

