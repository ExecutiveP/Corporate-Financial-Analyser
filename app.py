import os
import pandas as pd
import numpy as np
import streamlit as st
import google.generativeai as genai
import PyPDF2
import io
import re
import plotly.express as px

# Configure the AI using the hidden secrets file
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(page_title="Financial Analyser",
                   page_icon="💠", layout="wide")

# --- 2. SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("⚙️ Control Panel")
    st.markdown("Select how you would like to import your corporate data.")

    data_source = st.selectbox(
        "Data Input Method",
        ["Load Sample Company (Demo)", "Upload CSV", "AI PDF Extraction"],
        index=None,
        placeholder="Choose a method..."
    )

    st.divider()

    uploaded_file = None
    # Option 0: Instant Demo Mode
    if data_source == "Load Sample Company (Demo)":
        st.success("Loaded sample multi-year financials!")
        st.caption(
            "Switch the dropdown above to upload your own CSV or extract from annual report PDFs.")

    # Option A: CSV Upload UI (stays compact in sidebar)
    elif data_source == "Upload CSV":
        uploaded_file = st.file_uploader(
            "Upload financial data (CSV)", type="csv")
        st.caption(
            "💡 **Tip:** Ensure your CSV contains the most recent 3 to 5 years of historical data for optimal trend mapping.")

    # Option B: Direct user to the main workspace
    elif data_source == "AI PDF Extraction":
        if 'financial_data' not in st.session_state:
            st.info(
                "👉 Upload 1 to 3 Annual Report PDFs and set their page ranges on the main screen.")


# --- 3. MAIN DASHBOARD HEADER (CUSTOM SVG LOGO) ---
logo_html = """<div style="display: flex; align-items: center; gap: 20px; margin-bottom: 25px;">
<svg width="85" height="85" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
<rect x="10" y="10" width="55" height="55" fill="none" stroke="#8BC34A" stroke-width="12" />
<rect x="40" y="40" width="50" height="50" fill="#8BC34A" />
</svg>
<div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.1;">
<div style="font-size: 32px; font-weight: 800; color: var(--text-color); letter-spacing: 1px;">CORPORATE</div>
<div style="font-size: 26px; font-weight: 300; color: var(--text-color); opacity: 0.8; letter-spacing: 2px;">FINANCIAL</div>
<div style="font-size: 22px; font-weight: 600; color: #8BC34A; letter-spacing: 2px;">ANALYSER</div>
</div>
</div>"""

st.markdown(logo_html, unsafe_allow_html=True)
st.divider()

# --- DATA TRAFFIC CONTROLLER ---
data = None
using_ai_data = False

if 'financial_data' in st.session_state:
    data = st.session_state['financial_data'].copy()
    using_ai_data = True
    with st.sidebar:
        st.success("✅ Using AI Extracted Data!")
        csv_export_sidebar = data.sort_index(
            axis=1).to_csv(index=True).encode("utf-8")
        st.download_button(
            label="📥 Download Merged CSV",
            data=csv_export_sidebar,
            file_name="financial_analyser_merged.csv",
            mime="text/csv",
            use_container_width=True,
            key="sidebar_download_csv"
        )
        if st.button("🗑️ Clear AI Data", use_container_width=True):
            del st.session_state['financial_data']
            st.rerun()

elif uploaded_file is not None:
    data = pd.read_csv(uploaded_file, index_col='Line_Item')

if data_source == "Load Sample Company (Demo)":
    sample_path = os.path.join(os.path.dirname(__file__), "financials.csv")
    data = pd.read_csv(sample_path, index_col='Line_Item')


