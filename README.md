# AI Warehouse Assistant

An AI-powered Streamlit dashboard for warehouse stock analytics, built on a real
daily stock report (Pesticides, Fertilizer, Micronutrient, Herbicides/Weedicides).

## What's included

- **`clean_data.py`** — Parses the raw, messy stock report export (merged
  category headers, day-by-day columns, `#DIV/0!` errors, comma-formatted
  numbers) into a clean, tidy dataset. Validated: totals for stock value,
  closing balance, and dispatch all match the report's own summary footer
  exactly.
- **`analytics.py`** — FSN (Fast / Slow / Non-Moving) classification and a
  30-day demand forecast per product using a trend-adjusted moving average
  of this month's daily dispatch figures, plus days-until-stockout and
  reorder-quantity recommendations.
- **`stock_ledger.py`** — Records new stock transactions (Receiving,
  Dispatch, Return) to a persistent CSV ledger (`stock_transactions_log.csv`)
  and recalculates balances on top of the base cleaned dataset — so the
  app's numbers update immediately as new activity is logged, without
  needing to re-edit the original report.
- **`report_generator.py`** — Builds a navy & gold branded multi-page PDF
  report (KPI summary, category/top-product charts, FSN pie chart, daily
  dispatch trend, low-stock table, reorder recommendations, fast/slow/
  non-moving product lists) using matplotlib + reportlab.
- **`app.py`** — The Streamlit application:
  - **Dashboard** — KPIs, stock value by category, product count breakdown,
    top 10 products by value, daily dispatch movement chart.
  - **Product Explorer** — Search and sort all products.
  - **Low Stock Alerts** — Out-of-stock, negative-balance (data issue), and
    low-stock (≤5 units) items flagged automatically.
  - **AI Forecast & FSN** — Fast/Slow/Non-Moving breakdown, 30-day demand
    forecast, days-until-stockout, and reorder quantity suggestions.
  - **Manage Stock** — Form to record new Receiving / Dispatch / Return
    transactions against any product, with transaction history, undo, and
    clear-all controls.
  - **PDF Report** — One-click PDF export of the full analysis with charts.
  - **Ask the AI** — Chatbot that answers questions about the loaded stock
    data, including FSN and forecast questions. Uses the Claude API if you
    paste an API key in the sidebar; otherwise falls back to built-in
    rule-based answers.
  - **Full Data Table** — Browse and download the cleaned dataset as CSV.
  - **Light / Dark mode toggle** — Navy & gold brand theme in both modes.
- **`STOCK_REPORT_JUL_26.csv`** — Your original raw data file.
- **`clean_stock_data.csv`** — The cleaned output (generated automatically
  on first run, also saved here for reference).

## Fast / Slow / Non-Moving analysis & forecasting

- **Non-Moving**: zero dispatch all month (candidates for clearance/review).
- **Fast-Moving**: top third of products by dispatch volume with at least
  3 active dispatch days.
- **Slow-Moving**: any product with some activity that doesn't meet the
  fast-moving bar.
- **Forecast**: `(average daily dispatch + trend slope adjustment) × 30 days`,
  giving a transparent, explainable projection rather than a black-box
  model — appropriate for a report where you need to justify the numbers.
- **Reorder logic**: flagged when a product's current stock would run out
  within the 30-day forecast window; suggested reorder quantity covers the
  forecast demand plus a 20% safety buffer.

## Managing stock (adding dispatch/receiving entries)

Go to **Manage Stock** in the sidebar, pick a product, choose Receiving /
Dispatch / Return, enter a quantity and date, and submit. This is saved to
`stock_transactions_log.csv` and immediately reflected in every other page
(Dashboard, Forecast, Low Stock Alerts, PDF Report). Use **Undo Last
Transaction** or **Clear All Transactions** if you make a mistake.

## PDF Reports

Go to **PDF Report** in the sidebar and click **Generate PDF Report**. The
report reflects whatever categories are currently selected in the sidebar
filter, and includes all charts, tables, and forecast/reorder
recommendations as of that moment.


## Data cleaning notes

The raw CSV is a real-world export with several quirks that are now handled
automatically:

| Issue in raw file | How it's handled |
|---|---|
| Category names embedded as pseudo rows (e.g. "Pesticides", "Fertilizer") | Detected and forward-filled into a proper `Category` column |
| `#DIV/0!` error strings | Converted to `NaN`, then treated as 0 where appropriate |
| Comma-formatted numbers (e.g. `12,282,727.00`) | Parsed to proper floats |
| Blank/merged separator rows | Dropped |
| Negative closing balances (dispatch exceeding recorded stock) | Flagged in a dedicated `Is_Negative_Stock` column and surfaced on the Low Stock Alerts page as a data-quality issue to review |

## How to run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   streamlit run app.py
   ```
3. Open the local URL Streamlit prints (usually `http://localhost:8501`).

## Using the AI chatbot with Claude

Paste your Anthropic API key into the password field on the "Ask the AI"
page. The key is only kept for your current browser session and is never
saved to disk. Without a key, the chatbot still works using rule-based
logic over the same dataset.

## Notes for your final project write-up

- Data source: real daily stock report (not synthetic), covering 136
  products across 4 categories.
- Tech stack: Python, Pandas, Plotly, Streamlit, Anthropic Claude API.
- Suggested talking points: the data-cleaning pipeline (handling
  spreadsheet-export quirks is a realistic supply-chain data engineering
  problem), the dual-mode AI assistant (graceful degradation without an
  API key), and the low-stock/negative-balance detection as a practical
  inventory-control feature.
