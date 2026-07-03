"""Generate markdown tables and email body from weekly KPIs."""

from datetime import datetime

from tools.account_manager.metrics.kpis import WeeklyKPIs, DailyKPIs


def _fmt_date(date_str: str) -> str:
    """Convert YYYY-MM-DD to '28 Jun' style."""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%-d %b")
    except (ValueError, TypeError):
        return date_str


def _fmt_revenue(amount: float, symbol: str = "$") -> str:
    return f"{symbol}{amount:,.0f}"


def _fmt_pct(value: float) -> str:
    return f"{round(value)}%"


def _fmt_int(value: int | float) -> str:
    return f"{int(value):,}"


def generate_summary_table(kpis: WeeklyKPIs, symbol: str = "$") -> str:
    """Generate a markdown weekly summary totals table."""
    lines = [
        "| KPI | Total |",
        "|---|---|",
        f"| Total Calls | {_fmt_int(kpis.total_calls)} |",
        f"| Calls Automated | {_fmt_int(kpis.calls_automated)} |",
        f"| Automation Rate | {_fmt_pct(kpis.automation_rate)} |",
        f"| Reservations Booked | {_fmt_int(kpis.total_bookings)} |",
        f"| Covers Booked | {_fmt_int(kpis.total_covers)} |",
        f"| Estimated Revenue | {_fmt_revenue(kpis.total_estimated_revenue, symbol)} |",
        f"| OOH Calls Handled | {_fmt_int(kpis.total_ooh_calls)} |",
        f"| OOH Covers Booked | {_fmt_int(kpis.total_ooh_covers)} |",
        f"| OOH Estimated Revenue | {_fmt_revenue(kpis.total_ooh_revenue, symbol)} |",
        f"| OOH % of Total Covers | {_fmt_pct(kpis.ooh_cover_pct)} |",
        f"| Bookings Modified | {_fmt_int(kpis.total_amendments)} |",
        f"| Bookings Cancelled | {_fmt_int(kpis.total_cancellations)} |",
    ]
    return "\n".join(lines)


def generate_daily_table(kpis: WeeklyKPIs, symbol: str = "$") -> str:
    """Generate a markdown daily detail table."""
    header = (
        "| Date | Total Calls | Automated | Auto Rate | Bookings | Covers | "
        "Revenue | OOH Calls | OOH Covers | OOH Revenue | Amendments | Cancellations |"
    )
    separator = "|---|---|---|---|---|---|---|---|---|---|---|---|"
    lines = [header, separator]

    for day in kpis.daily:
        rev = day.covers * kpis.revenue_per_cover
        ooh_rev = day.ooh_covers * kpis.revenue_per_cover
        lines.append(
            f"| {day.date} | {_fmt_int(day.total_calls)} | {_fmt_int(day.calls_automated)} | "
            f"{_fmt_pct(day.automation_rate)} | {_fmt_int(day.bookings)} | {_fmt_int(day.covers)} | "
            f"{_fmt_revenue(rev, symbol)} | {_fmt_int(day.ooh_calls)} | {_fmt_int(day.ooh_covers)} | "
            f"{_fmt_revenue(ooh_rev, symbol)} | {_fmt_int(day.amendments)} | {_fmt_int(day.cancellations)} |"
        )

    return "\n".join(lines)


def _period_label(kpis: WeeklyKPIs) -> str:
    """Human-readable period description."""
    if len(kpis.daily) <= 7:
        return "week"
    elif len(kpis.daily) <= 31:
        return "period"
    else:
        return "period"


