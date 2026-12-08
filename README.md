# Corporate Financial Analyser

An automated multi-year financial statement analysis web application built with **Python**, **Streamlit**, and **Google Gemini AI**. Designed for both finance professionals and users without formal financial analysis training, it transforms raw IFRS corporate annual reports (PDFs) or structured CSVs into multi-year trends, interactive Plotly charts, benchmark ratings, and plain-English insights.

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://corporate-financial-analyser.streamlit.app/)

**Live App:** [corporate-financial-analyser.streamlit.app](https://corporate-financial-analyser.streamlit.app/)
---

## Dashboard Preview

![Interactive Financial Trend Charts](assets/dashboard.png)

![Ratio Explanations and Performance Benchmarks](assets/commentary.png)
---

## The Problem It Solves

Analysing a company's financial health comes with two major hurdles:

1. **Fragmented Multi-Year Data:** Standard IFRS annual reports typically present only two financial years (the current year and one comparative). Building a meaningful 3-to-5-year trend manually requires pulling figures across multiple PDFs, reconciling retrospective restatements, and standardising reporting scales.
2. **High Barrier for Non-Finance Users:** Even after calculating financial ratios, raw numbers rarely speak for themselves. Retail investors, students, and business owners without core accounting knowledge often struggle to tell whether a final figure signals healthy performance or a red flag.

**Corporate Financial Analyser** bridges both gaps by ingesting **1 to 3 annual reports concurrently**, reconciling overlapping periods, and translating every ratio into clear explanations and performance benchmarks in a single run.

---

## Key Features

- **Multi-Report AI PDF Extraction:** Upload 1 to 3 annual reports for the same company, configure exact statement page ranges inside a form-gated workspace, and extract 24 standardised financial line items via Gemini AI.
- **IFRS & Accounting-Aware Merging:**
  - **Restatement Priority (IAS 8 / IFRS 5):** Automatically keeps figures from the most recent annual report whenever comparative years overlap across documents.
  - **Unit Normalisation:** Detects differing reporting scales (e.g., R'000 vs. R'millions) and normalises all periods to the latest report's scale.
  - **Sector Mapping:** Maps industry-specific terminology (including insurance, banking, and financial services) to standard analytical line items, aligned with modern reporting structures including IFRS 18.
- **Comprehensive Ratio Engine:** Automatically computes multi-year metrics across Profitability, DuPont Analysis, Liquidity, Solvency, Working Capital, Market Valuation (P/E, Dividend Yield), and Cash Flow Coverage (Interest Cover, OCF to Current Liabilities).
- **Accessible Explanations & Performance Intervals:** Built for users without a technical finance background—each metric includes a clear explanation of what the ratio measures, what the final figure represents, and automated trend commentary classifying performance into intuitive benchmark intervals (**good**, **moderate**, or **bad/concerning**).
- **Interactive Visualisations:** Renders dynamic Plotly trend charts for every ratio group so multi-year shifts are easy to spot at a glance.
- **Merged CSV Export & Direct Reload:** Download the consolidated multi-year dataset as a clean CSV and reload it directly under *Upload CSV* for instant repeat analysis without consuming another AI call.

---

## Tech Stack

- **Frontend & Deployment:** Streamlit, Streamlit Community Cloud
- **AI Extraction Engine:** Google Gemini API (`google-generativeai`)
- **Data Processing & Visualisation:** Pandas, NumPy, Plotly
- **PDF Parsing:** PyPDF2
- **Development & Version Control:** Visual Studio Code, Git & GitHub

---

## Running Locally

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/ExecutiveP/Corporate-Financial-Analyser.git](https://github.com/ExecutiveP/Corporate-Financial-Analyser.git)
   cd Corporate-Financial-Analyser
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key:**
   Create a `.streamlit/secrets.toml` file in the project root and add your key:
   ```toml
   GEMINI_API_KEY = "your_api_key_here"
   ```

4. **Launch the app:**
   ```bash
   streamlit run app.py
   ```