# --- MAIN DASHBOARD LOGIC ---
if data is not None:
    # Clean column headers and sort chronologically left-to-right
    data.index.name = 'Line_Item'
    data.columns = [str(c).strip() for c in data.columns]
    data = data.sort_index(axis=1)

    # Ensure numeric types for calculations
    for col in data.columns:
        data[col] = pd.to_numeric(
            data[col].astype(str).str.replace(
                ',', '', regex=False).str.strip(),
            errors='coerce'
        )

    all_years = sorted(list(data.columns))
    years = all_years[-5:]
    full_data_for_export = data.copy()
    data = data[years]

    with st.expander("📂 View Raw Financial Data"):
        st.dataframe(data, use_container_width=True)
        csv_export_main = full_data_for_export.to_csv(
            index=True).encode("utf-8")
        st.download_button(
            label="📥 Download This Dataset as CSV",
            data=csv_export_main,
            file_name="financial_analyser_data.csv",
            mime="text/csv",
            key="expander_download_csv"
        )

    st.header("📈 Advanced Financial Ratios & DuPont Analysis")

    try:
        def get_val(name):
            return data.loc[name] if name in data.index else pd.Series(0, index=data.columns)

        # Extraction
        revenue = get_val('Revenue')
        cogs = get_val('Cost of Sales').abs()
        gross_profit = get_val('Gross Profit')
        op_profit = get_val('Operating Profit')
        finance_costs = get_val('Finance Costs').abs()
        net_income = get_val('Net Income')
        inventory = get_val('Inventory')
        receivables = get_val('Trade and Other Receivables')
        cash = get_val('Cash and Cash Equivalents')
        current_assets = get_val('Current Assets')
        total_assets = get_val('Total Assets')
        payables = get_val('Trade and Other Payables')
        current_liabilities = get_val('Current Liabilities')
        total_debt = get_val('Total Liabilities')
        total_equity = get_val('Total Equity')
        depreciation = get_val('Depreciation and Amortization').abs()
        dividends = get_val('Dividends Paid').abs()
        operating_cash_flow = get_val('Operating Cash Flow')
        shares = get_val('Number of Shares').replace(0, np.nan)
        market_price = get_val('Market Price per Share').replace(0, np.nan)

        ebitda = op_profit + depreciation

        # Safe Divisors
        safe_cogs = cogs.replace(0, np.nan)
        safe_rev = revenue.replace(0, np.nan)
        safe_assets = total_assets.replace(0, np.nan)
        safe_equity = total_equity.replace(0, np.nan)
        safe_liab = current_liabilities.replace(0, np.nan)
        safe_finance = finance_costs.replace(0, np.nan)
        safe_net_inc = net_income.replace(0, np.nan)

        # Calculations
        current_ratio = current_assets / safe_liab
        quick_ratio = (current_assets - inventory) / safe_liab
        debt_to_equity = total_debt / safe_equity
        gp_margin = (gross_profit / safe_rev) * 100
        net_profit_margin = net_income / safe_rev
        asset_turnover = revenue / safe_assets
        equity_multiplier = total_assets / safe_equity
        roe = (net_profit_margin * asset_turnover * equity_multiplier) * 100
        ebitda_margin = (ebitda / safe_rev) * 100
        inventory_days = (inventory / safe_cogs) * 365
        debtors_days = (receivables / safe_rev) * 365
        creditors_days = (payables / safe_cogs) * 365
        ccc = inventory_days + debtors_days - creditors_days
        eps = net_income / shares
        dps = dividends / shares
        pe_ratio = market_price / eps.replace(0, np.nan)
        dividend_yield = (dps / market_price) * 100
        div_cover = net_income / dividends.replace(0, np.nan)
        interest_cover = op_profit / safe_finance
        ebitda_coverage = ebitda / safe_finance
        ocf_to_cl = operating_cash_flow / safe_liab

        advanced_ratios = pd.DataFrame({
            "Inventory Days": inventory_days,
            "Interest Cover (x)": interest_cover,
            "EBITDA Coverage (x)": ebitda_coverage,
            "EBITDA Margin (%)": ebitda_margin,
            "Dividend Payout Ratio (%)": (dividends / safe_net_inc) * 100,
            "Dividend Cover (x)": div_cover,
            "DuPont: Net Profit Margin (%)": net_profit_margin * 100,
            "DuPont: Asset Turnover (x)": asset_turnover,
            "DuPont: Equity Multiplier (x)": equity_multiplier,
            "DuPont: Implied ROE (%)": roe
        }).T

        st.write("### Calculated Metrics")
        st.dataframe(advanced_ratios.style.format("{:.2f}", na_rep="N/A"))

    except Exception as e:
        st.error(f"Calculation Error: {e}")

    # --- PLOTLY CHART HELPER FUNCTION ---
    def create_chart(series, title, y_label="", is_pct=False):
        df_plot = series.dropna().reset_index()
        df_plot.columns = ['Year', 'Value']
        df_plot['Year'] = df_plot['Year'].astype(str)

        fig = px.line(df_plot, x='Year', y='Value', markers=True, title=title)
        fig.update_traces(line_color='#1f77b4', marker=dict(
            size=8, color='#1f77b4'), line=dict(width=3))
        fig.update_layout(
            xaxis_title="",
            yaxis_title=y_label,
            margin=dict(l=0, r=0, t=40, b=0),
            hovermode="x unified",
            xaxis=dict(showgrid=False, type='category'),
            yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.2)')
        )
        return fig

    # --- DEEP MULTI-YEAR EXPLANATORY LOGIC ---
    def is_invalid(val):
        return pd.isna(val) or val == float('inf') or val == float('-inf')

    def fmt_num(val, is_pct=False):
        if is_invalid(val):
            return "N/A"
        return f"{val:.2f}%" if is_pct else f"{val:.2f}"

    def fmt_whole(val):
        if is_invalid(val):
            return "N/A"
        return f"{val:.0f}"

    def get_cr_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 1.5:
            return "✅ Healthy"
        elif val >= 1.0:
            return "🟡 Adequate"
        else:
            return "⚠️ Warning"

    def get_qr_verdict(val):
        if is_invalid(val):
            return "N/A"
        return "✅ Healthy" if val >= 1.0 else "⚠️ Warning"

    def get_dte_verdict(val):
        if is_invalid(val):
            return "N/A"
        return "⚠️ High Leverage" if val > 1.0 else "✅ Balanced"

    def get_gp_verdict(val):
        if is_invalid(val):
            return "N/A"
        return "✅ Strong" if val > 40 else "⚠️ Tight"

    def get_roe_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 15:
            return "✅ Strong"
        elif val >= 10:
            return "🟡 Adequate"
        else:
            return "⚠️ Weak"

    def get_ccc_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val < 30:
            return "✅ Efficient"
        elif val < 60:
            return "🟡 Adequate"
        else:
            return "⚠️ Cash Tied Up"

    def get_pe_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val > 25:
            return "📈 High"
        elif val >= 10:
            return "🟡 Fair Value"
        else:
            return "📉 Low"

    def get_dy_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 4.0:
            return "✅ Strong"
        elif val >= 2.0:
            return "🟡 Adequate"
        else:
            return "⚠️ Low Return"

    def get_dc_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 2.0:
            return "✅ Safe"
        elif val >= 1.5:
            return "🟡 Adequate"
        else:
            return "⚠️ At Risk"

    def get_ic_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 3.0:
            return "✅ Safe"
        elif val >= 1.5:
            return "🟡 Adequate"
        else:
            return "⚠️ At Risk"

    def get_ocf_verdict(val):
        if is_invalid(val):
            return "N/A"
        if val >= 1.0:
            return "✅ Excellent"
        elif val >= 0.5:
            return "🟡 Adequate"
        else:
            return "⚠️ Weak"

    # Deep Interpreters
    def interpret_current_ratio_trend(ratios, years):
        explanation = "**What this means:** The Current Ratio measures a company's ability to pay its short-term obligations due within a year. *(Formula: Current Assets ÷ Current Liabilities)*\n\n"
        explanation += "**The Benchmarks:**\n- **> 1.5:** ✅ Healthy (Strong liquidity buffer)\n- **1.0 to 1.5:** 🟡 Adequate (Can pay debts, but limited cushion)\n- **< 1.0:** ⚠️ Warning (Current liabilities exceed current assets)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])} ({get_cr_verdict(ratios[year])})\n"
        return explanation

    def interpret_quick_ratio_trend(ratios, years):
        explanation = "**What this means:** The Acid-Test (Quick) Ratio is a stricter measure of liquidity. It excludes inventory, focusing only on the most liquid assets available to cover short-term debts. *(Formula: [Current Assets - Inventory] ÷ Current Liabilities)*\n\n"
        explanation += "**The Benchmarks:**\n- **>= 1.0:** ✅ Healthy (Can clear obligations without selling inventory)\n- **< 1.0:** ⚠️ Warning (Reliant on inventory sales to meet short-term debt)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])} ({get_qr_verdict(ratios[year])})\n"
        return explanation

    def interpret_dte_trend(ratios, years):
        explanation = "**What this means:** Debt-to-Equity compares how much the company is funding its operations through borrowed money (debt) versus shareholder money (equity). *(Formula: Total Liabilities ÷ Total Equity)*\n\n"
        explanation += "**The Benchmarks:**\n- **<= 1.0:** ✅ Balanced (More equity than debt)\n- **> 1.0:** ⚠️ High Leverage (Heavily reliant on creditors)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])} ({get_dte_verdict(ratios[year])})\n"
        return explanation

    def interpret_gp_trend(ratios, years):
        explanation = "**What this means:** Gross Profit Margin shows the percentage of revenue left over after deducting the direct costs of production/sales. It reflects pricing power and production efficiency. *(Formula: Gross Profit ÷ Revenue)*\n\n"
        explanation += "**The Benchmarks:**\n- **> 40%:** ✅ Strong (High markup or low production cost)\n- **<= 40%:** ⚠️ Tight (Lower margin for operating expenses)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year], True)} ({get_gp_verdict(ratios[year])})\n"
        return explanation

    def interpret_dupont_trend(ratios, years):
        explanation = "**What this means:** DuPont Analysis breaks Return on Equity (ROE) into three drivers: Profitability (Net Margin), Efficiency (Asset Turnover), and Leverage (Equity Multiplier). It shows *how* the return is being generated.\n\n"
        explanation += "**The Benchmarks (ROE):**\n- **>= 15%:** ✅ Strong Shareholder Return\n- **10% to 14.9%:** 🟡 Adequate Return\n- **< 10%:** ⚠️ Weak Return\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year], True)} ({get_roe_verdict(ratios[year])})\n"
        return explanation

    def interpret_ccc_trend(ccc, years):
        explanation = "**What this means:** The Cash Conversion Cycle (CCC) measures the number of days it takes a company to convert its investments in inventory back into cash from sales. *(Formula: Inventory Days + Debtors Days - Creditors Days)*\n\n"
        explanation += "**The Benchmarks:**\n- **< 30 Days:** ✅ Efficient (Rapid cash turnover)\n- **30 to 60 Days:** 🟡 Adequate\n- **> 60 Days:** ⚠️ Cash Tied Up (Potential working capital stress)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_whole(ccc[year])} days ({get_ccc_verdict(ccc[year])})\n"
        return explanation

    def interpret_pe_trend(ratios, years):
        explanation = "**What this means:** The P/E ratio reflects market sentiment, showing how much investors are willing to pay for every \$1 of company earnings. *(Formula: Market Price ÷ Earnings per Share)*\n\n"
        explanation += "**The Benchmarks:**\n- **> 25x:** 📈 High (Market expects strong future growth)\n- **10x to 25x:** 🟡 Fair Value\n- **< 10x:** 📉 Low (Potentially undervalued, or market perceives high risk)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])}x ({get_pe_verdict(ratios[year])})\n"
        return explanation

    def interpret_dividend_trend(yields, covers, years):
        explanation = "**What this means:** Dividend Yield is the cash return on the current share price. Dividend Cover shows how many times the company's net income can pay the dividend, measuring dividend safety.\n\n"
        explanation += "**The Benchmarks (Dividend Cover):**\n- **>= 2.0x:** ✅ Safe (Dividends easily covered by earnings)\n- **1.5x to 1.9x:** 🟡 Adequate\n- **< 1.5x:** ⚠️ At Risk (Dividend may be cut if earnings drop)\n\n"
        for year in years:
            explanation += f"- **{year}:** Yield: {fmt_num(yields[year], True)} | Cover: {fmt_num(covers[year])}x ({get_dc_verdict(covers[year])})\n"
        return explanation

    def interpret_ic_trend(ratios, years):
        explanation = "**What this means:** Interest Cover assesses a company's ability to pay interest expenses on outstanding debt using its operating profit. *(Formula: Operating Profit ÷ Finance Costs)*\n\n"
        explanation += "**The Benchmarks:**\n- **>= 3.0x:** ✅ Safe (Comfortable buffer for debt servicing)\n- **1.5x to 2.9x:** 🟡 Adequate\n- **< 1.5x:** ⚠️ At Risk (Vulnerable to profit dips or interest rate hikes)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])}x ({get_ic_verdict(ratios[year])})\n"
        return explanation

    def interpret_ocf_trend(ratios, years):
        explanation = "**What this means:** Operating Cash Flow to Current Liabilities reveals whether a company's actual physical cash generation is sufficient to cover its short-term debts. *(Formula: Operating Cash Flow ÷ Current Liabilities)*\n\n"
        explanation += "**The Benchmarks:**\n- **>= 1.0:** ✅ Excellent (Operations fully cover short-term debt)\n- **0.5 to 0.99:** 🟡 Adequate\n- **< 0.5:** ⚠️ Weak (Reliant on refinancing or asset sales)\n\n"
        for year in years:
            explanation += f"- **{year}:** {fmt_num(ratios[year])} ({get_ocf_verdict(ratios[year])})\n"
        return explanation

    # --- 4. DYNAMIC DASHBOARD DISPLAY ---
    if 'current_ratio' in locals():
        st.header(f"Financial Health Dashboard ({len(years)}-Year Trend)")

        st.header("1. Liquidity Analysis", divider="blue")

        st.subheader("Current Ratio")
        cr_cols = st.columns(len(years))
        for i, year in enumerate(years):
            cr_cols[i].metric(
                label=f"{year}", value=fmt_num(current_ratio[year]))
        st.plotly_chart(create_chart(
            current_ratio, "Current Ratio Trend"), use_container_width=True)
        st.info(interpret_current_ratio_trend(current_ratio, years))

        st.subheader("Quick Ratio")
        qr_cols = st.columns(len(years))
        for i, year in enumerate(years):
            qr_cols[i].metric(
                label=f"{year}", value=fmt_num(quick_ratio[year]))
        st.plotly_chart(create_chart(
            quick_ratio, "Quick Ratio Trend"), use_container_width=True)
        st.info(interpret_quick_ratio_trend(quick_ratio, years))
        st.divider()

        st.header("2. Efficiency & Working Capital", divider="blue")

        st.subheader("Cash Conversion Cycle (Days)")
        ccc_cols = st.columns(len(years))
        for i, year in enumerate(years):
            ccc_cols[i].metric(label=f"{year}", value=fmt_whole(ccc[year]))
        st.plotly_chart(create_chart(
            ccc, "Cash Conversion Cycle Trend"), use_container_width=True)
        st.info(interpret_ccc_trend(ccc, years))
        st.divider()

        st.header("3. Solvency Analysis", divider="blue")

        st.subheader("Debt-to-Equity Ratio")
        dte_cols = st.columns(len(years))
        for i, year in enumerate(years):
            dte_cols[i].metric(
                label=f"{year}", value=fmt_num(debt_to_equity[year]))
        st.plotly_chart(create_chart(
            debt_to_equity, "Debt-to-Equity Trend"), use_container_width=True)
        st.info(interpret_dte_trend(debt_to_equity, years))
        st.divider()

        st.header("4. Profitability Analysis", divider="blue")

        st.subheader("Gross Profit Margin")
        gp_cols = st.columns(len(years))
        for i, year in enumerate(years):
            gp_cols[i].metric(
                label=f"{year}", value=fmt_num(gp_margin[year], True))
        st.plotly_chart(create_chart(
            gp_margin, "Gross Profit Margin Trend"), use_container_width=True)
        st.info(interpret_gp_trend(gp_margin, years))
        st.divider()

        st.header("5. DuPont Analysis (Return on Equity)", divider="blue")

        st.subheader("Implied ROE")
        roe_cols = st.columns(len(years))
        for i, year in enumerate(years):
            roe_cols[i].metric(label=f"{year}", value=fmt_num(roe[year], True))
        st.plotly_chart(create_chart(roe, "Implied ROE Trend"),
                        use_container_width=True)
        st.info(interpret_dupont_trend(roe, years))
        st.divider()

        st.header("6. Market & Valuation Analysis", divider="blue")

        st.subheader("Price-Earnings (P/E) Ratio")
        pe_cols = st.columns(len(years))
        for i, year in enumerate(years):
            pe_cols[i].metric(label=f"{year}", value=fmt_num(pe_ratio[year]))
        st.plotly_chart(create_chart(
            pe_ratio, "Price-Earnings Trend"), use_container_width=True)
        st.info(interpret_pe_trend(pe_ratio, years))

        st.subheader("Dividend Yield")
        dy_cols = st.columns(len(years))
        for i, year in enumerate(years):
            dy_cols[i].metric(label=f"{year}", value=fmt_num(
                dividend_yield[year], True))
        st.plotly_chart(create_chart(
            dividend_yield, "Dividend Yield Trend"), use_container_width=True)
        st.info(interpret_dividend_trend(dividend_yield, div_cover, years))
        st.divider()

        st.header("7. Cash Flow & Coverage Analysis", divider="blue")

        st.subheader("Interest Coverage")
        ic_cols = st.columns(len(years))
        for i, year in enumerate(years):
            ic_cols[i].metric(
                label=f"{year}", value=fmt_num(interest_cover[year]))
        st.plotly_chart(create_chart(
            interest_cover, "Interest Coverage Trend"), use_container_width=True)
        st.info(interpret_ic_trend(interest_cover, years))

        st.subheader("OCF to Current Liabilities")
        ocf_cols = st.columns(len(years))
        for i, year in enumerate(years):
            ocf_cols[i].metric(label=f"{year}", value=fmt_num(ocf_to_cl[year]))
        st.plotly_chart(create_chart(
            ocf_to_cl, "OCF to Current Liabilities Trend"), use_container_width=True)
        st.info(interpret_ocf_trend(ocf_to_cl, years))
