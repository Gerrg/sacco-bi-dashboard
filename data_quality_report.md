# Data Quality Audit Report
## Stima Sacco — Loan Portfolio Dataset
### Prepared by: [Your Name] | April 2025 | Version 1.0

---

## Executive Summary

A data quality audit was conducted across the two tables that form this project's
analytical base: `members` (600 rows) and `loans` (520 rows). **Four classes of
data quality issues** were identified, affecting between 8% and 37% of records
depending on the issue type.

The most operationally critical issue is the **referential integrity violation**:
10 loan records reference member IDs that do not exist in the members table.
These cannot be attributed to any real member and must be excluded from all
credit risk calculations. Including them would inflate PAR figures with
unauditable exposure — a regulatory compliance risk, not just an analytical one.

The most **pervasive** issue is the mixed date formatting in `disbursement_date`
(36.5% of loan rows use DD/MM/YYYY; the remainder use YYYY-MM-DD), which would
cause silent errors in any query that calculates loan age, days-to-maturity,
or PAR vintage without explicit format handling.

---

## Audit Results by Issue Type

### Issue 1 — Missing Values

| Table | Column | Missing Count | Missing Rate | Root Cause (Assessed) |
|---|---|---|---|---|
| members | `employer_name` | 60 / 600 | **10.0%** | Self-employed members onboarded without employer verification |
| members | `phone_number` | 48 / 600 | **8.0%** | Legacy records created before mobile number was a mandatory field |
| loans | `credit_score` | 62 / 520 | **11.9%** | Loans disbursed before CRB integration was implemented |
| loans | `guarantor_member_id` | 46 / 520 | **8.8%** | Unsecured loan products where guarantor is not required |

**Business risk — `credit_score` missingness:**
The 62 loans with no credit score are not missing at random. They are likely the
oldest loans in the book — disbursed under pre-CRB origination standards that
were less stringent. Any predictive model trained on credit score will exhibit
**survivorship bias** if these rows are dropped: the model would be trained only
on loans that passed through the newer, stricter screening process, and would
not generalise to the risk profile of the older cohort.

**Recommended resolution:**
- `employer_name`: Flag as unknown; do not impute. Create binary indicator
  `employer_known` (1/0) for use in segmentation.
- `phone_number`: Outreach campaign to update; acceptable to leave null
  in analytical datasets.
- `credit_score`: Do not impute with mean or median. If used in modelling,
  either treat missingness as a feature category ("No CRB score") or build
  a separate model for the pre-CRB cohort.
- `guarantor_member_id`: Expected null for unsecured products. Document
  which loan products require guarantors and validate that only those products
  have non-null values.

---

### Issue 2 — Inconsistent Date Formatting

| Table | Column | Format A (YYYY-MM-DD) | Format B (DD/MM/YYYY) | Total Affected |
|---|---|---|---|---|
| loans | `disbursement_date` | 330 rows (63.5%) | **190 rows (36.5%)** | 190 rows |
| members | `date_joined` | ~65% | ~35% | ~210 rows |

