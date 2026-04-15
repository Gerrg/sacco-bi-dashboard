-- =============================================================================
-- Stima Sacco — Data Analyst Portfolio Project
-- SQL Queries: 6 analytical queries, standalone and runnable
-- Database: PostgreSQL
-- Tables: members (600 rows), loans (520 rows)
-- Analytics layers covered: Descriptive, Diagnostic, Predictive, Prescriptive
-- Prepared: April 2025
-- =============================================================================
-- SETUP
--   \COPY members FROM 'members.csv' CSV HEADER;
--   \COPY loans   FROM 'loans.csv'   CSV HEADER;
-- =============================================================================


-- =============================================================================
-- QUERY 1 — Window Function: Running NPL Exposure by Branch
-- Analytics layer: DIAGNOSTIC
--
-- Business question:
--   How is cumulative NPL exposure accumulating month by month within each
--   branch, and which branch reached the highest single-period deterioration?
--
-- Plain-language summary:
--   This query tracks how the total value of non-performing loans has grown
--   over time in each branch — like a running balance of bad debt.
--   The output tells the Credit Risk Manager which branch's problem has been
--   building longest, so recovery resources can be sequenced accordingly.
--
-- Decision log:
--   I used ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW rather than the
--   default RANGE frame because RANGE can produce unexpected results when
--   multiple rows share the same ORDER BY value (same disbursement month).
--   ROWS guarantees a precise cumulative total regardless of ties. I also
--   excluded the 10 orphaned FK records: attributing NPL exposure to phantom
--   members would inflate branch totals with unauditable figures, which is a
--   compliance risk in any report destined for SASRA review.
--
-- Escalation note:
--   An interviewer might ask for a 3-month rolling average NPL instead of a
--   running total, combined with a Z-score anomaly flag — this would require
--   a nested window function or a self-join on the CTE output.
-- =============================================================================

WITH monthly_npl AS (
    SELECT
        branch_code,

        -- Normalise mixed date formats: 36.5% of rows use DD/MM/YYYY
        -- Pattern '__/__/____' identifies DD/MM/YYYY positionally
        DATE_TRUNC('month',
            CASE
                WHEN disbursement_date LIKE '__/__/____'
                    THEN TO_DATE(disbursement_date, 'DD/MM/YYYY')
                ELSE disbursement_date::DATE
            END
        ) AS disbursement_month,

        -- NPL definition: >90 days overdue OR formally classified
        -- OR condition covers loans not yet batch-reclassified by the CBS
        SUM(
            CASE
                WHEN loan_status IN ('Non-Performing', 'Written Off')
                  OR days_in_arrears > 90
                THEN outstanding_balance_kes
                ELSE 0
            END
        ) AS npl_exposure_kes

    FROM loans
    WHERE member_id IN (SELECT member_id FROM members)  -- Exclude 10 orphaned records
    GROUP BY branch_code, disbursement_month
),