# --- 5. MAIN SCREEN MULTI-PDF AI EXTRACTION WORKSPACE ---
elif data_source == "AI PDF Extraction":
    st.header("🤖 AI Multi-Report PDF Extraction")
    st.markdown(
        "Upload **1 to 3 Annual Reports** for the same company to build a **3-to-5-year financial trend** in a single run."
    )

    with st.expander("📖 How to Use Multi-Report Extraction (Read Before Uploading)", expanded=True):
        st.markdown("""
1. **Why upload multiple files?** Most IFRS annual reports only show 2 years (current + comparative). Uploading 2 reports (e.g., 2025 & 2023) unlocks a 4-year trend; 3 reports can cover up to 5 years.
2. **Locate the Primary Financial Statements:** Open each PDF's Table of Contents and find the exact pages for the **Income Statement, Balance Sheet (Statement of Financial Position), and Cash Flow Statement** (usually 5 to 12 pages per report).
3. **Use Absolute PDF Viewer Page Numbers:** Enter the page number shown in your PDF reader's toolbar (e.g., `29 of 150`), **not** the printed page number at the bottom of the page.
4. **Overlapping Years & Restatements:** If a year appears in more than one report (e.g., 2024 appears in both the 2025 and 2024 reports), the AI automatically keeps the figures from the **most recent report** to capture any retrospective restatements.
5. **Save Your Merged CSV:** Once extraction finishes, use the **Download Merged CSV** button in the sidebar so you can reload this multi-year dataset instantly under *Upload CSV* without using another AI call.
        """)

    pdf_files = st.file_uploader(
        "Upload Annual Reports (PDF — up to 3 files)",
        type="pdf",
        accept_multiple_files=True
    )

    if pdf_files:
        if len(pdf_files) > 3:
            st.warning(
                "⚠️ Maximum of 3 PDF files allowed per run to protect accuracy and API limits. Only the first 3 uploaded files are shown below."
            )
            pdf_files = pdf_files[:3]

        st.subheader("📑 Set Page Ranges for Each Report")
        st.caption(
            "Enter the Start and End pages for each file below. Nothing will run until you click **Generate Financial Analysis**."
        )

        # Wrap all page inputs inside a form so Streamlit never reruns while typing
        with st.form("pdf_extraction_form"):
            file_configs = []

            for idx, pdf_file in enumerate(pdf_files):
                try:
                    pdf_file.seek(0)
                    reader = PyPDF2.PdfReader(pdf_file)
                    total_pages = len(reader.pages)
                except Exception as e:
                    st.error(f"Could not read **{pdf_file.name}**: {e}")
                    total_pages = 1

                col_name, col_start, col_end = st.columns([3, 1, 1])

                with col_name:
                    st.markdown(f"**{idx + 1}. 📄 {pdf_file.name}**")
                    st.caption(f"Total PDF pages: {total_pages}")

                file_key = f"{pdf_file.name}_{pdf_file.size}"

                with col_start:
                    start_page = st.number_input(
                        "Start Page",
                        min_value=1,
                        max_value=total_pages,
                        value=None,
                        step=1,
                        placeholder="e.g. 25",
                        key=f"start_{file_key}"
                    )

                with col_end:
                    end_page = st.number_input(
                        "End Page",
                        min_value=1,
                        max_value=total_pages,
                        value=None,
                        step=1,
                        placeholder="e.g. 34",
                        key=f"end_{file_key}"
                    )

                file_configs.append({
                    "file": pdf_file,
                    "name": pdf_file.name,
                    "total_pages": total_pages,
                    "start_page": start_page,
                    "end_page": end_page
                })

                if idx < len(pdf_files) - 1:
                    st.divider()

            submitted = st.form_submit_button(
                "🚀 Generate Financial Analysis",
                type="primary",
                use_container_width=True
            )

        # Only executes when the user explicitly clicks the submit button
        if submitted:
            validation_errors = []

            for cfg in file_configs:
                if cfg["start_page"] is None or cfg["end_page"] is None:
                    validation_errors.append(
                        f"**{cfg['name']}**: Please enter both a Start Page and an End Page."
                    )
                elif cfg["start_page"] > cfg["end_page"]:
                    validation_errors.append(
                        f"**{cfg['name']}**: Start Page ({cfg['start_page']}) cannot be greater than End Page ({cfg['end_page']})."
                    )

            if validation_errors:
                for err in validation_errors:
                    st.error(err)
            else:
                with st.spinner("Reading selected PDF pages and running AI extraction... this may take a moment."):
                    combined_pdf_text = ""
                    empty_text_files = []

                    for idx, cfg in enumerate(file_configs, start=1):
                        cfg["file"].seek(0)
                        pdf_reader = PyPDF2.PdfReader(cfg["file"])
                        start_idx = int(max(0, cfg["start_page"] - 1))
                        end_idx = int(
                            min(len(pdf_reader.pages), cfg["end_page"]))

                        doc_text = ""
                        for p in range(start_idx, end_idx):
                            extracted = pdf_reader.pages[p].extract_text()
                            if extracted:
                                doc_text += f"\n--- Page {p + 1} ---\n{extracted}"

                        if not doc_text.strip():
                            empty_text_files.append(
                                f"{cfg['name']} (pages {cfg['start_page']}–{cfg['end_page']})"
                            )
                        else:
                            combined_pdf_text += (
                                f"\n\n=== DOCUMENT {idx}: {cfg['name']} "
                                f"(Pages {cfg['start_page']} to {cfg['end_page']}) ===\n"
                                f"{doc_text}"
                            )

                    if empty_text_files:
                        st.warning(
                            "⚠️ No selectable text was found in: "
                            + ", ".join(empty_text_files)
                            + ". Ensure these pages are not scanned images."
                        )

                    if not combined_pdf_text.strip():
                        st.error(
                            "No readable text could be extracted from the selected pages. Please check your page numbers and try again.")
                    else:
                        model = genai.GenerativeModel('gemini-3.5-flash')

                        prompt = f"""
You are a senior financial auditor extracting and merging historical financial data from {len(file_configs)} IFRS-compliant corporate annual report(s) for the same company.
Your job is to produce a single consolidated multi-year dataset covering all available financial years across the provided documents (ideally 3 to 5 years).
Account for IFRS terminology variations (e.g., 'Turnover' vs 'Revenue').

CRITICAL MULTI-REPORT MERGING RULES:
1. OVERLAPPING YEARS & RESTATEMENTS (IAS 8 / IFRS 5): If a financial year appears in more than one document (e.g., 2024 appears as a comparative in the 2025 report and as the current year in the 2024 report), ALWAYS use the figures from the MOST RECENT annual report so retrospective restatements and reclassifications are respected.
2. UNIT / SCALE CONSISTENCY: Verify the reporting unit/scale in every document (e.g., R'000 vs R'millions, $'000 vs $'millions). If different reports use different scales, convert and normalize ALL figures to the scale used in the MOST RECENT annual report.
3. CHRONOLOGICAL COLUMNS: Order the year columns chronologically from oldest to newest (e.g., 2022,2023,2024,2025).
4. PLAIN NUMBERS ONLY: Output plain numeric values without currency symbols, thousand-separator commas, spaces, or parentheses (use a leading minus sign '-' for negative numbers). Use 0 if a line item genuinely does not apply.

CRITICAL INDUSTRY INSTRUCTION:
If this is an insurance, banking, or financial services company, you MUST map their specific terminology to the standard line items requested below.
- For "Revenue", look for "Insurance Revenue", "Net Investment Income", or "Total Income".
- For "Cost of Sales", look for "Insurance Service Expenses", "Claims Incurred", or "Interest Expense".
- If a concept genuinely does not exist (like 'Inventory' for an insurer), extract it with a value of 0.

Extract the following line items and standardise their exact names in the 'Line_Item' column:
- Revenue
- Cost of Sales
- Gross Profit
- Operating Profit
- Depreciation and Amortization
- Finance Costs
- Profit Before Tax
- Income Tax Expense
- Net Income
- Dividends Paid
- Operating Cash Flow
- Non-Current Assets
- Inventory
- Trade and Other Receivables
- Cash and Cash Equivalents
- Current Assets
- Total Assets
- Trade and Other Payables
- Current Liabilities
- Non-Current Liabilities
- Total Liabilities
- Total Equity
- Number of Shares
- Market Price per Share

Format the output STRICTLY as raw CSV text with the first column as 'Line_Item' and the subsequent columns as the years (e.g., 2022,2023,2024,2025).
Do NOT include markdown code fences (```csv), conversational text, or explanations. Output ONLY the raw CSV data.

Here is the raw text extracted from the report(s):
{combined_pdf_text}
"""

                        try:
                            response = model.generate_content(prompt)
                            raw_csv = response.text.strip()
                            raw_csv = re.sub(
                                r"^```(?:csv)?\s*", "", raw_csv, flags=re.IGNORECASE)
                            raw_csv = re.sub(r"\s*```$", "", raw_csv)

                            df = pd.read_csv(io.StringIO(raw_csv))
                            df.columns = [str(c).strip() for c in df.columns]
                            df['Line_Item'] = df['Line_Item'].astype(
                                str).str.strip()
                            df.set_index('Line_Item', inplace=True)

                            for col in df.columns:
                                df[col] = pd.to_numeric(
                                    df[col].astype(str).str.replace(
                                        ',', '', regex=False).str.strip(),
                                    errors='coerce'
                                )

                            st.session_state['financial_data'] = df
                            st.rerun()

                        except Exception as e:
                            st.error(
                                f"Extraction failed or the AI returned formatting we couldn't read: {e}")
                            if 'response' in locals() and hasattr(response, 'text'):
                                st.code(response.text)
    else:
        st.info(
            "👆 Drop 1 to 3 Annual Report PDFs above to configure their page ranges.")


