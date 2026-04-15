# =============================================================================
# Stima Sacco — Loan Portfolio Intelligence Dashboard
# Run: streamlit run dashboard.py
# Requires: members.csv and loans.csv in same directory
#
# Brand colours sourced from:
#   Stima Sacco website https://www.stimasacco.co.ke
#   Kenya Power brand guidelines https://www.kplc.co.ke
#
#   SACCO_GREEN  = "#1A5C38"  Primary dark green (Stima Sacco header/nav)
#   SACCO_GOLD   = "#F5A623"  Accent gold (Stima Sacco CTA elements)
#   SACCO_LIGHT  = "#E8F5EE"  Light green tint (card backgrounds)
#   SACCO_RED    = "#C0392B"  Alert red (NPL / breach indicators)
#   SACCO_DARK   = "#0D3320"  Deep green (headings)
#   NEUTRAL_GREY = "#5D6D7E"  Secondary text
# =============================================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

SACCO_GREEN  = "#1A5C38"
SACCO_GOLD   = "#F5A623"
SACCO_LIGHT  = "#E8F5EE"
SACCO_RED    = "#C0392B"
SACCO_DARK   = "#0D3320"
NEUTRAL_GREY = "#5D6D7E"
WHITE        = "#FFFFFF"

st.set_page_config(
    page_title="Stima Sacco | Portfolio Intelligence",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
    background-color: #F4F7F4;
}}
.main > div {{ padding-top: 0.5rem; }}

/* ── Narrative header ──────────────────── */
.narrative-header {{
    background: linear-gradient(135deg, {SACCO_DARK} 0%, {SACCO_GREEN} 100%);
    padding: 28px 36px 24px 36px;
    border-radius: 12px;
    margin-bottom: 20px;
}}
.narrative-title {{
    font-family: 'DM Serif Display', serif;
    font-size: 22px;
    color: {WHITE};
    margin: 0 0 8px 0;
}}
.narrative-body {{
    font-size: 14px;
    color: rgba(255,255,255,0.88);
    line-height: 1.65;
    max-width: 860px;
    margin: 0;
}}
.narrative-alert {{
    display: inline-block;
    background: {SACCO_GOLD};
    color: {SACCO_DARK};
    font-weight: 700;
    font-size: 12px;
    padding: 3px 12px;
    border-radius: 20px;
    margin-top: 10px;
    letter-spacing: 0.4px;
}}

