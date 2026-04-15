# Interview Preparation — Stima Sacco Data Analyst
### Role: Data Analyst | Company: Stima DT Savings and Credit Cooperative Society Limited
### Prepared: April 2025

---

## STEP 1 SUPPLEMENT — AUDIENCE MAP

Two distinct audiences govern the tone of everything in this project.

**Audience 1 — Technical: ICT / Data Team**
What they need: Precise, reproducible logic. SQL they can deploy into the core banking system. Data quality findings with remediation code. Clear documentation of every design decision so they can maintain and extend the work.
How they prefer to receive it: Code files, commented queries, a data quality report with schema-level fix scripts. No narrative padding. Direct language. One decision per paragraph.

**Audience 2 — Non-Technical: Head of Research and Innovation / Board**
What they need: A clear answer to "how bad is it, where is it coming from, and what do we do?" They do not need to understand SQL. They need a number, a direction, a consequence, and an action — in that order.
How they prefer to receive it: The dashboard narrative header, KPI cards with plain-language benchmark notes, chart captions written as conclusions, and the recommendation section. Maximum four sentences per finding. Active voice. No acronyms without expansion on first use.

This map is why every document in this project has two registers: the SQL files and data quality report are written for Audience 1; the README, dashboard narrative, and chart captions are written for Audience 2.

---

## 90-SECOND PITCH

I built a diagnostic and predictive portfolio project using a synthetic dataset of 600 member records and 510 loan accounts, structured to mirror the core banking and payroll environment of a SASRA-regulated SACCO. I applied SQL window functions, multi-CTE analysis, and a Streamlit dashboard to decompose the Sacco's Portfolio at Risk by branch, loan product, and repayment mode — because those are the three dimensions where a Credit Risk team can actually intervene. The most significant finding is that PAR30 sits at 18.72%, which is 3.7 times the SASRA regulatory ceiling, and the 14.93 percentage-point NPL differential between Direct Deposit and Payroll Deduction loans translates to KES 2.36 million in incremental exposure the Sacco is carrying for a repayment policy it controls. I recommended a 60-day disbursement moratorium at the two highest-risk branches — NBI-001 and KSM-001 — alongside an arrears recovery campaign targeting the PAR30-89 bucket before those accounts migrate into NPL, with a 90-day target to bring PAR30 below 12%.

**Director's note:** The phrase most likely to prompt a follow-up question is *"3.7 times the SASRA regulatory ceiling."* The interviewer will ask: *"What actually happens if a SACCO breaches the SASRA PAR threshold — what are the regulatory consequences?"* Be ready to explain that SASRA can issue a directive requiring a remediation plan, restrict new loan disbursements, impose fines, or in extreme cases place the SACCO under statutory management. The PAR30 number is not just a performance metric — it is a licence-to-operate issue.

---

## ANALYTICS LAYERS COVERAGE

### Descriptive Layer
**What I built:** The PAR30 primary KPI query (Query 4) and the data quality audit (Query 3). The KPI query calculates the single headline metric — Portfolio at Risk at the 30-day threshold — as a single-row output with a hardcoded SASRA 5% benchmark and a regulatory status flag.
**How I would explain it to an interviewer:** "Before building any model or dashboard, I needed to know what the data was actually worth — how complete it was, how consistent, and whether I could trust the numbers. The audit query tells me: four issue classes, 10 orphaned loan records, 36.5% mixed date formats, 33.5% inconsistent tier labels. The PAR30 query uses the cleaned data to produce the number the board cares about most."
**Business question it answers:** What is the current credit quality of the portfolio and can the underlying data support a reliable answer?
**Stakeholder and decision:** The Head of Research uses this in the quarterly board report to demonstrate whether the portfolio is moving toward or away from the SASRA ceiling.

### Diagnostic Layer
**What I built:** Query 1 (running NPL by branch), Query 2 (deposit utilisation by tier), and Query 5 (YoY NPL decomposition by product × branch). Together these answer: where is the problem concentrated, how did it develop over time, and which specific segments are responsible?
**How I would explain it to an interviewer:** "PAR30 at 18.72% is the headline, but 18.72% doesn't tell the Credit team what to do. The decomposition does: NBI-001 is at 34.6% and KSM-001 is at 32.6% — those two branches account for a disproportionate share of the impairment. NKR-001 is at 8.4%. That's not a portfolio problem, that's a branch management problem."
**Business question it answers:** Which products and branches are responsible, and is deterioration getting better or worse year on year?
**Stakeholder and decision:** Credit Risk Manager uses the decomposition to decide where to deploy recovery teams and which branches to restrict from new disbursements.

