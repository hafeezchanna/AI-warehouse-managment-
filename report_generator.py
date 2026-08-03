"""
PDF report generator for the AI Warehouse Assistant.
Produces a navy & gold branded PDF report with KPI summary, charts
(category value, FSN breakdown, top products, daily dispatch trend),
low-stock list, and reorder recommendations.
"""

import os
import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

NAVY = colors.HexColor("#12244A")
NAVY_DARK = colors.HexColor("#0B1220")
GOLD = colors.HexColor("#D4AF37")
LIGHT_GREY = colors.HexColor("#F2F4F8")
TEXT_DARK = colors.HexColor("#1A1A1A")

DAY_COLS = [str(i) for i in range(1, 32)]


def _fig_to_image(fig, width=16 * cm):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=170, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width, height=width * 0.55)


def _chart_category_value(df):
    cat = df.groupby("Category", as_index=False)["Value"].sum().sort_values("Value", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.bar(cat["Category"], cat["Value"], color="#12244A")
    for b in bars:
        b.set_edgecolor("#D4AF37")
        b.set_linewidth(1.2)
    ax.set_title("Stock Value by Category", fontsize=13, weight="bold", color="#12244A")
    ax.set_ylabel("Value (Rs.)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    plt.xticks(rotation=15, ha="right")
    fig.tight_layout()
    return _fig_to_image(fig)


def _chart_fsn_pie(df):
    counts = df["FSN_Category"].value_counts()
    colors_map = {"Fast-Moving": "#D4AF37", "Slow-Moving": "#1C3866", "Non-Moving": "#B0B8C4"}
    fig, ax = plt.subplots(figsize=(6, 4.4))
    ax.pie(
        counts.values, labels=counts.index, autopct="%1.0f%%", startangle=90,
        colors=[colors_map.get(c, "#999999") for c in counts.index],
        textprops={"fontsize": 10},
    )
    ax.set_title("Fast / Slow / Non-Moving Split", fontsize=13, weight="bold", color="#12244A")
    fig.tight_layout()
    return _fig_to_image(fig, width=12 * cm)


def _chart_top_products(df, n=10):
    top = df.nlargest(n, "Value")[["Product_Name", "Value"]].sort_values("Value")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh(top["Product_Name"], top["Value"], color="#12244A", edgecolor="#D4AF37")
    ax.set_title(f"Top {n} Products by Stock Value", fontsize=13, weight="bold", color="#12244A")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    fig.tight_layout()
    return _fig_to_image(fig)


def _chart_daily_trend(df):
    daily = df[DAY_COLS].astype(float).sum().reset_index()
    daily.columns = ["Day", "Units"]
    daily["Day"] = daily["Day"].astype(int)
    daily = daily.sort_values("Day")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(daily["Day"], daily["Units"], marker="o", color="#D4AF37", linewidth=2,
            markerfacecolor="#12244A", markeredgecolor="#12244A")
    ax.set_title("Daily Dispatch Movement (Whole Month)", fontsize=13, weight="bold", color="#12244A")
    ax.set_xlabel("Day of Month")
    ax.set_ylabel("Units Dispatched")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    return _fig_to_image(fig)


def _df_to_table(df, col_widths=None, header_bg=NAVY):
    data = [list(df.columns)] + df.values.tolist()
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREY]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])
    t.setStyle(style)
    return t