# --- 6. PROFESSIONAL LANDING PAGE (Displays when no data is loaded) ---
else:
    st.markdown("### Welcome to your automated historical trend analysis tool.")
    st.markdown("This application transforms raw financial statements into actionable corporate insights, aligned with the latest reporting standards (including IFRS 18).")

    st.divider()

    # 1. Full-width Analytics Banner
    st.warning("**📈 Comprehensive Analytics**\n\nInstantly generate interactive trend charts, profitability ratios, DuPont analysis, liquidity, solvency, and working capital metrics to assess financial health using the following options below:")

    st.write("")

    # 2. Two-column layout for the input options
    col1, col2 = st.columns(2)

    with col1:
        st.success("**Option A: Direct CSV Upload**\n\nUpload a pre-formatted multi-year CSV. The app instantly structures your historical data for the analytical engine, skipping the need for AI processing.")
    with col2:
        st.info("**Option B: AI PDF Extraction**\n\nUpload 1 to 3 annual reports at once. Our Gemini AI engine reads each report's selected pages, reconciles overlapping years, and builds a unified multi-year trend automatically.")

    st.divider()

    # Dynamic neutral state messaging
    if data_source == "Upload CSV":
        st.markdown(
            "#### 👈 Please upload your multi-year financial CSV in the sidebar to begin.")
    else:
        st.markdown(
            "#### 👈 Get started by choosing an input method in the sidebar.")