### Predictive Layer
**What I built:** The 3-period moving average NPL projection on the dashboard trend chart. It uses the last three months of actual NPL data to project the next three months under a continuation-of-trend assumption.
**How I would explain it to an interviewer:** "It is a simple projection, not a model — and I would say that explicitly to any stakeholder. The value is not the precision of the number; it is forcing the conversation about direction. If the line is going up, the question becomes: what would we have to do to change its direction? That is a more useful boardroom conversation than reporting the current number in isolation."
**Business question it answers:** If we take no action, where will PAR30 be in 3 months?
**Stakeholder and decision:** The Head of Research uses it to argue the urgency case — a rising trend line makes the board conversation easier than a static KPI snapshot.

### Prescriptive Layer
**What I built:** Query 6 (repayment mode cost quantification) and the dashboard recommendation section. Query 6 computes the incremental NPL exposure attributable to each non-payroll-deduction repayment mode, expressed as a KES figure. The recommendation section connects that finding to a specific action with a named owner and a measurable outcome.
**How I would explain it to an interviewer:** "The diagnostic tells you where the problem is. The prescriptive layer tells you what it is worth to fix it. Direct Deposit loans carry 29.3% NPL versus 14.4% for Payroll Deduction. That 14.93 percentage-point gap, applied to KES 15.79M in Direct Deposit exposure, is KES 2.36M in incremental impairment the Sacco is absorbing for a policy decision it can reverse. That number is actionable — the Credit Committee can use it to justify tightening the repayment mode policy at origination."
**Business question it answers:** What is the specific, quantified business cost of the most controllable risk factor, and what action would eliminate it?
**Stakeholder and decision:** Credit Committee uses it to justify a policy change requiring Payroll Deduction as the default mode for new loan applications above a defined amount.

---

## 5 TECHNICAL QUESTIONS

**Q1: Walk me through how you handled the date formatting inconsistency in `disbursement_date`.**

In the dataset, `disbursement_date` is stored as VARCHAR with a mix of DD/MM/YYYY and YYYY-MM-DD formats — 190 out of 520 rows (36.5%) use DD/MM/YYYY, the rest use ISO 8601. This is a core banking system migration artefact: records created before the cutover use the legacy locale, records after use the new standard. In every SQL query that references this column I used an explicit CASE expression: when the value matches the pattern `__/__/____` (two digits, slash, two digits, slash, four digits), I cast it using `TO_DATE(disbursement_date, 'DD/MM/YYYY')`; otherwise I cast it directly to DATE. I used positional pattern matching rather than just testing for the presence of a `/` because that is more precise — it specifically identifies the DD/MM/YYYY structure rather than any slash-containing string. The business consequence of not handling this is silent miscalculation of loan age, which corrupts PAR classification for 36.5% of the portfolio.

**Q2: In Query 2, why did you use a LEFT JOIN between members and loan exposure rather than an INNER JOIN?**

If I had used an INNER JOIN, any active member with no current loan balance would have been dropped from the output entirely. A member between loans — perhaps repaying one loan before taking the next — has a utilisation ratio of zero, which is the lowest possible risk and the highest possible cross-sell opportunity. Removing them would have overstated the average utilisation ratio and made the tier-level analysis look more stretched than it is. The LEFT JOIN retains them with a COALESCE-derived zero. The business reason: this query serves two purposes simultaneously — risk management (who is over-leveraged?) and growth analytics (who has borrowing headroom?) — and an INNER JOIN would silently destroy the growth analytics half.

**Q3: Your PAR30 query excludes Written Off loans from the denominator. Why?**

This follows the SASRA Prudential Guidelines convention. Written-off balances have already been removed from the Sacco's books as a loss recognition event — including them in the gross portfolio denominator would deflate the PAR30 ratio and make the portfolio appear healthier than it is. In our dataset, excluding the 26 Written Off loans from the denominator is a conservative choice that errs toward overstating the risk, which is correct behaviour for a regulatory metric. An analyst who inflates the denominator to bring a PAR number under a threshold is producing a number that looks better but is less auditable and less defensible to SASRA.

