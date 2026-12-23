# Enterprise HR Attrition & Flight-Risk Intelligence

[![Live Showcase](https://img.shields.io/badge/Live%20Showcase-GitHub%20Pages-3F72AF?style=for-the-badge&logo=githubpages&logoColor=white)](https://ahmedelsayed7115.github.io/hr-talent-performance-analytics/)
[![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%2B%20PBIX-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](HR_Attrition_Executive_Dashboard.pbix)
[![Python ML](https://img.shields.io/badge/Python-0.8395%20ROC--AUC-3776AB?style=for-the-badge&logo=python&logoColor=white)](ml/train_flight_risk_model.py)
[![SQL](https://img.shields.io/badge/SQL-Attrition%20Audit-0EA5E9?style=for-the-badge&logo=postgresql&logoColor=white)](sql/hr_attrition_analysis.sql)

> **End-to-end People Analytics & Predictive Retention Suite** — diagnosing **$10.57M** in tiered replacement cost (**$7.17M** regrettable High-Talent loss) across **1,470** employees (`237` exits, `16.1%` baseline attrition), powered by an **11-table Star Schema**, **134 `VAR`/`RETURN` DAX measures**, a **pure-Python 5-fold cross-validated L2 Logistic Regression flight-risk model (`0.8395 ROC-AUC`)** embedded directly in Power Query M, and an interactive **What-If ROI simulator** projecting **$1.75M** in annual retention savings.

🌐 **[Explore the Live Interactive Showcase →](https://ahmedelsayed7115.github.io/hr-talent-performance-analytics/)**

---

## Executive Findings (`n = 1,470` | `237` Exits | `1,233` Active)

| KPI / Diagnostic | Verified Result | Business Impact |
| :--- | :--- | :--- |
| **Baseline Attrition & Tiered Cost** | **16.1%** (`237` exits) · **$10.57M** | Tiered SHRM replacement model (`0.5×` L1–2, `1.0×` L3, `1.5×` L4–5 annual salary) |
| **Regrettable High-Talent Loss** | **$7.17M** (`67.8%` of total cost) | Performance Rating 4 or Job Level 3+ exits drive over two-thirds of financial damage |
| **Compounding MECE Risk Pillars** | **3.6% → 65.9%** (`18.3×` escalation) | Employees hit by Burnout + Pay/Equity + Culture churn at `65.9%` (`54/82`) vs. `3.6%` (`9/249`) baseline |
| **OverTime Burnout Multiplier** | **2.9× overall** (`66.7%` Sales Reps · `11.1×` Managers) | OverTime is the #1 independent ML predictor (`+0.710` standardized beta) |
| **Early-Tenure Cliff & Salary Hike Mirage** | **34.9%** in Year 0–1 · **16.4%** on `≥20%` hikes | Year 0–1 churn is `2.2×` baseline; `≥20%` hikes retain no better than `11–14%` (`16.1%`) |
| **5-Fold CV Flight-Risk Model** | **0.8395 ROC-AUC** · **53.6% Top-15% Recall** | Monotonic OOF calibration: `61.0%` High / `19.5%` Medium / `5.4%` Low |
| **Active Actionable Exposure & ROI** | **336** active staff (`$3.51M` Expected Loss) | `74` High-Risk + `262` Medium-Risk (`75` High-Talent = `$1.75M`); **$1.75M** savings at 50% What-If target |

---

## 4-Page Power BI Executive Suite (`HR_Attrition_Executive_Dashboard.pbix` + `pbip/`)

1. **HR | Overview** — Baseline KPIs (`16.1%` attrition, `$10.57M` tiered cost, `$7.17M` High-Talent loss), MECE 4-pillar cost donut (`Workload & Burnout 36.9%`, `Culture 27.6%`, `Pay/Equity 25.6%`), Department volume vs. rate combo (`R&D: 133`, `Sales: 92`, `HR: 12`), Job Role churn ranking, and Year 0–1 tenure cliff (`34.9%`).
2. **HR | Root Causes** — Compounding risk across all 8 MECE pillar combinations (`3.6% → 65.9%`), OverTime burnout heatmap by Job Role, Leaver vs. Active pay gap, and High-Talent exit signals.
3. **HR | Outliers & Trends** — Tukey `1.5× IQR` outlier audit (`JobHopVelocity > 1.0/yr` = `31.2%`, high earners `>$16.6k/mo` = `4.4%`, L3 Sales Executive spike = `21.5%`), top 14 independent ML risk & protection drivers, and the annual salary hike audit.
4. **HR | Flight Risk & ROI** — Active workforce exposure (`336` actionable staff = `27.3%`; `74` High-Risk), 5-fold calibration (`61.0% / 19.5% / 5.4%`), Actionable Expected Loss by Job Role (`$3.51M` total; `$1.75M` High-Talent), interactive **Target %** What-If ROI simulator, and prioritized Active Employee Watchlist.

### Dashboard Previews

![Page 1 — HR Attrition Executive Overview](docs/assets/page1_overview.png)
![Page 2 — HR Attrition Root-Cause Drivers](docs/assets/page2_root_cause_drivers.png)
![Page 3 — Statistical Outliers & Employee Risk Explorer](docs/assets/page3_outliers_explorer.png)

---

## Repository Structure

```text
├── HR_Attrition_Executive_Dashboard.pbix      # Self-contained 4-page Power BI executive report
├── HR_Attrition_Executive_Presentation.pptx   # 6-slide executive briefing with native charts & speaker notes
├── pbip/                                      # Power BI Project source (PBIR + TMDL semantic model)
│   ├── tp.pbip
│   ├── tp.Report/                             # 4-page PBIR visual & bookmark definitions
│   └── tp.SemanticModel/                      # 11-table Star Schema, 5 *:1 relationships, 134 DAX measures
├── ml/
│   └── train_flight_risk_model.py             # Pure-Python 5-fold CV L2 Logistic Regression (IRLS, 0.8395 AUC)
├── sql/
│   └── hr_attrition_analysis.sql              # Department attrition verification query (R&D 133, Sales 92, HR 12)
└── docs/
    ├── index.html                             # Live interactive GitHub Pages showcase (Chart.js + ROI Simulator)
    └── assets/                                # High-resolution dashboard screenshots
```

---

## Methodology & Technical Architecture

- **Data Engineering & Star Schema (TMDL / Power Query M):** `0` missing values; `3` zero-variance constant columns removed (`EmployeeCount`, `Over18`, `StandardHours`); modeled into `11` tables (`Fact_HR_Attrition`, conformed dimensions, What-If parameter table, and `_Measures` with `134` `VAR`/`RETURN` DAX measures).
- **Zero-Dependency Embedded ML:** Trained L2-regularized Logistic Regression (`λ = 20.0`) via Iteratively Reweighted Least Squares (IRLS) in pure Python (`stdlib` only) with 5-fold stratified CV (`ROC-AUC = 0.8395`), then embedded the exact unstandardized coefficients directly into Power Query M (`MaxDiff = 2.22e-16`) so Power BI refreshes flight-risk probabilities natively without external Python runtime dependencies.
- **SQL Verification:** Confirmed exact department exit totals (`Research & Development: 133`, `Sales: 92`, `Human Resources: 12`).

---

## Author

**Ahmed Abdelhamid Elsayed** — Data Analyst & Business Intelligence Specialist  
[Portfolio Hub](https://ahmedelsayed7115.github.io/) · [LinkedIn](https://www.linkedin.com/in/ahmed715) · [GitHub](https://github.com/ahmedelsayed7115) · ahmedelsayed7115@gmail.com