def generate_email_body(
    customer_name: str,
    kpis: WeeklyKPIs,
    symbol: str = "$",
) -> str:
    """Generate a narrative email body with inline bold numbers."""
    s = symbol
    period = _period_label(kpis)
    rpc = kpis.revenue_per_cover
    lines = []

    lines.append(f"Hi {customer_name},")
    lines.append("")
    lines.append(
        f"Please find below your KPI review for the period "
        f"{_fmt_date(kpis.period_start)} to {_fmt_date(kpis.period_end)}."
    )
    lines.append("")

    # Headline Numbers
    lines.append("**Headline Numbers:**")
    lines.append("")
    lines.append(
        f"- The agent handled **{_fmt_int(kpis.total_calls)} calls** over the {period}, "
        f"automating {_fmt_int(kpis.calls_automated)} of them "
        f"(**{_fmt_pct(kpis.automation_rate)}**) without any human handoff."
    )
    lines.append(
        f"- **{_fmt_int(kpis.total_bookings)} reservations** were successfully booked, "
        f"covering **{_fmt_int(kpis.total_covers)} guests** and generating an estimated "
        f"**{_fmt_revenue(kpis.total_estimated_revenue, s)} in revenue "
        f"(at {s}{rpc:,.0f}/cover)**."
    )
    if kpis.total_amendments > 0 or kpis.total_cancellations > 0:
        lines.append(
            f"- The agent also processed **{_fmt_int(kpis.total_amendments)} booking "
            f"amendments** and **{_fmt_int(kpis.total_cancellations)} cancellations** "
            f"autonomously."
        )
    lines.append("")

    # Out-of-Hours Value
    lines.append("**Out-of-Hours Value:**")
    lines.append("")
    if kpis.total_ooh_calls > 0:
        lines.append(
            f"- The agent fielded **{_fmt_int(kpis.total_ooh_calls)} out-of-hours calls**, "
            f"booking **{_fmt_int(kpis.total_ooh_covers)} covers** during those windows "
            f"— representing {_fmt_revenue(kpis.total_ooh_revenue, s)} in estimated "
            f"incremental revenue that would otherwise have been entirely lost."
        )
        lines.append(
            f"- OOH bookings account for approximately "
            f"**{_fmt_pct(kpis.ooh_cover_pct)} of all covers booked over the period.**"
        )
    else:
        lines.append("- No out-of-hours calls were recorded during this period.")
    lines.append("")

    # Notable Highlights
    lines.append("**Notable Highlights:**")
    lines.append("")
    highlights = _generate_highlights(kpis, symbol)
    for h in highlights:
        lines.append(f"- {h}")
    lines.append("")

    # Sign-off
    lines.append(
        "If you have any questions about these metrics or would like to discuss "
        "further optimisations, please don't hesitate to reach out."
    )
    lines.append("")
    lines.append("Best regards,")
    lines.append("The PolyAI Team")

    return "\n".join(lines)


def _generate_highlights(kpis: WeeklyKPIs, symbol: str = "$") -> list[str]:
    """Generate 2-3 narrative highlights from the period."""
    highlights = []
    s = symbol
    rpc = kpis.revenue_per_cover

    best_booking = kpis.best_booking_day
    if best_booking and best_booking.bookings > 0:
        rev = best_booking.covers * rpc
        ooh_part = ""
        if best_booking.ooh_covers > 0:
            ooh_rev = best_booking.ooh_covers * rpc
            ooh_part = (
                f" — including **{_fmt_int(best_booking.ooh_covers)} OOH covers "
                f"worth {_fmt_revenue(ooh_rev, s)}**"
            )
        highlights.append(
            f"{_fmt_date(best_booking.date)} was the single best day: "
            f"{_fmt_int(best_booking.bookings)} reservations, "
            f"{_fmt_int(best_booking.covers)} covers, "
            f"**{_fmt_revenue(rev, s)} in revenue**{ooh_part}."
        )

    best = kpis.best_day
    if best and best.total_calls > 0 and best != best_booking:
        highlights.append(
            f"{_fmt_date(best.date)} saw the highest call volume with "
            f"**{_fmt_int(best.total_calls)} calls** at a "
            f"**{_fmt_pct(best.automation_rate)} automation rate**."
        )

    best_ooh = kpis.best_ooh_day
    if best_ooh and best_ooh.ooh_covers > 0 and best_ooh != best_booking:
        ooh_rev = best_ooh.ooh_covers * rpc
        highlights.append(
            f"{_fmt_date(best_ooh.date)} saw the highest OOH cover count in a single day: "
            f"**{_fmt_int(best_ooh.ooh_covers)} covers "
            f"({_fmt_revenue(ooh_rev, s)})** booked entirely outside operating hours."
        )

    if not highlights:
        highlights.append("No standout metrics to highlight this period.")

    return highlights[:3]