**Q4: The data quality audit flagged 10 loans with referential integrity violations. What did you do with them and why?**

I excluded them from all five analytical queries using `WHERE member_id IN (SELECT member_id FROM members)`. The correct production resolution is: identify each orphaned record, attempt to match it to a real member via the guarantor, employer, or branch origination records, and if no match is found, escalate to the compliance function for a write-off review. I would never include these records in a PAR calculation, because a loan with no traceable member is unauditable — and in a SASRA examination, an unauditable asset requires a written explanation. The analytical risk of including them is real: their outstanding balances would be attributed to phantom members and inflate exposure figures in any branch-level or tier-level segmentation.

**Q5: How did you ensure the dashboard updates all charts when the branch filter changes?**

The filter architecture is single-point: the `selected_branches` list produced by the sidebar multiselect is used to filter the master cleaned DataFrame once, at the top of the rendering logic. Every chart, every KPI card, and every KPI calculation below that point references only the filtered DataFrame. There is no per-chart filter logic. This matters because if each chart managed its own filter state independently, it would be possible — and it has happened in production dashboards I have reviewed — for a chart and a KPI card to show different numbers for the same metric because they evaluated the filter at different moments or with slightly different logic. Single-point filtering eliminates that class of bug entirely.

---

## 3 BUSINESS QUESTIONS

**Q1: Stima Sacco serves primarily KPLC employees. How does that concentration affect how you approach credit risk?**

It cuts both ways. On the positive side, salary-linked repayment through payroll deduction is the most reliable repayment mechanism available — our data confirms this: Payroll Deduction loans have a 14.4% NPL rate, the lowest of all modes. On the risk side, the Sacco's entire repayment engine is exposed to a single employer. A KPLC payroll disruption — a government salary freeze, a delayed pay run, a labour dispute — creates a spike in apparent arrears that has nothing to do with member creditworthiness. I would build a payroll confirmation lag indicator: track the gap between expected and actual payroll deduction confirmations per month. If that gap widens, it is an early warning of a system-driven arrears spike, not a credit quality deterioration. The Head of Research can then communicate to the board: "PAR30 moved this month because of a payroll processing delay, not because members stopped wanting to repay."

**Q2: PAR30 is at 18.72%. Is that a data problem or a business problem?**

It is both, and they need to be addressed in sequence. The data quality audit identified four issue classes including 10 orphaned loan records and 36.5% mixed date formats — both of which can produce PAR misclassification if not handled. In this project I controlled for both, and PAR30 still comes out at 18.72%. So the data problems explain some noise in the number, but they do not explain the number. The business problem is real: 19.17% of the 2024 disbursement cohort is in arrears or non-performing. That is driven by two branches — NBI-001 at 34.6% and KSM-001 at 32.6% — and by three products — Normal Loan at 40.5% NPL, Super Loan at 27.3%, and School Fees Loan at 26.7%. Fix the data quality issues and you get a more precise number. Fix the origination standards at those two branches and you move the headline.

**Q3: What would you do differently on day one compared to what you built in this project?**

Three things. First, I would connect to the actual core banking system rather than synthetic data — specifically, I would pull the repayment schedule table so I can calculate expected versus actual installment coverage per loan per month, which is more granular than days-in-arrears. Second, I would build the vintage curve: cohort loans by disbursement quarter and track PAR status at 3, 6, 12, and 24 months. This tells me whether the current NPL is driven by recent bad originations or by older loans deteriorating — the remediation strategy is different for each. Third, I would request access to the KPLC payroll confirmation data. If I can show that NPL spikes trail payroll confirmation failures by 30 to 60 days, I give the Credit team a leading indicator rather than a lagging one, and the dashboard becomes a tool for anticipating problems rather than just reporting them.

---

## DIAGNOSTIC STORY (90 seconds when spoken)

**Beat 1 — What I noticed (the signal)**
Working through the portfolio data, I noticed that PAR30 was elevated — 18.72% against a SASRA ceiling of 5% — but what caught my attention more was that this number had been elevated for three consecutive years: 19.7% in 2022, 17.5% in 2023, 19.2% in 2024. That pattern told me this was not a bad vintage or a one-off event. Something structural was holding the ratio above the regulatory ceiling.

**Beat 2 — What I investigated (the method)**
I decomposed PAR30 across two dimensions simultaneously: branch and loan product. A uniform rate across all branches would suggest a portfolio-wide underwriting problem. Concentration in specific branches would suggest a local origination, collection, or management issue. I also separated the analysis by repayment mode, because in a payroll-deduction SACCO the repayment mechanism is itself a risk variable.