**Root cause:** This is a classic core banking system migration artefact.
Records created before the migration used DD/MM/YYYY (the legacy system's
default locale). Records created after migration use YYYY-MM-DD (ISO 8601,
the new system's standard). The cutover date is not recorded in the dataset.

**Business risk:**
Any query that casts `disbursement_date` directly to a DATE type without
format detection will silently misparse DD/MM/YYYY records. For example,
the date `05/12/2023` (5 December) would be parsed as `2005-12-20` or
return NULL, depending on the database engine. This would corrupt:
- Loan age calculations
- Days-in-arrears derivations (and therefore PAR classification)
- Vintage cohort analyses
- Repayment schedule projections

**How it was handled in this project:**
Every query that references a date column uses an explicit format-detection
CASE expression:
```sql
CASE
    WHEN disbursement_date LIKE '__/__/____'
        THEN TO_DATE(disbursement_date, 'DD/MM/YYYY')
    ELSE disbursement_date::DATE
END
```

**Recommended permanent resolution:**
```sql
-- One-time ETL fix (run once, then enforce DATE type at schema level)
UPDATE loans
SET disbursement_date_iso = CASE
    WHEN disbursement_date LIKE '__/__/____'
        THEN TO_DATE(disbursement_date, 'DD/MM/YYYY')
    ELSE disbursement_date::DATE
END;

ALTER TABLE loans ADD COLUMN disbursement_date_iso DATE;
-- Drop the VARCHAR column after validation
```

---

### Issue 3 — Inconsistent Categorical Formatting

| Table | Column | Canonical Format | Affected Rows | Rate |
|---|---|---|---|---|
| members | `membership_tier` | Title Case (e.g., "Gold") | **201 / 600** | **33.5%** |

**Variants observed in raw data:**

| Raw Value | Count | Problem |
|---|---|---|
| `Gold` | 100 | ✅ Canonical |
| `gold` | ~26 | All-lowercase |
| `GOLD` | ~24 | All-uppercase |
| `Gold ` | ~17 | Trailing space |
| `BRONZE` | ~17 | Uppercase |
| `silver` | ~26 | Lowercase |
| `Platinum ` | ~15 | Trailing space |

**Business risk:**
A `GROUP BY membership_tier` query on the raw column returns up to 12 distinct
values instead of 4. Any report segmenting members by tier — for example,
calculating average loan size by tier, or identifying which tier has the
highest churn rate — will produce fragmented, incorrect results.
The "Gold" tier would appear to have 100 members when it actually has
~149 after consolidation.

**How it was handled in this project:**
```sql
INITCAP(TRIM(membership_tier)) AS membership_tier_clean
```
Applied in the first CTE of every query that segments by tier.

**Recommended permanent resolution:**
```sql
UPDATE members
SET membership_tier = INITCAP(TRIM(membership_tier));

-- Add a CHECK constraint to prevent future corruption
ALTER TABLE members ADD CONSTRAINT chk_membership_tier
CHECK (membership_tier IN ('Bronze', 'Silver', 'Gold', 'Platinum'));
```

---

### Issue 4 — Referential Integrity Violation

| Parent Table | Child Table | FK Column | Orphaned Records | Rate |
|---|---|---|---|---|
| members | loans | `member_id` | **10 / 520** | **1.9%** |

**What this means:**
10 loan accounts in the `loans` table reference `member_id` values that do
not exist in the `members` table. These are loan accounts with no traceable
member — they cannot be matched to a name, employer, deposit balance, or
membership tier.

**Possible root causes (to investigate):**
1. Member account was deleted from the members table without first closing
   associated loan accounts (hard delete without cascading FK constraint)
2. Data entry error at loan origination — wrong member ID keyed in
3. Member records were migrated from an old system but the member ID
   format changed, and the loans table was not updated

**Why this is a regulatory risk, not just a data inconvenience:**
SASRA requires that every loan in a SACCO's portfolio can be traced to a
named, registered member. A loan with no traceable member is an
unauditable asset. In a regulatory examination, 10 such records would
require a written explanation and remediation plan.

**How it was handled in this project:**
All five SQL queries exclude orphaned records explicitly:
```sql
WHERE member_id IN (SELECT member_id FROM members)
```

**Recommended permanent resolution:**
```sql
-- Step 1: Identify and investigate each orphaned record
SELECT loan_id, member_id, loan_amount_kes, loan_status
FROM loans
WHERE member_id NOT IN (SELECT member_id FROM members);

-- Step 2: Attempt to match to correct member via guarantor or branch records
-- Step 3: If match found, UPDATE loans SET member_id = <correct_id>
-- Step 4: If no match possible, escalate to compliance team for write-off review

-- Step 5: Add FK constraint to prevent recurrence
ALTER TABLE loans ADD CONSTRAINT fk_member_id
FOREIGN KEY (member_id) REFERENCES members(member_id);
```

---

### Issue 5 — Statistical Outliers

| Table | Column | Outlier Definition | Count | Max Value |
|---|---|---|---|---|
| members | `share_capital_kes` | > mean + 3×SD | 3 | ~KES 450,000 |
| loans | `loan_amount_kes` | > mean + 3×SD | 4 | ~KES 12,000,000 |

**Business context:**
Unlike the other four issue types, these outliers are not data errors.
They represent real edge cases: high-net-worth corporate members with
unusually large share capital, and large institutional development loans
that exist in the product mix.

**Risk for analysis:**
These outliers should be excluded from:
- Average loan size KPI cards (they inflate the mean significantly)
- Any normality-assuming statistical models

They should be **retained** in:
- Total portfolio exposure calculations (they are real obligations)
- PAR and NPL calculations (they contribute real risk)
- Segment-level analysis (they belong in their product/branch segment)

**Recommended handling:**
```sql
-- Use median rather than mean for "typical loan size" KPIs
SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY loan_amount_kes)
    AS median_loan_kes
FROM loans;

-- Flag outliers for separate reporting rather than exclusion
SELECT loan_id, loan_amount_kes,
    CASE WHEN loan_amount_kes > (
        SELECT AVG(loan_amount_kes) + 3 * STDDEV(loan_amount_kes) FROM loans
    ) THEN 'Large Corporate / Institutional' ELSE 'Standard' END AS loan_size_category
FROM loans;
```

---

## Data Quality Scorecard

| Dimension | Score | Notes |
|---|---|---|
| Completeness | 🟡 **Moderate** | 8–12% missing on 4 columns; acceptable if root cause is documented |
| Consistency | 🔴 **Poor** | 36.5% date format inconsistency; 33.5% tier formatting errors |
| Integrity | 🔴 **Poor** | 10 FK violations — regulatory risk |
| Accuracy | 🟡 **Moderate** | Outliers are real values, not errors; no impossible values detected |
| Timeliness | ✅ **Good** | Data covers 2022–2024; no stale records beyond 3-year window |

**Overall data readiness for analytical use:** 🟡 **Conditionally fit for purpose**
— usable after applying the cleaning transformations documented in `dashboard.py`
and `sql_queries.sql`. Not suitable for regulatory submission without
the permanent schema-level fixes recommended above.

---

*Data Quality Report | Stima Sacco Portfolio Project | April 2025*
*Contact: [Your Name] | [your.email@domain.com]*
