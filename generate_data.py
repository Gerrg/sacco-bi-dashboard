import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
np.random.seed(42)
random.seed(42)

# ─── CONFIG ───────────────────────────────────────────────────────────────────
N_MEMBERS   = 600
N_LOANS     = 520
START_DATE  = datetime(2022, 1, 1)
END_DATE    = datetime(2024, 12, 31)

MEMBER_TYPES     = ["Individual", "Corporate", "Group"]
EMPLOYER_TYPES   = ["KPLC", "Kenya Power", "Ministry of Energy", "Private Sector", "Self-Employed"]
LOAN_PRODUCTS    = ["Development Loan", "Emergency Loan", "School Fees Loan",
                    "Asset Finance", "Normal Loan", "Super Loan"]
LOAN_STATUS      = ["Active", "Fully Paid", "Non-Performing", "Written Off", "In Arrears"]
REPAYMENT_MODE   = ["Payroll Deduction", "Standing Order", "Direct Deposit", "Cheque"]
BRANCH_CODES     = ["NBI-001", "NBI-002", "MSA-001", "KSM-001", "NKR-001"]
GENDER           = ["Male", "Female"]
MEMBERSHIP_TIER  = ["Bronze", "Silver", "Gold", "Platinum"]

def rand_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))

def fmt_date_inconsistent(dt):
    """Embed formatting inconsistency: mix DD/MM/YYYY and YYYY-MM-DD"""
    if random.random() < 0.35:
        return dt.strftime("%d/%m/%Y")
    return dt.strftime("%Y-%m-%d")

# ─── TABLE 1: MEMBERS ─────────────────────────────────────────────────────────
member_ids = [f"MBR{str(i).zfill(5)}" for i in range(1, N_MEMBERS + 1)]

join_dates   = [rand_date(START_DATE, END_DATE) for _ in range(N_MEMBERS)]
share_capital = np.random.normal(50000, 20000, N_MEMBERS).clip(5000)
# Outliers: 3 members with share capital > 3 SD
outlier_idx = random.sample(range(N_MEMBERS), 3)
for i in outlier_idx:
    share_capital[i] = np.random.uniform(250000, 500000)

monthly_contributions = np.random.normal(3000, 800, N_MEMBERS).clip(500)
total_deposits = share_capital + monthly_contributions * np.random.randint(1, 36, N_MEMBERS)

# Missing values: employer_name (~10%), phone_number (~8%)
employer_names = [random.choice(EMPLOYER_TYPES) for _ in range(N_MEMBERS)]
phone_numbers  = [fake.phone_number() for _ in range(N_MEMBERS)]
for i in random.sample(range(N_MEMBERS), int(N_MEMBERS * 0.10)):
    employer_names[i] = None
for i in random.sample(range(N_MEMBERS), int(N_MEMBERS * 0.08)):
    phone_numbers[i] = None

# Categorical inconsistency: membership_tier has trailing spaces + mixed case
def messy_tier():
    t = random.choice(MEMBERSHIP_TIER)
    r = random.random()
    if r < 0.15: return t.lower()
    if r < 0.25: return t.upper()
    if r < 0.35: return t + " "
    return t

members_df = pd.DataFrame({
    "member_id":             member_ids,
    "member_type":           [random.choice(MEMBER_TYPES) for _ in range(N_MEMBERS)],
    "gender":                [random.choice(GENDER) for _ in range(N_MEMBERS)],
    "date_joined":           [fmt_date_inconsistent(d) for d in join_dates],
    "branch_code":           [random.choice(BRANCH_CODES) for _ in range(N_MEMBERS)],
    "employer_name":         employer_names,
    "phone_number":          phone_numbers,
    "membership_tier":       [messy_tier() for _ in range(N_MEMBERS)],
    "share_capital_kes":     share_capital.round(2),
    "monthly_contribution_kes": monthly_contributions.round(2),
    "total_deposits_kes":    total_deposits.round(2),
    "is_active":             [random.choices([1, 0], weights=[0.85, 0.15])[0] for _ in range(N_MEMBERS)],
})