def generate_report(df, output_path, report_title="AI Warehouse Assistant — Stock Report"):
    """
    df must already include FSN_Category, Forecast_Next_Period_Demand,
    Est_Days_Until_Stockout, Reorder_Recommended, Suggested_Reorder_Qty
    (i.e. output of analytics.full_analysis).
    """
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleGold", parent=styles["Title"], textColor=NAVY_DARK, fontSize=22,
        alignment=TA_CENTER, spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"], textColor=colors.HexColor("#4C5A72"),
        fontSize=11, alignment=TA_CENTER, spaceAfter=18,
    )
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=NAVY, spaceBefore=14, spaceAfter=8)
    body = ParagraphStyle("BodyText2", parent=styles["Normal"], fontSize=9.5, leading=13)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        topMargin=1.6 * cm, bottomMargin=1.6 * cm, leftMargin=1.4 * cm, rightMargin=1.4 * cm,
    )

    story = []

    # --- Title page ---
    story.append(Spacer(1, 40))
    story.append(Paragraph(report_title, title_style))
    story.append(Paragraph(
        f"Generated {datetime.now().strftime('%d %B %Y, %H:%M')} · "
        f"{len(df)} products across {df['Category'].nunique()} categories",
        subtitle_style,
    ))

    # KPI summary table
    kpis = [
        ["Metric", "Value"],
        ["Total Stock Value", f"Rs. {df['Value'].sum():,.0f}"],
        ["Total Closing Stock (units)", f"{df['Closing_Balance'].sum():,.0f}"],
        ["Total Dispatched (units)", f"{df['Dispatch'].sum():,.0f}"],
        ["Out of Stock Items", f"{int(df['Is_Out_of_Stock'].sum())}"],
        ["Low Stock Items (<=5 units)", f"{int(df['Is_Low_Stock'].sum())}"],
        ["Fast-Moving Products", f"{int((df['FSN_Category'] == 'Fast-Moving').sum())}"],
        ["Slow-Moving Products", f"{int((df['FSN_Category'] == 'Slow-Moving').sum())}"],
        ["Non-Moving Products", f"{int((df['FSN_Category'] == 'Non-Moving').sum())}"],
        ["Items Recommended for Reorder", f"{int(df['Reorder_Recommended'].sum())}"],
    ]
    kt = Table(kpis, colWidths=[9 * cm, 6 * cm])
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREY]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    story.append(Spacer(1, 10))
    story.append(kt)
    story.append(PageBreak())

    # --- Charts page 1 ---
    story.append(Paragraph("Stock Value Overview", h2))
    story.append(_chart_category_value(df))
    story.append(Spacer(1, 12))
    story.append(_chart_top_products(df))
    story.append(PageBreak())

    # --- Charts page 2: FSN + trend ---
    story.append(Paragraph("Movement Analysis & Forecasting", h2))
    story.append(_chart_fsn_pie(df))
    story.append(Spacer(1, 12))
    story.append(_chart_daily_trend(df))
    story.append(PageBreak())

    # --- Low stock table ---
    story.append(Paragraph("Low Stock & Out-of-Stock Items", h2))
    low = df[df["Is_Low_Stock"] | df["Is_Out_of_Stock"]].sort_values("Closing_Balance")
    if len(low):
        low_view = low[["Category", "Product_Name", "Packing", "Closing_Balance", "Value"]].copy()
        low_view["Closing_Balance"] = low_view["Closing_Balance"].map(lambda v: f"{v:,.0f}")
        low_view["Value"] = low_view["Value"].map(lambda v: f"{v:,.0f}")
        story.append(_df_to_table(low_view.head(30), col_widths=[3*cm, 6*cm, 2.3*cm, 2.6*cm, 2.6*cm]))
    else:
        story.append(Paragraph("No low-stock or out-of-stock items found.", body))
    story.append(Spacer(1, 16))

    # --- Reorder recommendations ---
    story.append(Paragraph("Reorder Recommendations (AI Forecast)", h2))
    reorder = df[df["Reorder_Recommended"]].sort_values("Est_Days_Until_Stockout")
    if len(reorder):
        r_view = reorder[["Product_Name", "Packing", "Closing_Balance",
                           "Est_Days_Until_Stockout", "Forecast_Next_Period_Demand",
                           "Suggested_Reorder_Qty"]].copy()
        r_view.columns = ["Product", "Packing", "Current Stock", "Days Left", "Forecast Demand", "Suggested Reorder"]
        r_view["Days Left"] = r_view["Days Left"].map(lambda v: f"{v:,.0f}")
        r_view["Current Stock"] = r_view["Current Stock"].map(lambda v: f"{v:,.0f}")
        r_view["Forecast Demand"] = r_view["Forecast Demand"].map(lambda v: f"{v:,.0f}")
        r_view["Suggested Reorder"] = r_view["Suggested Reorder"].map(lambda v: f"{v:,.0f}")
        story.append(_df_to_table(r_view.head(30), col_widths=[5.5*cm, 2*cm, 2.2*cm, 1.8*cm, 2.3*cm, 2.5*cm]))
        story.append(Spacer(1, 8))
        story.append(Paragraph(
            "Forecast method: trend-adjusted moving average over this month's daily "
            "dispatch figures, projected across the next 30-day period with a 20% "
            "safety buffer. Treat as a planning guide, not a guarantee.", body,
        ))
    else:
        story.append(Paragraph("No items currently need reordering based on this month's data.", body))

    # --- Fast moving products page ---
    story.append(PageBreak())
    story.append(Paragraph("Top Fast-Moving Products", h2))
    fast = df[df["FSN_Category"] == "Fast-Moving"].sort_values("Dispatch", ascending=False)
    if len(fast):
        f_view = fast[["Product_Name", "Packing", "Dispatch", "Active_Days", "Closing_Balance"]].head(20).copy()
        f_view.columns = ["Product", "Packing", "Dispatched", "Active Days", "Closing Balance"]
        for c in ["Dispatched", "Closing Balance"]:
            f_view[c] = f_view[c].map(lambda v: f"{v:,.0f}")
        story.append(_df_to_table(f_view, col_widths=[6*cm, 2.2*cm, 2.5*cm, 2.5*cm, 3*cm]))
    else:
        story.append(Paragraph("No fast-moving products identified this period.", body))

    story.append(Spacer(1, 16))
    story.append(Paragraph("Slow-Moving & Non-Moving Products (Review Candidates)", h2))
    slow_non = df[df["FSN_Category"].isin(["Slow-Moving", "Non-Moving"])].sort_values("Value", ascending=False)
    if len(slow_non):
        s_view = slow_non[["Product_Name", "Packing", "FSN_Category", "Closing_Balance", "Value"]].head(20).copy()
        s_view.columns = ["Product", "Packing", "Status", "Closing Balance", "Value"]
        for c in ["Closing Balance", "Value"]:
            s_view[c] = s_view[c].map(lambda v: f"{v:,.0f}")
        story.append(_df_to_table(s_view, col_widths=[5.5*cm, 2*cm, 2.5*cm, 2.5*cm, 2.5*cm]))

    doc.build(story)
    return output_path
