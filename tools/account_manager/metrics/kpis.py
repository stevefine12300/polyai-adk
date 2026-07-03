"""Compute weekly KPIs from conversation detail data.

Each conversation detail dict has a 'metrics' field:
    {METRIC_NAME: [{timestamp: str, value: str|None}, ...], ...}

The metric names are configurable per-customer via MetricNames in config.
"""

from collections import defaultdict
from datetime import datetime, timezone
from dataclasses import dataclass, field

from tools.account_manager.config import MetricNames


@dataclass
class DailyKPIs:
    date: str  # YYYY-MM-DD
    total_calls: int = 0
    handoffs: int = 0
    bookings: int = 0
    covers: int = 0
    ooh_calls: int = 0
    ooh_covers: int = 0
    amendments: int = 0
    cancellations: int = 0

    @property
    def calls_automated(self) -> int:
        return self.total_calls - self.handoffs

    @property
    def automation_rate(self) -> float:
        return (self.calls_automated / self.total_calls * 100) if self.total_calls else 0.0

    @property
    def estimated_revenue(self) -> float:
        return 0.0  # set by caller with revenue_per_cover

    @property
    def ooh_revenue(self) -> float:
        return 0.0  # set by caller with revenue_per_cover


@dataclass
class WeeklyKPIs:
    period_start: str
    period_end: str
    daily: list[DailyKPIs] = field(default_factory=list)
    revenue_per_cover: float = 40.0

    @property
    def total_calls(self) -> int:
        return sum(d.total_calls for d in self.daily)

    @property
    def total_handoffs(self) -> int:
        return sum(d.handoffs for d in self.daily)

    @property
    def calls_automated(self) -> int:
        return self.total_calls - self.total_handoffs

    @property
    def automation_rate(self) -> float:
        return (self.calls_automated / self.total_calls * 100) if self.total_calls else 0.0

    @property
    def total_bookings(self) -> int:
        return sum(d.bookings for d in self.daily)

    @property
    def total_covers(self) -> int:
        return sum(d.covers for d in self.daily)

    @property
    def total_estimated_revenue(self) -> float:
        return self.total_covers * self.revenue_per_cover

    @property
    def total_ooh_calls(self) -> int:
        return sum(d.ooh_calls for d in self.daily)

    @property
    def total_ooh_covers(self) -> int:
        return sum(d.ooh_covers for d in self.daily)

    @property
    def total_ooh_revenue(self) -> float:
        return self.total_ooh_covers * self.revenue_per_cover

    @property
    def ooh_cover_pct(self) -> float:
        return (self.total_ooh_covers / self.total_covers * 100) if self.total_covers else 0.0

    @property
    def total_amendments(self) -> int:
        return sum(d.amendments for d in self.daily)

    @property
    def total_cancellations(self) -> int:
        return sum(d.cancellations for d in self.daily)

    @property
    def best_day(self) -> DailyKPIs | None:
        if not self.daily:
            return None
        return max(self.daily, key=lambda d: d.total_calls)

    @property
    def best_booking_day(self) -> DailyKPIs | None:
        if not self.daily:
            return None
        return max(self.daily, key=lambda d: d.bookings)

    @property
    def best_ooh_day(self) -> DailyKPIs | None:
        ooh_days = [d for d in self.daily if d.ooh_calls > 0]
        if not ooh_days:
            return None
        return max(ooh_days, key=lambda d: d.ooh_covers)


def _has_metric(conv: dict, metric_name: str) -> bool:
    return metric_name in conv.get("metrics", {})


def _metric_count(conv: dict, metric_name: str) -> int:
    """Count how many times a metric was logged in a conversation."""
    events = conv.get("metrics", {}).get(metric_name, [])
    return len(events)


def _metric_value_sum(conv: dict, metric_name: str) -> float:
    """Sum the numeric values of a metric across its events."""
    events = conv.get("metrics", {}).get(metric_name, [])
    total = 0.0
    for e in events:
        v = e.get("value")
        if v is not None:
            try:
                total += float(v)
            except (ValueError, TypeError):
                pass
    return total


def _conv_date(conv: dict) -> str:
    """Extract the date string (YYYY-MM-DD) from a conversation."""
    started = conv.get("startedAt", "")
    if not started:
        return ""
    try:
        dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return ""


def compute_kpis(
    conversations: list[dict],
    metric_names: MetricNames,
    revenue_per_cover: float = 40.0,
) -> WeeklyKPIs:
    """Compute daily and weekly KPIs from conversation detail data."""
    by_date: dict[str, list[dict]] = defaultdict(list)
    for conv in conversations:
        date = _conv_date(conv)
        if date:
            by_date[date].append(conv)

    dates = sorted(by_date.keys())
    daily_kpis = []

    for date in dates:
        convs = by_date[date]
        day = DailyKPIs(date=date)
        day.total_calls = len(convs)
        day.handoffs = sum(1 for c in convs if c.get("handoff"))

        for c in convs:
            day.bookings += _metric_count(c, metric_names.successful_booking)
            day.covers += _metric_value_sum(c, metric_names.successful_booking_covers)
            day.amendments += _metric_count(c, metric_names.successful_amend)
            day.cancellations += _metric_count(c, metric_names.successful_cancel)

            is_ooh = _has_metric(c, metric_names.ooh)
            if is_ooh:
                day.ooh_calls += 1
                day.ooh_covers += _metric_value_sum(c, metric_names.successful_booking_covers)

        daily_kpis.append(day)

    period_start = dates[0] if dates else ""
    period_end = dates[-1] if dates else ""

    return WeeklyKPIs(
        period_start=period_start,
        period_end=period_end,
        daily=daily_kpis,
        revenue_per_cover=revenue_per_cover,
    )