# ─── TABLE 2: LOANS ───────────────────────────────────────────────────────────
# Referential integrity issue: 10 loan records point to non-existent member IDs
loan_member_ids = random.choices(member_ids, k=N_LOANS)
bad_refs = random.sample(range(N_LOANS), 10)
for i in bad_refs:
    loan_member_ids[i] = f"MBR{str(random.randint(9000, 9999)).zfill(5)}"  # non-existent

loan_amounts   = np.random.lognormal(mean=12, sigma=0.8, size=N_LOANS).clip(10000, 5000000)
# Outliers
for i in random.sample(range(N_LOANS), 4):
    loan_amounts[i] = np.random.uniform(8000000, 15000000)

interest_rates = np.random.normal(12.5, 1.5, N_LOANS).clip(8, 18)
tenure_months  = np.random.choice([12, 24, 36, 48, 60, 72], size=N_LOANS)
disburse_dates = [rand_date(START_DATE, END_DATE) for _ in range(N_LOANS)]

outstanding_balance = loan_amounts * np.random.uniform(0.1, 0.95, N_LOANS)
monthly_installment = (loan_amounts * (interest_rates/100/12)) / \
                      (1 - (1 + interest_rates/100/12)**(-tenure_months))

days_in_arrears = np.zeros(N_LOANS)
statuses = []
for i in range(N_LOANS):
    s = random.choices(
        LOAN_STATUS,
        weights=[0.50, 0.25, 0.12, 0.05, 0.08]
    )[0]
    statuses.append(s)
    if s in ["Non-Performing", "In Arrears"]:
        days_in_arrears[i] = random.randint(30, 720)
    elif s == "Written Off":
        days_in_arrears[i] = random.randint(360, 1000)

# Missing: credit_score (~12%), guarantor_member_id (~9%)
credit_scores  = [random.randint(300, 850) for _ in range(N_LOANS)]
guarantor_ids  = [random.choice(member_ids) for _ in range(N_LOANS)]
for i in random.sample(range(N_LOANS), int(N_LOANS * 0.12)):
    credit_scores[i] = None
for i in random.sample(range(N_LOANS), int(N_LOANS * 0.09)):
    guarantor_ids[i] = None

loans_df = pd.DataFrame({
    "loan_id":               [f"LN{str(i).zfill(6)}" for i in range(1, N_LOANS + 1)],
    "member_id":             loan_member_ids,
    "loan_product":          [random.choice(LOAN_PRODUCTS) for _ in range(N_LOANS)],
    "disbursement_date":     [fmt_date_inconsistent(d) for d in disburse_dates],
    "loan_amount_kes":       loan_amounts.round(2),
    "outstanding_balance_kes": outstanding_balance.round(2),
    "interest_rate_pct":     interest_rates.round(2),
    "tenure_months":         tenure_months,
    "monthly_installment_kes": monthly_installment.round(2),
    "loan_status":           statuses,
    "days_in_arrears":       days_in_arrears.astype(int),
    "repayment_mode":        [random.choice(REPAYMENT_MODE) for _ in range(N_LOANS)],
    "credit_score":          credit_scores,
    "guarantor_member_id":   guarantor_ids,
    "branch_code":           [random.choice(BRANCH_CODES) for _ in range(N_LOANS)],
})

# ─── SAVE ─────────────────────────────────────────────────────────────────────
members_df.to_csv("/home/claude/members.csv", index=False)
loans_df.to_csv("/home/claude/loans.csv", index=False)

print(f"Members table: {len(members_df)} rows, {len(members_df.columns)} columns")
print(f"Loans table:   {len(loans_df)} rows,   {len(loans_df.columns)} columns")
print(f"\nMissing employer_name:    {members_df['employer_name'].isna().sum()}")
print(f"Missing phone_number:     {members_df['phone_number'].isna().sum()}")
print(f"Missing credit_score:     {loans_df['credit_score'].isna().sum()}")
print(f"Missing guarantor_id:     {loans_df['guarantor_member_id'].isna().sum()}")
print(f"Loan outliers (>3SD):     {(loan_amounts > loan_amounts.mean() + 3*loan_amounts.std()).sum()}")
print(f"Share capital outliers:   {(share_capital > share_capital.mean() + 3*share_capital.std()).sum()}")
print(f"Bad member refs in loans: {len(bad_refs)}")
print(f"\nSample membership_tier values (showing inconsistency):")
print(members_df['membership_tier'].value_counts().head(10))
