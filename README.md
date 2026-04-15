# Diagnosing Stima Sacco's Loan Portfolio Risk
### A diagnostic and predictive analysis of non-performing loan concentration built to reflect the data environment of Stima DT Savings and Credit Cooperative Society Limited.

---

## Business Context

Stima DT Sacco lends money to its members — primarily Kenya Power and Lighting Company (KPLC) employees — using their pooled deposits as the funding base. Members borrow against their savings, repay through payroll deduction, and the margin between deposit cost and loan interest generates the surplus that sustains the Sacco. When loans stop performing, that surplus shrinks, new disbursements become constrained, and the regulator — the Sacco Societies Regulatory Authority (SASRA) — takes notice. This project analyses the Sacco's loan portfolio and member deposit data to identify where credit quality is breaking down, which products and branches are driving it, and what the Head of Research needs to put in front of the board before SASRA intervenes.

---

## The Analytical Question

**Which loan products and branches are responsible for the Sacco's Portfolio at Risk exceeding the SASRA regulatory ceiling, and what is the quantified cost of allowing non-payroll-deduction repayment modes to persist?**

---

## What I Found

- The PAR30 ratio across the full active portfolio is **18.72%** — 3.7 times the SASRA regulatory ceiling of 5% — and it has been elevated consistently across 2022 (19.70%), 2023 (17.46%), and 2024 (19.17%), confirming this is a structural problem, not a single bad year.
- NBI-001 (Nairobi) and KSM-001 (Kisumu) are the two worst-performing branches with PAR30 ratios of **34.6%** and **32.6%** respectively, while NKR-001 (Nakuru) sits at **8.4%** — the problem is geographically concentrated, not portfolio-wide, and remediation sequencing matters.
- Members repaying via Direct Deposit carry an NPL ratio of **29.3%** versus **14.4%** for Payroll Deduction — a 14.93 percentage-point differential that translates to approximately **KES 2.36M in incremental NPL exposure** attributable purely to repayment mode, a cost the Sacco is absorbing for a policy it controls.

---

## What I Recommended

The Credit Risk team should implement a 60-day disbursement moratorium on unsecured loans at NBI-001 and KSM-001, concurrent with an arrears recovery campaign targeting PAR30-89 accounts before they migrate into NPL, with success measured by PAR30 declining from 18.72% to below 12% within 90 days as tracked on the live dashboard.

---

## How to Run the Project

1. `pip install -r requirements.txt`
2. `python generate_data.py` *(optional — CSVs already included)*
3. `streamlit run dashboard.py`
4. Load `sql_queries.sql` into any PostgreSQL instance after importing the CSVs via `\COPY`

---

## Project Structure

```
stima-sacco-analyst/
│
├── README.md                ← Start here. Business context and key findings.
├── requirements.txt         ← Exact package versions for reproducibility.
│
├── generate_data.py         ← Reproducible seed-controlled data generation.
│                              Run to regenerate members.csv and loans.csv.
├── members.csv              ← 600 synthetic member records. Primary/dimension table.
├── loans.csv                ← 520 synthetic loan records. Fact table.
│                              Joins to members on member_id.
│
├── dashboard.py             ← Single-file Streamlit dashboard.
│                              Requires members.csv and loans.csv in same directory.
├── sql_queries.sql          ← 6 analytical queries. Standalone, immediately runnable
│                              in PostgreSQL. Includes date format-detection logic and
│                              FK orphan exclusion on every query.
│
├── interview_prep.md        ← Full interview preparation: 90-second pitch, analytics
│                              layer coverage, 5 technical Q&As, 3 business Q&As,
│                              diagnostic story, stakeholder communication note,
│                              defence note, and two extension ideas.
└── data_quality_report.md   ← Standalone audit covering 4 issue classes with
                               remediation SQL and business risk per issue.
```

---

## Analytics Layers Covered

| Layer | Output | Business question it answers |
|---|---|---|
| **Descriptive** | PAR30 KPI card (Query 4), data quality audit (Query 3) | What is the current state of the portfolio and what data can I trust? |
| **Diagnostic** | Branch × product NPL decomposition (Query 5), deposit utilisation by tier (Query 2), running NPL by branch (Query 1) | Where is credit quality breaking down, which segments are driving it, and how did we get here? |
| **Predictive** | 3-period moving average NPL projection (dashboard trend chart) | If current trends continue, where will PAR30 be in 3 months? |
| **Prescriptive** | Repayment mode cost quantification (Query 6), recommendation section | What specific action should be taken, by whom, measured how, and by when? |

---

## Skills Demonstrated

| Technical | Business |
|---|---|
| Window functions — running NPL exposure, branch-level severity ranking | Regulatory interpretation — SASRA PAR30 ceiling applied as hard operational benchmark |
| Multi-CTE query design with inline data quality remediation | Credit risk segmentation by product, branch, repayment mode, and membership tier |
| Referential integrity detection and FK orphan exclusion | Translating data quality failures into regulatory audit and compliance risk |
| Mixed date format normalisation (DD/MM/YYYY ↔ YYYY-MM-DD) across 36.5% of loan records | Quantifying the KES cost of a controllable policy decision (repayment mode) |
| Streamlit dashboard with global filter, trend projection, and executive narrative header | Executive communication — finding → implication → named action → measurable success metric |