**Beat 3 — What I found (the finding with a number)**
The decomposition was stark. NBI-001 was at 34.6% and KSM-001 at 32.6%. NKR-001 was at 8.4%. The same products — Normal Loan at 40.5% NPL, Super Loan at 27.3% — appeared in the worst buckets across both high-risk branches. And on repayment mode: Direct Deposit loans were at 29.3% NPL, Payroll Deduction at 14.4%. That 14.93 percentage-point gap, multiplied by KES 15.79M in Direct Deposit exposure, is KES 2.36M in additional impairment the Sacco is carrying for a policy it controls.

**Beat 4 — What I recommended (the action and the owner)**
I recommended a 60-day disbursement moratorium at NBI-001 and KSM-001 specifically — not a blanket portfolio freeze — to concentrate recovery effort where it matters. Concurrently, the Credit Committee should tighten origination policy to require Payroll Deduction as the default mode for new applications above a defined threshold. The success metric is PAR30 declining from 18.72% to below 12% within 90 days, tracked weekly on the dashboard.

---

## STAKEHOLDER COMMUNICATION NOTE

For a technical peer — an ICT analyst or a fellow data analyst — I would open with the data quality audit. I would show them the four issue classes, walk through the date normalisation logic in the SQL, and explain the FK orphan exclusion filter. They need to know the data is defensible before they will trust anything built on top of it. I would not spend time on the business narrative; they can read the numbers themselves.

For the Head of Research or a board member, I would not show a single line of SQL. I would open the dashboard on the narrative header — two sentences summarising what it covers and the single most important takeaway — then go directly to the KPI cards and the branch breakdown chart. I would read the chart caption aloud: "NBI-001 and KSM-001 account for the highest share of PAR90+ exposure — remediation should prioritise these two branches." I would leave out the data quality section entirely in this conversation; data quality is a credibility-building exercise for the analyst, not a talking point for a senior manager. What they need is: how bad, where, and what we do about it.

---

## DEFENCE NOTE

**The most challengeable decision:** Using a 3-period moving average as the projection method rather than a time-series model such as ARIMA or Holt-Winters exponential smoothing.

**Prepared response (spoken):** The 3-period moving average is not my preferred long-run forecasting method — but for this specific output and this specific audience, it is the right choice. A Holt-Winters model on 36 months of synthetic monthly data with no seasonality validation would produce confidence intervals I cannot defend and a methodology I cannot explain to the Head of Research in 90 seconds. The moving average is transparent: the audience can see exactly what it is based on, they know what it assumes, and they understand its limits. What the projection is communicating is not a precise number — it is direction. If the line is going up and we take no action, PAR30 will be higher in three months than it is today. That message is what matters. If I were staying in this role for six months and had access to a full repayment history table, I would build the vintage-cohort model and replace this projection with something more robust.

---

## EXTENSION IDEAS

**Extension 1 — Member Attrition Prediction Model**
Additional analytics layer addressed: moves Business Problem 2 from **diagnostic** (we can see which members are dormant) to **predictive** (we can identify members likely to become dormant before they do).
Additional skill required: Python with scikit-learn or XGBoost for binary classification; feature engineering on member behavioural signals (declining contribution trend, no loan activity in 12 months, employer type change); model evaluation using AUC-ROC and precision-recall on a labelled historical attrition dataset.
Business question this version cannot answer: Which specific active members are at elevated risk of withdrawing their deposits in the next 90 days, and what intervention would retain them?

**Extension 2 — Loan Repayment Cash Flow Forecast**
Additional analytics layer addressed: moves Business Problem 3 from the current **predictive** scaffold (NPL trend projection) to fully **prescriptive** — the treasury team receives a monthly cash position forecast with confidence bands, enabling them to decide how much new lending capacity to open.
Additional skill required: A repayment schedule table (loan_id × expected_date × expected_installment_kes) from the core banking system; Python with Prophet or statsmodels for seasonality decomposition on monthly repayment inflows; integration of a payroll confirmation lag variable as an exogenous regressor.
Business question this version cannot answer: Given expected repayments over the next 6 months, how much new loan disbursement capacity does the Sacco have while maintaining a liquidity buffer above the SASRA minimum?