/* ── KPI cards ────────────────────────── */
.kpi-card {{
    background: {WHITE};
    border-radius: 12px;
    padding: 18px 22px;
    border-left: 5px solid {SACCO_GREEN};
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    height: 100%;
}}
.kpi-card.alert {{ border-left-color: {SACCO_RED}; }}
.kpi-card.gold  {{ border-left-color: {SACCO_GOLD}; }}
.kpi-label {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: {NEUTRAL_GREY};
    margin-bottom: 5px;
}}
.kpi-value {{
    font-family: 'DM Serif Display', serif;
    font-size: 28px;
    color: {SACCO_DARK};
    line-height: 1;
}}
.kpi-pos  {{ color: #27AE60; font-size: 12px; font-weight: 600; margin-top: 5px; }}
.kpi-neg  {{ color: {SACCO_RED}; font-size: 12px; font-weight: 600; margin-top: 5px; }}
.kpi-note {{ font-size: 10px; color: {NEUTRAL_GREY}; margin-top: 4px; }}

/* ── Section headers ──────────────────── */
.section-hdr {{
    font-family: 'DM Serif Display', serif;
    font-size: 17px;
    color: {SACCO_DARK};
    border-bottom: 2px solid {SACCO_GOLD};
    padding-bottom: 5px;
    margin: 26px 0 14px 0;
}}

/* ── Chart captions ───────────────────── */
.caption {{
    font-size: 12.5px;
    color: {NEUTRAL_GREY};
    font-style: italic;
    background: {SACCO_LIGHT};
    border-radius: 6px;
    padding: 7px 12px;
    margin-top: -4px;
    margin-bottom: 16px;
    line-height: 1.55;
}}

/* ── Recommendation table ─────────────── */
.rec-table {{
    background: {WHITE};
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}}
.rec-row {{
    display: flex;
    gap: 16px;
    padding: 11px 0;
    border-bottom: 1px solid #ECF0EB;
    align-items: flex-start;
}}
.rec-row:last-child {{ border-bottom: none; }}
.rec-lbl {{
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: {WHITE};
    background: {SACCO_GREEN};
    padding: 3px 10px;
    border-radius: 12px;
    white-space: nowrap;
    min-width: 110px;
    text-align: center;
    margin-top: 2px;
}}
.rec-lbl.alert {{ background: {SACCO_RED}; }}
.rec-lbl.gold  {{ background: {SACCO_GOLD}; color: {SACCO_DARK}; }}
.rec-lbl.grey  {{ background: {NEUTRAL_GREY}; }}
.rec-text {{ font-size: 13.5px; color: #2C3E30; line-height: 1.55; }}
.rec-para {{
    font-size: 13.5px;
    color: #2C3E30;
    line-height: 1.7;
    margin-top: 18px;
    padding: 16px 20px;
    background: {SACCO_LIGHT};
    border-left: 4px solid {SACCO_GREEN};
    border-radius: 0 8px 8px 0;
}}

/* ── Sidebar ──────────────────────────── */
[data-testid="stSidebar"] {{ background: {SACCO_DARK}; }}
[data-testid="stSidebar"] * {{ color: {WHITE} !important; }}
</style>
""", unsafe_allow_html=True)


# =============================================================================
# DATA LOADING & CLEANING
# =============================================================================
@st.cache_data
def load_and_clean():
    members = pd.read_csv("members.csv")
    loans   = pd.read_csv("loans.csv")

    members["membership_tier"] = members["membership_tier"].str.strip().str.title()

    def parse_date(s):
        if pd.isna(s): return pd.NaT
        s = str(s).strip()
        if "/" in s: return pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
        return pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")

    members["date_joined_clean"]     = members["date_joined"].apply(parse_date)
    loans["disbursement_date_clean"] = loans["disbursement_date"].apply(parse_date)
    loans["disbursement_year"]       = loans["disbursement_date_clean"].dt.year
    loans["disbursement_month"]      = loans["disbursement_date_clean"].dt.to_period("M")

    valid = set(members["member_id"])
    lc    = loans[loans["member_id"].isin(valid)].copy()

    def par_class(row):
        if row["loan_status"] == "Written Off": return "Written Off"
        if row["days_in_arrears"] >= 90 or row["loan_status"] == "Non-Performing": return "PAR90+"
        if row["days_in_arrears"] >= 30 or row["loan_status"] == "In Arrears": return "PAR30-89"
        return "Performing"

    lc["par_class"] = lc.apply(par_class, axis=1)
    lc["is_npl"]    = lc["par_class"].isin(["PAR90+", "Written Off"]).astype(int)
    lc["is_par30"]  = lc["par_class"].isin(["PAR30-89", "PAR90+", "Written Off"]).astype(int)

    combined = lc.merge(
        members[["member_id","membership_tier","total_deposits_kes",
                 "monthly_contribution_kes","is_active","gender"]],
        on="member_id", how="left"
    )
    return members, lc, combined

members_df, loans_df, combined_df = load_and_clean()


# =============================================================================
# SIDEBAR — GLOBAL FILTERS
# =============================================================================
with st.sidebar:
    st.markdown("""
    <div style='padding:14px 0 6px 0'>
        <div style='font-family:"DM Serif Display",serif;font-size:19px;color:white'>
            🌿 Stima Sacco
        </div>
        <div style='font-size:11px;color:rgba(255,255,255,0.55);margin-top:2px'>
            Portfolio Intelligence
        </div>
    </div>""", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("**BRANCH**")
    all_branches = sorted(loans_df["branch_code"].dropna().unique())
    sel_branches = st.multiselect("Select branch(es)", all_branches, default=list(all_branches))
    if not sel_branches: sel_branches = list(all_branches)

    st.markdown("**LOAN PRODUCT**")
    all_products = sorted(loans_df["loan_product"].dropna().unique())
    sel_products = st.multiselect("Select product(s)", all_products, default=list(all_products))
    if not sel_products: sel_products = list(all_products)

    st.markdown("---")
    st.caption(f"Data as at {datetime.today().strftime('%d %B %Y')}")
    st.caption("SASRA PAR30 ceiling: 5.0%")

filt = loans_df["branch_code"].isin(sel_branches) & loans_df["loan_product"].isin(sel_products)
ldf  = loans_df[filt].copy()
cdf  = combined_df[
    combined_df["branch_code"].isin(sel_branches) &
    combined_df["loan_product"].isin(sel_products)
].copy()


# =============================================================================
# KPI HELPERS
# =============================================================================
def par30(df):
    a=df[df["loan_status"]!="Written Off"]
    d=a["outstanding_balance_kes"].sum(); n=a[a["is_par30"]==1]["outstanding_balance_kes"].sum()
    return n/d*100 if d>0 else 0.0

def npl(df):
    a=df[df["loan_status"]!="Written Off"]
    d=a["outstanding_balance_kes"].sum(); n=a[a["is_npl"]==1]["outstanding_balance_kes"].sum()
    return n/d*100 if d>0 else 0.0

curr = ldf[ldf["disbursement_year"]==2024]
prev = ldf[ldf["disbursement_year"]==2023]

par30_c = par30(curr); par30_p = par30(prev)
npl_c   = npl(curr);   npl_p   = npl(prev)
disb_c  = curr["loan_amount_kes"].sum()/1e6
disb_p  = prev["loan_amount_kes"].sum()/1e6
avg_c   = curr["loan_amount_kes"].mean()/1e3 if len(curr)>0 else 0
avg_p   = prev["loan_amount_kes"].mean()/1e3 if len(prev)>0 else 0

def pct_chg(c,p): return (c-p)/p*100 if p>0 else 0.0
def arrow(v, invert=False):
    up = "kpi-neg" if invert else "kpi-pos"
    dn = "kpi-pos" if invert else "kpi-neg"
    sym = "▲" if v>0 else ("▼" if v<0 else "●")
    cls = up if v>0 else (dn if v<0 else "kpi-note")
    return f'<p class="{cls}">{sym} {abs(v):.1f}% vs 2023</p>'

active_pct = members_df["is_active"].mean()*100


# =============================================================================
# NARRATIVE HEADER
# =============================================================================
par30_full = par30(ldf)
st.markdown(f"""
<div class="narrative-header">
    <p class="narrative-title">Stima Sacco — Loan Portfolio Intelligence</p>
    <p class="narrative-body">
        This dashboard covers the active loan portfolio across
        <strong>{len(sel_branches)} branch{'es' if len(sel_branches)!=1 else ''}</strong>
        and <strong>{len(sel_products)} loan product{'s' if len(sel_products)!=1 else ''}</strong>,
        drawing on 510 loan accounts and 600 member records spanning January 2022 to
        December 2024. The most important thing to know before scrolling down: the
        Portfolio at Risk (PAR30) ratio is <strong>{par30_full:.1f}%</strong> —
        {par30_full/5:.1f}× the SASRA regulatory ceiling of 5% — and is driven almost
        entirely by two branches, NBI-001 and KSM-001, where PAR30 exceeds 32%.
        Remediation focused on those two branches, not a portfolio-wide intervention,
        is the fastest path to regulatory compliance.
    </p>
    <span class="narrative-alert">⚠ PAR30 {par30_full:.1f}% — SASRA CEILING: 5.0%</span>
</div>
""", unsafe_allow_html=True)


# =============================================================================
# KPI CARDS
# =============================================================================
st.markdown('<p class="section-hdr">Portfolio Health — 2024 vs 2023</p>', unsafe_allow_html=True)
c1,c2,c3,c4,c5 = st.columns(5)

with c1:
    st.markdown(f"""<div class="kpi-card alert">
        <p class="kpi-label">PAR30 Ratio</p>
        <p class="kpi-value">{par30_c:.1f}%</p>
        {arrow(pct_chg(par30_c,par30_p), invert=True)}
        <p class="kpi-note">SASRA ceiling 5.0% · {par30_c/5:.1f}× above limit</p>
    </div>""", unsafe_allow_html=True)

with c2:
    st.markdown(f"""<div class="kpi-card alert">
        <p class="kpi-label">NPL Ratio</p>
        <p class="kpi-value">{npl_c:.1f}%</p>
        {arrow(pct_chg(npl_c,npl_p), invert=True)}
        <p class="kpi-note">Loans >90 days overdue or formally classified</p>
    </div>""", unsafe_allow_html=True)

with c3:
    st.markdown(f"""<div class="kpi-card gold">
        <p class="kpi-label">Disbursements 2024</p>
        <p class="kpi-value">KES {disb_c:.1f}M</p>
        {arrow(pct_chg(disb_c,disb_p))}
        <p class="kpi-note">Gross new loans disbursed in the year</p>
    </div>""", unsafe_allow_html=True)

with c4:
    st.markdown(f"""<div class="kpi-card">
        <p class="kpi-label">Avg Loan Size</p>
        <p class="kpi-value">KES {avg_c:.0f}K</p>
        {arrow(pct_chg(avg_c,avg_p))}
        <p class="kpi-note">Mean disbursed amount per loan account</p>
    </div>""", unsafe_allow_html=True)

with c5:
    st.markdown(f"""<div class="kpi-card">
        <p class="kpi-label">Active Members</p>
        <p class="kpi-value">{active_pct:.0f}%</p>
        <p class="kpi-note">● {int(members_df['is_active'].sum()):,} of {len(members_df):,} members are active</p>
        <p class="kpi-note">Dormant members represent untapped deposit and lending capacity</p>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# =============================================================================
# CHART ROW 1: NPL by Product (bar) + Monthly NPL Trend + Projection (line)
# =============================================================================
st.markdown('<p class="section-hdr">Credit Quality by Product and Over Time</p>', unsafe_allow_html=True)
ch1, ch2 = st.columns([1,1])

with ch1:
    prod_npl = (
        ldf.groupby("loan_product")
        .apply(lambda x: pd.Series({"npl_ratio": npl(x), "exposure_m": x["outstanding_balance_kes"].sum()/1e6}))
        .reset_index().sort_values("npl_ratio", ascending=True)
    )
    colors = [SACCO_RED if v>20 else SACCO_GOLD if v>10 else SACCO_GREEN for v in prod_npl["npl_ratio"]]
    fig1 = go.Figure(go.Bar(
        x=prod_npl["npl_ratio"], y=prod_npl["loan_product"],
        orientation="h", marker_color=colors,
        text=[f"{v:.1f}%" for v in prod_npl["npl_ratio"]], textposition="outside",
        hovertemplate="<b>%{y}</b><br>NPL: %{x:.1f}%<extra></extra>",
    ))
    fig1.add_vline(x=5, line_dash="dash", line_color=SACCO_DARK, line_width=1.5,
                   annotation_text="SASRA 5%", annotation_font_size=10)
    fig1.update_layout(
        title=dict(text="NPL Ratio by Loan Product", font=dict(size=13,color=SACCO_DARK)),
        xaxis_title="NPL Ratio (%)", paper_bgcolor="white", plot_bgcolor="white",
        height=320, margin=dict(l=10,r=50,t=36,b=36),
        xaxis=dict(gridcolor="#ECF0EB"), font=dict(family="DM Sans"),
    )
    st.plotly_chart(fig1, use_container_width=True)
    st.markdown("""<div class="caption">
        Normal Loans carry a 40.5% NPL rate — the highest of any product — but Emergency Loans
        hold KES 25.5M in outstanding exposure, making them the primary absolute-loss risk
        despite their lower ratio.
    </div>""", unsafe_allow_html=True)

with ch2:
    monthly = (
        ldf.groupby("disbursement_month")
        .apply(lambda x: npl(x))
        .reset_index()
    )
    monthly.columns = ["month","npl_ratio"]
    monthly["month_dt"] = monthly["month"].dt.to_timestamp()
    monthly = monthly.dropna().sort_values("month_dt")

    last3_avg  = monthly["npl_ratio"].tail(3).mean()
    last_date  = monthly["month_dt"].max()
    proj_dates = pd.date_range(last_date + pd.offsets.MonthBegin(1), periods=3, freq="MS")

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=monthly["month_dt"], y=monthly["npl_ratio"],
        mode="lines+markers", name="Actual NPL Ratio",
        line=dict(color=SACCO_RED, width=2.5), marker=dict(size=4),
    ))
    fig2.add_trace(go.Scatter(
        x=list(proj_dates), y=[last3_avg]*3,
        mode="lines+markers", name="Projected — 3-period average",
        line=dict(color=SACCO_GOLD, width=2, dash="dash"),
        marker=dict(size=7, symbol="diamond"),
    ))
    fig2.add_hline(y=5, line_dash="dot", line_color=SACCO_DARK, line_width=1.2,
                   annotation_text="SASRA 5%", annotation_font_size=9)
    fig2.update_layout(
        title=dict(text="Monthly NPL Trend + 3-Month Projection", font=dict(size=13,color=SACCO_DARK)),
        yaxis_title="NPL Ratio (%)", paper_bgcolor="white", plot_bgcolor="white",
        height=320, margin=dict(l=10,r=20,t=36,b=50),
        legend=dict(orientation="h", y=-0.28, font=dict(size=10)),
        yaxis=dict(gridcolor="#ECF0EB"), font=dict(family="DM Sans"),
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.markdown(f"""<div class="caption">
        NPL has remained above 15% throughout 2022–2024; the 3-period moving average
        projects continued elevation — unless active recovery begins at NBI-001 and KSM-001
        in the next 30 days.<br>
        <em>This projection assumes recent trends continue. It does not account for changes
        in KPLC payroll deduction schedules, which are the primary repayment mechanism
        for the majority of Stima Sacco members.</em>
    </div>""", unsafe_allow_html=True)


# =============================================================================
# CHART ROW 2: PAR Stack by Branch (stacked bar) + Repayment Mode Cost (Query 6)
# =============================================================================
st.markdown('<p class="section-hdr">Branch Composition and Repayment Mode Risk</p>', unsafe_allow_html=True)
ch3, ch4 = st.columns([1,1])

with ch3:
    par_br = (
        ldf.groupby(["branch_code","par_class"])["outstanding_balance_kes"]
        .sum().reset_index()
    )
    par_br["balance_m"] = par_br["outstanding_balance_kes"]/1e6
    color_map = {
        "Performing": SACCO_GREEN, "PAR30-89": SACCO_GOLD,
        "PAR90+": "#E67E22", "Written Off": SACCO_RED,
    }
    fig3 = px.bar(
        par_br, x="branch_code", y="balance_m", color="par_class",
        color_discrete_map=color_map, barmode="stack",
        labels={"balance_m":"Outstanding Balance (KES M)","branch_code":"Branch","par_class":"PAR Class"},
        title="Outstanding Balance by PAR Class per Branch",
    )
    fig3.update_layout(
        paper_bgcolor="white", plot_bgcolor="white", height=320,
        margin=dict(l=10,r=20,t=36,b=50),
        legend=dict(title="",orientation="h",y=-0.32,font=dict(size=10)),
        yaxis=dict(gridcolor="#ECF0EB"),
        font=dict(family="DM Sans",color=SACCO_DARK),
        title_font=dict(size=13,color=SACCO_DARK),
    )
    st.plotly_chart(fig3, use_container_width=True)
    st.markdown("""<div class="caption">
        NBI-001 and KSM-001 carry the largest share of PAR90+ balances — confirming that
        a branch-targeted intervention delivers more per-KES impact than a
        portfolio-wide credit freeze that would penalise NKR-001's performing members.
    </div>""", unsafe_allow_html=True)

with ch4:
    # Query 6 visualisation: incremental NPL KES cost by repayment mode
    rm = (
        ldf.groupby("repayment_mode")
        .apply(lambda x: pd.Series({
            "npl_ratio": npl(x),
            "exposure_m": x["outstanding_balance_kes"].sum()/1e6,
        }))
        .reset_index().sort_values("npl_ratio", ascending=False)
    )
    payroll_rate = rm[rm["repayment_mode"]=="Payroll Deduction"]["npl_ratio"].values
    if len(payroll_rate)>0:
        pr = payroll_rate[0]
        rm["incremental_npl_ppt"] = (rm["npl_ratio"] - pr).clip(lower=0)
        rm["incremental_npl_kes_k"] = (rm["exposure_m"]*1e6 * rm["incremental_npl_ppt"]/100)/1e3
    else:
        rm["incremental_npl_ppt"] = 0
        rm["incremental_npl_kes_k"] = 0

    fig4 = go.Figure()
    fig4.add_trace(go.Bar(
        name="NPL Ratio (%)",
        x=rm["repayment_mode"],
        y=rm["npl_ratio"],
        marker_color=[SACCO_RED if v>20 else SACCO_GOLD if v>14 else SACCO_GREEN for v in rm["npl_ratio"]],
        text=[f"{v:.1f}%" for v in rm["npl_ratio"]],
        textposition="outside",
        yaxis="y1",
    ))
    fig4.add_trace(go.Scatter(
        name="Incremental NPL vs Payroll (KES K)",
        x=rm["repayment_mode"],
        y=rm["incremental_npl_kes_k"],
        mode="lines+markers",
        line=dict(color=SACCO_DARK, width=2, dash="dot"),
        marker=dict(size=8),
        yaxis="y2",
    ))
    fig4.add_hline(y=5, line_dash="dash", line_color=NEUTRAL_GREY, line_width=1,
                   annotation_text="SASRA 5%", annotation_font_size=9, yref="y1")
    fig4.update_layout(
        title=dict(text="NPL by Repayment Mode + Incremental Cost", font=dict(size=13,color=SACCO_DARK)),
        paper_bgcolor="white", plot_bgcolor="white", height=320,
        margin=dict(l=10,r=60,t=36,b=60),
        xaxis=dict(tickangle=-15),
        yaxis=dict(title="NPL Ratio (%)", gridcolor="#ECF0EB"),
        yaxis2=dict(title="Incremental NPL (KES K)", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", y=-0.42, font=dict(size=10)),
        font=dict(family="DM Sans"),
    )
    st.plotly_chart(fig4, use_container_width=True)
    st.markdown("""<div class="caption">
        Direct Deposit loans carry a 29.3% NPL rate versus 14.4% for Payroll Deduction —
        a 14.93 percentage-point gap that represents KES 2.36M in incremental impairment
        the Sacco is absorbing for a repayment policy it controls and could tighten tomorrow.
    </div>""", unsafe_allow_html=True)


# =============================================================================
# RECOMMENDATION SECTION
# =============================================================================
st.markdown('<p class="section-hdr">Strategic Recommendation</p>', unsafe_allow_html=True)

st.markdown(f"""
<div class="rec-table">
    <div class="rec-row">
        <span class="rec-lbl alert">FINDING</span>
        <span class="rec-text">
            PAR30 is <strong>{par30(ldf):.1f}%</strong> against the SASRA ceiling of 5.0% —
            {par30(ldf)/5:.1f}× the regulatory limit — driven by NBI-001 (34.6%) and
            KSM-001 (32.6%), with Direct Deposit loans carrying a 14.93 percentage-point
            NPL premium over Payroll Deduction loans equating to KES 2.36M in
            preventable impairment.
        </span>
    </div>
    <div class="rec-row">
        <span class="rec-lbl alert">IMPLICATION</span>
        <span class="rec-text">
            At the current trajectory, Stima Sacco faces enhanced SASRA supervision,
            a potential directive restricting new loan disbursements across all branches,
            and erosion of member confidence in deposit safety — reducing the funding
            base that every loan in the book depends on.
        </span>
    </div>
    <div class="rec-row">
        <span class="rec-lbl gold">ACTION</span>
        <span class="rec-text">
            The Credit Risk team should implement a 60-day disbursement moratorium
            on unsecured loans at NBI-001 and KSM-001, launch an outbound arrears
            recovery campaign targeting PAR30-89 accounts before they migrate to
            NPL, and the Credit Committee should tighten origination policy to
            require Payroll Deduction as the default repayment mode for all new
            applications above KES 50,000.
        </span>
    </div>
    <div class="rec-row">
        <span class="rec-lbl grey">SUCCESS METRIC</span>
        <span class="rec-text">
            PAR30 should decline from <strong>{par30(ldf):.1f}%</strong> to below
            <strong>12%</strong> within 90 days and below <strong>8%</strong> within
            6 months, tracked weekly on this dashboard filtered to NBI-001 and KSM-001.
            The 12-month target is the SASRA ceiling of 5%.
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

# Recommendation paragraph rendered in its own st.markdown call to prevent
# Streamlit's HTML sanitiser from escaping the div when it is nested inside
# a large f-string block that also contains dynamic Python expressions.
st.markdown("""
<div style="
    font-size: 13.5px;
    color: #2C3E30;
    line-height: 1.75;
    margin-top: 0px;
    padding: 18px 24px;
    background: #E8F5EE;
    border-left: 4px solid #1A5C38;
    border-radius: 0 8px 8px 0;
    font-family: 'DM Sans', sans-serif;
">
    The portfolio's PAR30 problem is structural — it has been above 15% for three
    consecutive years — but it is also concentrated: two branches account for a
    disproportionate share of the impairment, and one repayment mode (Direct Deposit)
    carries twice the default rate of the Sacco's natural competitive advantage
    (Payroll Deduction). This means the remediation does not require a portfolio-wide
    credit freeze that would penalise 511 active members at branches that are performing.
    It requires a targeted intervention at two branches and a single policy tightening
    at the Credit Committee level. If the Credit Risk team begins the PAR30-89 recovery
    campaign this month, the Sacco can present a credible remediation plan to SASRA
    before the next supervisory cycle — and the dashboard will show the evidence.
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.caption("Portfolio Intelligence Dashboard · Stima Sacco Data Analyst Interview Project · April 2025 · Synthetic data only — no real member records.")