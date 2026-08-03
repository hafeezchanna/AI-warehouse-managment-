"""
AI Warehouse Assistant
A Streamlit dashboard + AI chatbot for warehouse stock analytics,
built on real daily stock report data (Pesticides, Fertilizer,
Micronutrient, Herbicides/Weedicides).

Features:
- Light / Dark mode toggle (navy & gold brand theme)
- KPI overview, category breakdown, low-stock alerts
- Searchable / filterable product explorer
- AI chatbot (Claude API if a key is provided, else rule-based fallback)
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import tempfile
from clean_data import load_and_clean, RAW_PATH
from analytics import full_analysis
import stock_ledger
from report_generator import generate_report

# ----------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="AI Warehouse Assistant",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------
# Theme handling (Light / Dark) — Navy & Gold brand palette
# ----------------------------------------------------------------------
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

THEMES = {
    "dark": {
        "bg": "#0B1220",
        "bg_secondary": "#111C33",
        "card": "#152238",
        "text": "#EAF0FA",
        "text_muted": "#9FB1CC",
        "navy": "#12244A",
        "navy_light": "#1C3866",
        "gold": "#D4AF37",
        "gold_light": "#F0D774",
        "border": "#22345A",
        "good": "#3DDC97",
        "warn": "#F2B84B",
        "bad": "#F26D6D",
        "plot_template": "plotly_dark",
    },
    "light": {
        "bg": "#F7F8FB",
        "bg_secondary": "#FFFFFF",
        "card": "#FFFFFF",
        "text": "#0B1220",
        "text_muted": "#4C5A72",
        "navy": "#0F2A52",
        "navy_light": "#173B6E",
        "gold": "#B8860B",
        "gold_light": "#D4AF37",
        "border": "#E1E6EF",
        "good": "#1E9E6C",
        "warn": "#B9770E",
        "bad": "#C0392B",
        "plot_template": "plotly_white",
    },
}

T = THEMES[st.session_state.theme]

CSS = f"""
<style>
.stApp {{
    background-color: {T['bg']};
    color: {T['text']};
}}
section[data-testid="stSidebar"] {{
    background-color: {T['bg_secondary']};
    border-right: 1px solid {T['border']};
}}
h1, h2, h3, h4 {{
    color: {T['text']};
    font-family: 'Segoe UI', sans-serif;
}}
.brand-header {{
    background: linear-gradient(135deg, {T['navy']} 0%, {T['navy_light']} 100%);
    padding: 22px 28px;
    border-radius: 14px;
    border: 1px solid {T['gold']};
    margin-bottom: 22px;
}}
.brand-header h1 {{
    color: {T['gold_light']};
    margin: 0;
    font-size: 28px;
}}
.brand-header p {{
    color: #DCE4F2;
    margin: 4px 0 0 0;
    font-size: 14px;
}}
.kpi-card {{
    background-color: {T['card']};
    border: 1px solid {T['border']};
    border-left: 4px solid {T['gold']};
    border-radius: 10px;
    padding: 16px 18px;
    text-align: left;
}}
.kpi-label {{
    color: {T['text_muted']};
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
.kpi-value {{
    color: {T['text']};
    font-size: 26px;
    font-weight: 700;
    margin-top: 4px;
}}
.section-card {{
    background-color: {T['card']};
    border: 1px solid {T['border']};
    border-radius: 12px;
    padding: 18px 20px;
    margin-bottom: 16px;
}}
.stDataFrame {{
    border: 1px solid {T['border']};
    border-radius: 8px;
}}
div[data-testid="stMetricValue"] {{
    color: {T['gold']};
}}
.badge-bad {{
    background-color: {T['bad']}22;
    color: {T['bad']};
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
}}
.badge-warn {{
    background-color: {T['warn']}22;
    color: {T['warn']};
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
}}
.badge-good {{
    background-color: {T['good']}22;
    color: {T['good']};
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------
# Data loading (cached)
# ----------------------------------------------------------------------
@st.cache_data
def get_base_data():
    return load_and_clean(RAW_PATH)


def get_live_data():
    """Base cleaned data + any stock transactions recorded via the ledger, then FSN/forecast analysis."""
    base = get_base_data()
    live = stock_ledger.apply_ledger(base)
    return full_analysis(live)


df = get_live_data()
DAY_COLS = [str(i) for i in range(1, 32)]

# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📦 AI Warehouse Assistant")
    st.caption("Navy & Gold Edition")

    theme_choice = st.toggle("🌙 Dark mode", value=(st.session_state.theme == "dark"))
    new_theme = "dark" if theme_choice else "light"
    if new_theme != st.session_state.theme:
        st.session_state.theme = new_theme
        st.rerun()

    st.divider()
    page = st.radio(
        "Navigate",
        ["📊 Dashboard", "🔍 Product Explorer", "⚠️ Low Stock Alerts",
         "🔮 AI Forecast & FSN", "📝 Manage Stock", "📄 PDF Report",
         "🤖 Ask the AI", "📋 Full Data Table"],
        label_visibility="collapsed",
    )

    st.divider()
    categories = sorted(df["Category"].unique().tolist())
    selected_categories = st.multiselect("Filter by category", categories, default=categories)

    st.divider()
    st.caption("Data source: STOCK_REPORT_JUL_26.csv")
    st.caption(f"{len(df)} products · {len(categories)} categories")

filtered = df[df["Category"].isin(selected_categories)] if selected_categories else df.iloc[0:0]

# ----------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------
st.markdown(
    f"""
    <div class="brand-header">
        <h1>AI Warehouse Assistant</h1>
        <p>Real-time stock intelligence · Pesticides · Fertilizer · Micronutrient · Herbicides</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------
# Helper: KPI card
# ----------------------------------------------------------------------
def kpi_card(label, value, col):
    col.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------
# PAGE: Dashboard
# ----------------------------------------------------------------------
if page == "📊 Dashboard":
    c1, c2, c3, c4 = st.columns(4)
    kpi_card("Total Stock Value", f"₨ {filtered['Value'].sum():,.0f}", c1)
    kpi_card("Total Closing Stock (units)", f"{filtered['Closing_Balance'].sum():,.0f}", c2)
    kpi_card("Total Dispatched (units)", f"{filtered['Dispatch'].sum():,.0f}", c3)
    kpi_card("Low Stock Items", f"{int(filtered['Is_Low_Stock'].sum())}", c4)

    st.write("")
    left, right = st.columns([1.2, 1])

    with left:
        st.markdown("#### Stock Value by Category")
        cat_value = filtered.groupby("Category", as_index=False)["Value"].sum().sort_values("Value", ascending=False)
        fig = px.bar(
            cat_value, x="Category", y="Value", text_auto=".2s",
            color="Category",
            color_discrete_sequence=[T["gold"], T["navy_light"], T["good"], T["warn"], T["bad"]],
        )
        fig.update_layout(
            template=T["plot_template"], showlegend=False,
            paper_bgcolor=T["card"], plot_bgcolor=T["card"],
            font_color=T["text"], height=380,
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("#### Product Count by Category")
        cat_count = filtered["Category"].value_counts().reset_index()
        cat_count.columns = ["Category", "Count"]
        fig2 = px.pie(
            cat_count, names="Category", values="Count", hole=0.5,
            color_discrete_sequence=[T["gold"], T["navy_light"], T["good"], T["warn"]],
        )
        fig2.update_layout(
            template=T["plot_template"],
            paper_bgcolor=T["card"], font_color=T["text"], height=380,
            legend=dict(orientation="h", y=-0.1),
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Top 10 Products by Stock Value")
    top10 = filtered.nlargest(10, "Value")[["Category", "Product_Name", "Packing", "Closing_Balance", "Value"]]
    fig3 = px.bar(
        top10.sort_values("Value"), x="Value", y="Product_Name", orientation="h",
        color="Value", color_continuous_scale=[T["navy"], T["gold"]],
    )
    fig3.update_layout(
        template=T["plot_template"], paper_bgcolor=T["card"], plot_bgcolor=T["card"],
        font_color=T["text"], height=420, coloraxis_showscale=False,
        yaxis_title="", xaxis_title="Value (₨)",
    )
    st.plotly_chart(fig3, use_container_width=True)

    st.markdown("#### Daily Dispatch Movement (Whole Month)")
    daily_totals = filtered[DAY_COLS].sum().reset_index()
    daily_totals.columns = ["Day", "Units Moved"]
    daily_totals["Day"] = daily_totals["Day"].astype(int)
    daily_totals = daily_totals.sort_values("Day")
    fig4 = px.line(daily_totals, x="Day", y="Units Moved", markers=True)
    fig4.update_traces(line_color=T["gold"], marker=dict(color=T["navy_light"], size=7))
    fig4.update_layout(
        template=T["plot_template"], paper_bgcolor=T["card"], plot_bgcolor=T["card"],
        font_color=T["text"], height=350,
    )
    st.plotly_chart(fig4, use_container_width=True)


# ----------------------------------------------------------------------
# PAGE: Product Explorer
# ----------------------------------------------------------------------
elif page == "🔍 Product Explorer":
    st.markdown("#### Search & Explore Products")
    search = st.text_input("Search product name", "")
    view = filtered.copy()
    if search:
        view = view[view["Product_Name"].str.contains(search, case=False, na=False)]

    sort_by = st.selectbox("Sort by", ["Value", "Closing_Balance", "Dispatch", "Total_Monthly_Movement"])
    view = view.sort_values(sort_by, ascending=False)

    st.dataframe(
        view[["Category", "Product_Name", "Packing", "Opening_Balance", "Receiving",
              "Dispatch", "Return", "Closing_Balance", "Value"]],
        use_container_width=True, height=520,
        column_config={
            "Value": st.column_config.NumberColumn(format="₨ %d"),
        },
    )
    st.caption(f"Showing {len(view)} of {len(filtered)} products")


# ----------------------------------------------------------------------
# PAGE: Low Stock Alerts
# ----------------------------------------------------------------------
elif page == "⚠️ Low Stock Alerts":
    st.markdown("#### Items Needing Attention")

    out_of_stock = filtered[filtered["Is_Out_of_Stock"]]
    negative = filtered[filtered["Is_Negative_Stock"]]
    low = filtered[filtered["Is_Low_Stock"] & ~filtered["Is_Out_of_Stock"]]

    c1, c2, c3 = st.columns(3)
    kpi_card("Out of Stock", len(out_of_stock), c1)
    kpi_card("Negative Balance (data issue)", len(negative), c2)
    kpi_card("Low Stock (≤5 units)", len(low), c3)

    if len(negative):
        st.markdown("##### 🔴 Negative Closing Balance — likely dispatch exceeded recorded stock")
        st.dataframe(
            negative[["Category", "Product_Name", "Packing", "Opening_Balance",
                      "Receiving", "Dispatch", "Closing_Balance"]],
            use_container_width=True,
        )

    st.markdown("##### 🟠 Out of Stock / Low Stock")
    combined = pd.concat([out_of_stock, low]).sort_values("Closing_Balance")
    st.dataframe(
        combined[["Category", "Product_Name", "Packing", "Closing_Balance", "Dispatch", "Value"]],
        use_container_width=True, height=460,
    )


# ----------------------------------------------------------------------
# PAGE: AI Forecast & FSN Analysis
# ----------------------------------------------------------------------
elif page == "🔮 AI Forecast & FSN":
    st.markdown("#### Fast / Slow / Non-Moving Analysis & Demand Forecast")
    st.caption(
        "Classification is based on this month's dispatch activity. Forecast uses a "
        "trend-adjusted moving average of daily dispatch, projected 30 days ahead with "
        "a 20% safety buffer — transparent statistics, not a black-box model."
    )

    fc = filtered

    c1, c2, c3, c4 = st.columns(4)
    kpi_card("Fast-Moving", int((fc["FSN_Category"] == "Fast-Moving").sum()), c1)
    kpi_card("Slow-Moving", int((fc["FSN_Category"] == "Slow-Moving").sum()), c2)
    kpi_card("Non-Moving", int((fc["FSN_Category"] == "Non-Moving").sum()), c3)
    kpi_card("Recommended Reorders", int(fc["Reorder_Recommended"].sum()), c4)

    st.write("")
    left, right = st.columns([1, 1.3])
    with left:
        st.markdown("##### FSN Distribution")
        counts = fc["FSN_Category"].value_counts().reset_index()
        counts.columns = ["FSN_Category", "Count"]
        fig = px.pie(
            counts, names="FSN_Category", values="Count", hole=0.5,
            color="FSN_Category",
            color_discrete_map={"Fast-Moving": T["gold"], "Slow-Moving": T["navy_light"], "Non-Moving": T["text_muted"]},
        )
        fig.update_layout(template=T["plot_template"], paper_bgcolor=T["card"], font_color=T["text"], height=360)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("##### Top Fast-Moving Products (by Dispatch)")
        fast = fc[fc["FSN_Category"] == "Fast-Moving"].nlargest(10, "Dispatch")
        fig2 = px.bar(
            fast.sort_values("Dispatch"), x="Dispatch", y="Product_Name", orientation="h",
            color_discrete_sequence=[T["gold"]],
        )
        fig2.update_layout(
            template=T["plot_template"], paper_bgcolor=T["card"], plot_bgcolor=T["card"],
            font_color=T["text"], height=360, yaxis_title="",
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("##### 🧭 Reorder Recommendations")
    reorder = fc[fc["Reorder_Recommended"]].sort_values("Est_Days_Until_Stockout")
    if len(reorder):
        show = reorder[["Category", "Product_Name", "Packing", "Closing_Balance",
                         "Avg_Daily_Dispatch", "Est_Days_Until_Stockout",
                         "Forecast_Next_Period_Demand", "Suggested_Reorder_Qty"]].copy()
        show.columns = ["Category", "Product", "Packing", "Current Stock", "Avg Daily Use",
                        "Days Until Stockout", "30-Day Forecast", "Suggested Reorder Qty"]
        st.dataframe(show, use_container_width=True, height=380)
    else:
        st.info("No items currently need reordering based on this period's data.")

    st.markdown("##### 🐢 Slow-Moving & Non-Moving (Review Candidates)")
    slow_non = fc[fc["FSN_Category"].isin(["Slow-Moving", "Non-Moving"])].sort_values("Value", ascending=False)
    st.dataframe(
        slow_non[["Category", "Product_Name", "Packing", "FSN_Category", "Closing_Balance", "Value"]],
        use_container_width=True, height=380,
    )


# ----------------------------------------------------------------------
# PAGE: Manage Stock (add dispatch / receiving / return transactions)
# ----------------------------------------------------------------------
elif page == "📝 Manage Stock":
    st.markdown("#### Record a Stock Transaction")
    st.caption("Add a new Receiving, Dispatch, or Return entry. Balances update immediately across the whole app.")

    product_options = df[["Category", "Product_Name", "Packing"]].drop_duplicates()
    product_options["label"] = (
        product_options["Product_Name"] + " — " + product_options["Packing"].astype(str)
        + " (" + product_options["Category"] + ")"
    )

    with st.form("add_transaction_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            chosen_label = st.selectbox("Product", product_options["label"].tolist())
            txn_type = st.selectbox("Transaction Type", ["Dispatch", "Receiving", "Return"])
        with col2:
            quantity = st.number_input("Quantity", min_value=0.0, step=1.0)
            txn_date = st.date_input("Date")
        notes = st.text_input("Notes (optional)")
        submitted = st.form_submit_button("➕ Add Transaction")

        if submitted:
            row = product_options[product_options["label"] == chosen_label].iloc[0]
            if quantity <= 0:
                st.error("Please enter a quantity greater than 0.")
            else:
                stock_ledger.add_transaction(
                    category=row["Category"], product_name=row["Product_Name"],
                    packing=row["Packing"], txn_type=txn_type, quantity=quantity,
                    txn_date=txn_date, notes=notes,
                )
                st.success(f"Recorded: {txn_type} of {quantity:.0f} units for {row['Product_Name']} ({row['Packing']}).")
                st.rerun()

    st.divider()
    st.markdown("##### Transaction History")
    ledger = stock_ledger.load_ledger()
    if len(ledger):
        st.dataframe(ledger.sort_values("Timestamp", ascending=False), use_container_width=True, height=320)
        c1, c2 = st.columns(2)
        if c1.button("↩️ Undo Last Transaction"):
            stock_ledger.delete_last_transaction()
            st.rerun()
        if c2.button("🗑️ Clear All Transactions", type="secondary"):
            stock_ledger.clear_ledger()
            st.rerun()
    else:
        st.info("No transactions recorded yet. Add one above.")


# ----------------------------------------------------------------------
# PAGE: PDF Report
# ----------------------------------------------------------------------
elif page == "📄 PDF Report":
    st.markdown("#### Generate a PDF Stock Report")
    st.caption(
        "Includes KPI summary, category & top-product charts, FSN breakdown, "
        "daily dispatch trend, low-stock list, and AI reorder recommendations."
    )

    if st.button("📄 Generate PDF Report", type="primary"):
        with st.spinner("Building report..."):
            analyzed = filtered
            out_path = os.path.join(tempfile.gettempdir(), "AI_Warehouse_Stock_Report.pdf")
            generate_report(analyzed, out_path)
            with open(out_path, "rb") as f:
                pdf_bytes = f.read()
        st.success("Report generated.")
        st.download_button(
            "⬇️ Download PDF Report", pdf_bytes,
            file_name="AI_Warehouse_Stock_Report.pdf", mime="application/pdf",
        )


# ----------------------------------------------------------------------
# PAGE: Ask the AI (Claude API + rule-based fallback)
# ----------------------------------------------------------------------
elif page == "🤖 Ask the AI":
    st.markdown("#### Ask questions about your warehouse stock")
    st.caption("Uses the Claude API if a key is provided below, otherwise falls back to built-in rule-based answers.")

    api_key = st.text_input("Anthropic API key (optional — kept only for this session)", type="password")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for role, msg in st.session_state.chat_history:
        with st.chat_message(role):
            st.markdown(msg)

    def rule_based_answer(q, data):
        ql = q.lower()
        if "fast moving" in ql or "fast-moving" in ql:
            n = int((data["FSN_Category"] == "Fast-Moving").sum())
            names = ", ".join(data[data["FSN_Category"] == "Fast-Moving"]["Product_Name"].head(5).tolist())
            return f"There are **{n}** fast-moving products. Examples: {names}."
        if "slow moving" in ql or "slow-moving" in ql:
            n = int((data["FSN_Category"] == "Slow-Moving").sum())
            names = ", ".join(data[data["FSN_Category"] == "Slow-Moving"]["Product_Name"].head(5).tolist())
            return f"There are **{n}** slow-moving products. Examples: {names}."
        if "non-moving" in ql or "non moving" in ql or "dead stock" in ql:
            n = int((data["FSN_Category"] == "Non-Moving").sum())
            return f"There are **{n}** non-moving (dead stock) products with zero dispatch this period."
        if "reorder" in ql or "forecast" in ql:
            n = int(data["Reorder_Recommended"].sum())
            names = ", ".join(data[data["Reorder_Recommended"]]["Product_Name"].head(5).tolist())
            return f"**{n}** products are recommended for reorder based on the 30-day forecast. Examples: {names}."
        if "low stock" in ql:
            n = int(data["Is_Low_Stock"].sum())
            names = ", ".join(data[data["Is_Low_Stock"]]["Product_Name"].head(5).tolist())
            return f"There are **{n}** low-stock items (≤5 units). Examples: {names}."
        if "out of stock" in ql:
            n = int(data["Is_Out_of_Stock"].sum())
            return f"There are **{n}** products currently out of stock."
        if "total value" in ql or "stock value" in ql:
            return f"Total stock value across selected categories is **₨ {data['Value'].sum():,.0f}**."
        if "dispatch" in ql:
            return f"Total units dispatched this month: **{data['Dispatch'].sum():,.0f}**."
        if "category" in ql or "categories" in ql:
            counts = data["Category"].value_counts()
            lines = "\n".join(f"- {c}: {n} products" for c, n in counts.items())
            return f"Categories in view:\n{lines}"
        # try to find a specific product name mention
        for name in data["Product_Name"].unique():
            if name.lower()[:8] in ql:
                row = data[data["Product_Name"] == name].iloc[0]
                return (f"**{name}** ({row['Packing']}): closing balance "
                        f"{row['Closing_Balance']:.0f} units, value ₨ {row['Value']:,.0f}.")
        return ("I can answer questions about low stock, out-of-stock items, total value, "
                "dispatch totals, categories, or a specific product name. Try asking about one of those, "
                "or add an Anthropic API key above for open-ended natural language answers.")

    def claude_answer(q, data, key):
        import anthropic
        summary = data.describe(include="all").to_string()
        top = data.nlargest(15, "Value")[["Category", "Product_Name", "Closing_Balance", "Value"]].to_string()
        low = data[data["Is_Low_Stock"]][["Category", "Product_Name", "Closing_Balance"]].head(20).to_string()
        client = anthropic.Anthropic(api_key=key)
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=600,
            messages=[{
                "role": "user",
                "content": (
                    "You are a warehouse stock analyst. Answer the user's question using only "
                    "the data summaries below. Be concise and specific.\n\n"
                    f"DATA SUMMARY:\n{summary}\n\nTOP VALUE ITEMS:\n{top}\n\n"
                    f"LOW STOCK ITEMS:\n{low}\n\nQUESTION: {q}"
                ),
            }],
        )
        return "".join(b.text for b in resp.content if hasattr(b, "text"))

    prompt = st.chat_input("Ask about stock levels, categories, or specific products...")
    if prompt:
        st.session_state.chat_history.append(("user", prompt))
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    if api_key:
                        answer = claude_answer(prompt, filtered, api_key)
                    else:
                        answer = rule_based_answer(prompt, filtered)
                except Exception as e:
                    answer = f"(Claude API call failed, using fallback) {rule_based_answer(prompt, filtered)}\n\n_Error: {e}_"
                st.markdown(answer)
        st.session_state.chat_history.append(("assistant", answer))


# ----------------------------------------------------------------------
# PAGE: Full Data Table
# ----------------------------------------------------------------------
elif page == "📋 Full Data Table":
    st.markdown("#### Full Cleaned Dataset")
    st.dataframe(filtered, use_container_width=True, height=600)
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download filtered data as CSV", csv, "warehouse_stock_filtered.csv", "text/csv")