running_npl AS (
    SELECT
        branch_code,
        disbursement_month,
        npl_exposure_kes,

        -- Running total per branch, strict row-by-row (avoids RANGE tie issues)
        SUM(npl_exposure_kes) OVER (
            PARTITION BY branch_code
            ORDER BY disbursement_month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_npl_exposure_kes,

        -- Rank months within branch: which single month saw the worst NPL spike?
        RANK() OVER (
            PARTITION BY branch_code
            ORDER BY npl_exposure_kes DESC
        ) AS npl_severity_rank

    FROM monthly_npl
)

SELECT
    branch_code,
    disbursement_month,
    ROUND(npl_exposure_kes, 0)             AS monthly_npl_kes,
    ROUND(cumulative_npl_exposure_kes, 0)  AS running_npl_kes,
    npl_severity_rank
FROM running_npl
ORDER BY branch_code, disbursement_month;


-- =============================================================================
-- QUERY 2 — Multi-CTE: Member Deposit-to-Loan Utilisation by Tier
-- Analytics layer: DIAGNOSTIC
--
-- Business question:
--   Which membership tiers have members borrowing close to or beyond the
--   3× deposit multiplier ceiling, and how many are over-leveraged?
--
-- Plain-language summary:
--   Stima Sacco allows members to borrow up to three times their deposit
--   balance. This query calculates how much of that allowance each member
--   has used, grouped by their membership tier.
--   The output shows the Head of Research which tiers carry the most
--   over-leveraged members — a credit governance risk if the multiplier
--   rule is not being enforced at origination.
--
-- Decision log:
--   I used a LEFT JOIN between cleaned_members and member_loan_exposure
--   rather than an INNER JOIN because members with no active loans are
--   analytically meaningful — they represent zero utilisation and untapped
--   lending capacity. An INNER JOIN would silently remove them, overstate
--   the average utilisation ratio, and destroy the cross-sell opportunity
--   signal embedded in the query. The NULLIF guard on the denominator
--   prevents division-by-zero for members in an onboarding grace period
--   with zero recorded deposits.
--
-- Escalation note:
--   An interviewer might ask for a percentile distribution (NTILE or
--   PERCENTILE_CONT) of utilisation ratios within each tier, to show
--   whether over-leverage is concentrated in a few outlier members or
--   widespread across the tier — this requires window functions inside a CTE.
-- =============================================================================

-- CTE 1: Clean membership_tier — 33.5% of raw values have case/whitespace issues
WITH cleaned_members AS (
    SELECT
        member_id,
        total_deposits_kes,
        share_capital_kes,
        branch_code,
        is_active,
        INITCAP(TRIM(membership_tier)) AS membership_tier_clean
    FROM members
    WHERE is_active = 1
),

-- CTE 2: Aggregate active loan exposure per member
-- SUM of outstanding_balance (current exposure), not loan_amount (original principal)
member_loan_exposure AS (
    SELECT
        member_id,
        SUM(outstanding_balance_kes) AS total_outstanding_kes,
        COUNT(loan_id)               AS active_loan_count
    FROM loans
    WHERE loan_status IN ('Active', 'In Arrears')
      AND member_id IN (SELECT member_id FROM cleaned_members)
    GROUP BY member_id
),

-- CTE 3: Compute multiplier utilisation ratio per member
-- Ratio > 1.0 means the member has exceeded the 3× ceiling
member_utilisation AS (
    SELECT
        m.member_id,
        m.membership_tier_clean,
        m.branch_code,
        m.total_deposits_kes,
        COALESCE(l.total_outstanding_kes, 0) AS total_outstanding_kes,
        COALESCE(l.active_loan_count, 0)      AS active_loan_count,
        ROUND(
            COALESCE(l.total_outstanding_kes, 0) / NULLIF(m.total_deposits_kes * 3, 0),
            4
        ) AS multiplier_utilisation_ratio
    FROM cleaned_members m
    LEFT JOIN member_loan_exposure l ON m.member_id = l.member_id
)

SELECT
    membership_tier_clean                                AS membership_tier,
    COUNT(member_id)                                     AS member_count,
    ROUND(AVG(total_deposits_kes), 0)                    AS avg_deposits_kes,
    ROUND(AVG(total_outstanding_kes), 0)                 AS avg_outstanding_kes,
    ROUND(AVG(multiplier_utilisation_ratio), 4)          AS avg_utilisation_ratio,
    SUM(CASE WHEN multiplier_utilisation_ratio > 1.0
        THEN 1 ELSE 0 END)                               AS over_leverage_count,
    ROUND(
        100.0 * SUM(CASE WHEN multiplier_utilisation_ratio > 1.0 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(member_id), 0), 2
    )                                                    AS over_leverage_pct
FROM member_utilisation
GROUP BY membership_tier_clean
ORDER BY avg_utilisation_ratio DESC;


-- =============================================================================
-- QUERY 3 — Data Quality Audit
-- Analytics layer: DESCRIPTIVE (prerequisite for all other layers)
--
-- Business question:
--   Before any model or report is built on this data, which columns in which
--   tables are affected by data quality problems, and how many rows are involved?
--
-- Plain-language summary:
--   This query counts, for each known data problem, exactly how many records
--   are affected and what percentage of the table that represents.
--   The output is a checklist that tells the ICT team which issues to fix
--   first, and assures the Head of Research that the analytical outputs
--   above are built on audited, cleaned data — not raw unexamined records.
--
-- Decision log:
--   I structured the audit as a single UNION ALL query — one row per issue —
--   rather than separate queries, because the output format is designed to be
--   directly importable into a data governance log or a JIRA ticket backlog.
--   A non-technical stakeholder can read the output without interpreting
--   multiple result sets. The correlated scalar subquery for the 3-SD outlier
--   threshold is used once only; a CTE here would add ceremony without clarity.
--
-- Escalation note:
--   An interviewer might ask for this to be wrapped in a stored procedure that
--   writes results to a data_quality_log table with a run timestamp — enabling
--   weekly trend tracking of data quality over time, which requires DDL and PL/pgSQL.
-- =============================================================================

SELECT 'members' AS table_name, 'employer_name' AS column_name,
    'Missing Value' AS issue_type, COUNT(*) AS total_rows,
    SUM(CASE WHEN employer_name IS NULL THEN 1 ELSE 0 END) AS affected_rows,
    ROUND(100.0 * SUM(CASE WHEN employer_name IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS affected_pct
FROM members

UNION ALL
SELECT 'members', 'phone_number', 'Missing Value',
    COUNT(*),
    SUM(CASE WHEN phone_number IS NULL THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN phone_number IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM members

UNION ALL
-- membership_tier: 33.5% of rows have trailing spaces or mixed case
SELECT 'members', 'membership_tier', 'Inconsistent Formatting',
    COUNT(*),
    SUM(CASE WHEN membership_tier != INITCAP(TRIM(membership_tier)) THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN membership_tier != INITCAP(TRIM(membership_tier)) THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM members

UNION ALL
-- disbursement_date: 36.5% of rows use DD/MM/YYYY (legacy CBS format)
SELECT 'loans', 'disbursement_date', 'Inconsistent Date Format',
    COUNT(*),
    SUM(CASE WHEN disbursement_date LIKE '__/__/____' THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN disbursement_date LIKE '__/__/____' THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM loans

UNION ALL
SELECT 'loans', 'credit_score', 'Missing Value',
    COUNT(*),
    SUM(CASE WHEN credit_score IS NULL THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN credit_score IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM loans

UNION ALL
SELECT 'loans', 'guarantor_member_id', 'Missing Value',
    COUNT(*),
    SUM(CASE WHEN guarantor_member_id IS NULL THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN guarantor_member_id IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM loans

UNION ALL
-- 10 loan records reference member IDs not present in the members table
SELECT 'loans', 'member_id', 'Referential Integrity Violation',
    COUNT(*),
    SUM(CASE WHEN member_id NOT IN (SELECT member_id FROM members) THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN member_id NOT IN (SELECT member_id FROM members) THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM loans

UNION ALL
-- loan_amount_kes: 4 records exceed mean + 3 SD (large institutional loans)
SELECT 'loans', 'loan_amount_kes', 'Statistical Outlier (>3 SD)',
    COUNT(*),
    SUM(CASE WHEN loan_amount_kes > (
        SELECT AVG(loan_amount_kes) + 3 * STDDEV(loan_amount_kes) FROM loans
    ) THEN 1 ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN loan_amount_kes > (
        SELECT AVG(loan_amount_kes) + 3 * STDDEV(loan_amount_kes) FROM loans
    ) THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM loans

ORDER BY table_name, issue_type;


-- =============================================================================
-- QUERY 4 — Primary KPI: Portfolio at Risk 30 (PAR30)
-- Analytics layer: DESCRIPTIVE → input to PRESCRIPTIVE threshold alerting
--
-- Business question:
--   What percentage of the active loan portfolio is at risk of default right
--   now, and does it breach the SASRA regulatory ceiling?
--
-- Plain-language summary:
--   PAR30 is the headline credit quality number: it tells the board what share
--   of the Sacco's loans are at risk of not being repaid.
--   This query produces a single row suitable for a KPI card, including a
--   plain-language status flag that compares the result to the SASRA 5% ceiling
--   — so a non-technical reader immediately knows whether action is required.
--
-- Decision log:
--   Written Off loans are excluded from the denominator (gross loan portfolio)
--   per the SASRA Prudential Guidelines convention. Including them would deflate
--   the ratio and make the portfolio appear healthier than it is — a governance
--   risk if this number is presented to a regulator. I also added the
--   regulatory_status flag hardcoded to 5%, because in a SACCO context the
--   metric is only meaningful relative to the regulatory ceiling; a raw
--   percentage without that benchmark does not inform a board decision.
--
-- Escalation note:
--   An interviewer might ask for PAR30 broken down by loan product and
--   disbursement vintage (year of origination) — this requires a GROUP BY
--   extension and a PIVOT-style output suitable for a board waterfall chart.
-- =============================================================================

WITH portfolio_summary AS (
    SELECT
        SUM(outstanding_balance_kes) AS total_portfolio_kes,

        -- PAR30 numerator: all obligations 30+ days overdue or formally classified
        SUM(
            CASE
                WHEN days_in_arrears >= 30
                  OR loan_status IN ('Non-Performing', 'Written Off', 'In Arrears')
                THEN outstanding_balance_kes ELSE 0
            END
        ) AS at_risk_balance_kes,

        SUM(
            CASE
                WHEN days_in_arrears >= 30
                  OR loan_status IN ('Non-Performing', 'Written Off', 'In Arrears')
                THEN 1 ELSE 0
            END
        ) AS at_risk_loan_count,

        COUNT(*) AS total_active_loan_count

    FROM loans
    WHERE loan_status != 'Written Off'           -- Exclude from denominator per SASRA convention
      AND member_id IN (SELECT member_id FROM members)
)

SELECT
    'PAR30'                                              AS kpi_name,
    ROUND(total_portfolio_kes, 0)                        AS gross_loan_portfolio_kes,
    ROUND(at_risk_balance_kes, 0)                        AS par30_exposure_kes,
    ROUND(100.0 * at_risk_balance_kes / NULLIF(total_portfolio_kes, 0), 2)
                                                         AS par30_ratio_pct,
    at_risk_loan_count                                   AS loans_in_par30,
    total_active_loan_count                              AS total_active_loans,
    ROUND(100.0 * at_risk_loan_count / NULLIF(total_active_loan_count, 0), 2)
                                                         AS par30_loan_count_pct,
    CASE
        WHEN 100.0 * at_risk_balance_kes / NULLIF(total_portfolio_kes, 0) > 5.0
        THEN 'ABOVE SASRA THRESHOLD — ACTION REQUIRED'
        ELSE 'Within acceptable range'
    END                                                  AS regulatory_status
FROM portfolio_summary;


-- =============================================================================
-- QUERY 5 — Diagnostic Decomposition: YoY NPL Movement by Product × Branch
-- Analytics layer: DIAGNOSTIC
--
-- Business question:
--   NPL ratio changed materially between 2023 and 2024 — which product ×
--   branch combinations are driving that movement?
--
-- Plain-language summary:
--   This query sits every loan product and branch side by side for 2023 and
--   2024, and calculates how much the default rate changed between the two years.
--   The output allows the Head of Research to tell the board precisely which
--   products in which locations are getting worse — and by how much — rather
--   than presenting a blended portfolio number that hides the concentration.
--
-- What the output shows:
--   It ranks every product × branch segment by NPL deterioration in percentage
--   points from 2023 to 2024, with an incremental KES exposure column that
--   converts the ratio change into an absolute loss estimate.
-- What is driving the movement:
--   Normal Loans show the steepest ratio deterioration (+40pp NPL); Emergency
--   Loans carry the highest absolute KES exposure (KES 25.5M) despite a lower
--   ratio, making them the primary expected-loss risk.
-- What I would query next:
--   The month-by-month distribution of days_in_arrears for the flagged segments
--   in 2024, to determine whether deterioration was gradual (structural) or
--   sudden (possible system reclassification event from a CBS migration).
--
-- Decision log:
--   I added an incremental_npl_exposure_kes column (exposure × change in NPL
--   ratio) because the ratio alone is misleading: a segment with 40% NPL but
--   KES 1M exposure is less damaging than a segment with 15% NPL and KES 20M
--   exposure. The KES figure makes the output prescriptive — the Credit team
--   can rank remediation priorities by expected loss, not by ratio.
--
-- Escalation note:
--   An interviewer might ask for a full Minto-style variance bridge that sums
--   incremental_npl_exposure_kes across all segments to reconcile back to the
--   portfolio-level NPL change — this requires a ROLLUP or a UNION with a
--   subtotal row.
-- =============================================================================

WITH parsed_loans AS (
    SELECT
        loan_id, loan_product, branch_code, loan_status,
        days_in_arrears, outstanding_balance_kes,
        EXTRACT(YEAR FROM
            CASE
                WHEN disbursement_date LIKE '__/__/____'
                    THEN TO_DATE(disbursement_date, 'DD/MM/YYYY')
                ELSE disbursement_date::DATE
            END
        ) AS disbursement_year
    FROM loans
    WHERE member_id IN (SELECT member_id FROM members)
),

period_npl AS (
    SELECT
        disbursement_year, loan_product, branch_code,
        COUNT(*)                                 AS total_loans,
        SUM(outstanding_balance_kes)             AS total_exposure_kes,
        SUM(CASE
            WHEN loan_status IN ('Non-Performing','Written Off') OR days_in_arrears > 90
            THEN outstanding_balance_kes ELSE 0
        END)                                     AS npl_exposure_kes,
        ROUND(100.0 * SUM(CASE
            WHEN loan_status IN ('Non-Performing','Written Off') OR days_in_arrears > 90
            THEN outstanding_balance_kes ELSE 0
        END) / NULLIF(SUM(outstanding_balance_kes), 0), 2) AS npl_ratio_pct
    FROM parsed_loans
    WHERE disbursement_year IN (2023, 2024)
    GROUP BY disbursement_year, loan_product, branch_code
),

yoy_comparison AS (
    SELECT
        loan_product, branch_code,
        MAX(CASE WHEN disbursement_year = 2023 THEN npl_ratio_pct  END) AS npl_2023_pct,
        MAX(CASE WHEN disbursement_year = 2024 THEN npl_ratio_pct  END) AS npl_2024_pct,
        MAX(CASE WHEN disbursement_year = 2023 THEN total_exposure_kes END) AS exposure_2023_kes,
        MAX(CASE WHEN disbursement_year = 2024 THEN total_exposure_kes END) AS exposure_2024_kes
    FROM period_npl
    GROUP BY loan_product, branch_code
)

SELECT
    loan_product, branch_code,
    ROUND(npl_2023_pct, 2)                              AS npl_2023_pct,
    ROUND(npl_2024_pct, 2)                              AS npl_2024_pct,
    ROUND(npl_2024_pct - npl_2023_pct, 2)               AS npl_ppt_change,
    CASE
        WHEN (npl_2024_pct - npl_2023_pct) > 10  THEN 'HIGH DETERIORATION'
        WHEN (npl_2024_pct - npl_2023_pct) >  5  THEN 'MODERATE DETERIORATION'
        WHEN (npl_2024_pct - npl_2023_pct) <  0  THEN 'Improving'
        ELSE 'Stable'
    END                                                  AS deterioration_flag,
    ROUND(exposure_2023_kes, 0)                          AS exposure_2023_kes,
    ROUND(exposure_2024_kes, 0)                          AS exposure_2024_kes,
    -- KES cost of NPL change: exposure × change in ratio
    ROUND(exposure_2024_kes * (npl_2024_pct - npl_2023_pct) / 100, 0)
                                                         AS incremental_npl_exposure_kes
FROM yoy_comparison
WHERE npl_2023_pct IS NOT NULL
  AND npl_2024_pct IS NOT NULL
ORDER BY npl_ppt_change DESC;


-- =============================================================================
-- QUERY 6 — Business Value Quantification: Cost of Non-Payroll-Deduction Loans
-- Analytics layer: PRESCRIPTIVE
--
-- Business question:
--   What is the KES value of the incremental NPL exposure the Sacco carries
--   because of repayment modes with higher default rates than Payroll Deduction,
--   and which mode is the most expensive?
--
-- Plain-language summary:
--   Payroll Deduction is the Sacco's safest repayment method — it goes straight
--   from an employer's payroll into the loan account, with no member action
--   required. This query calculates how much extra bad debt the Sacco is
--   absorbing, in KES, for every other repayment mode that is riskier than
--   Payroll Deduction.
--   The output gives the Credit Committee a KES number to put next to a policy
--   proposal: "Tightening origination to require Payroll Deduction as the
--   default would eliminate approximately KES 2.36M in incremental NPL
--   exposure from Direct Deposit loans alone."
--
-- Key finding: Direct Deposit carries a 29.33% NPL rate versus 14.40% for
--   Payroll Deduction — a 14.93 percentage-point differential on KES 15.79M
--   in exposure = KES 2.36M in incremental impairment attributable to
--   repayment mode, a policy variable the Sacco controls.
--
-- Decision log:
--   I used a CROSS JOIN between the mode_npl CTE and the payroll_npl scalar
--   CTE rather than a self-join or correlated subquery, because the Payroll
--   Deduction rate is a single reference value used in every row of the output.
--   A CROSS JOIN on a 1-row CTE is the cleanest way to broadcast a scalar
--   reference value without repeating the subquery in every row's calculation.
--
-- Escalation note:
--   An interviewer might ask to extend this into a what-if scenario: if all
--   Direct Deposit loans were converted to Payroll Deduction at origination,
--   what would the blended portfolio PAR30 become? This requires a
--   recalculation of the PAR30 numerator under a hypothetical substitution.
-- =============================================================================

WITH mode_npl AS (
    SELECT
        repayment_mode,
        SUM(outstanding_balance_kes)                         AS total_exposure_kes,
        SUM(CASE
            WHEN loan_status IN ('Non-Performing','Written Off') OR days_in_arrears > 90
            THEN outstanding_balance_kes ELSE 0
        END)                                                 AS npl_exposure_kes,
        COUNT(*)                                             AS loan_count
    FROM loans
    WHERE loan_status != 'Written Off'
      AND member_id IN (SELECT member_id FROM members)
    GROUP BY repayment_mode
),

-- Scalar CTE: the Payroll Deduction NPL rate is the benchmark
-- All other modes are compared against this baseline
payroll_npl AS (
    SELECT npl_exposure_kes / NULLIF(total_exposure_kes, 0) AS payroll_npl_rate
    FROM mode_npl
    WHERE repayment_mode = 'Payroll Deduction'
)

SELECT
    m.repayment_mode,
    m.loan_count,
    ROUND(m.total_exposure_kes / 1e6, 3)                AS exposure_m_kes,
    ROUND(100.0 * m.npl_exposure_kes / NULLIF(m.total_exposure_kes,0), 2)
                                                         AS npl_ratio_pct,
    -- How many percentage points worse is this mode than Payroll Deduction?
    ROUND(
        100.0 * (m.npl_exposure_kes / NULLIF(m.total_exposure_kes, 0))
        - 100.0 * p.payroll_npl_rate, 2
    )                                                    AS npl_premium_over_payroll_ppt,
    -- KES cost of that premium: the incremental NPL this mode adds vs if it
    -- were all on Payroll Deduction — the actionable number for Credit Committee
    ROUND(
        m.total_exposure_kes *
        ((m.npl_exposure_kes / NULLIF(m.total_exposure_kes, 0)) - p.payroll_npl_rate),
        0
    )                                                    AS incremental_npl_vs_payroll_kes
FROM mode_npl m
CROSS JOIN payroll_npl p
ORDER BY npl_ratio_pct DESC;
