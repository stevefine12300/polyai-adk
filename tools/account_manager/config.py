from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from ruamel.yaml import YAML


@dataclass
class AccountConfig:
    name: str
    region: str
    account_id: str
    projects: list[str] | str  # "all" or list of project IDs


@dataclass
class MetricNames:
    """Mapping from report KPI names to actual metric event names in the platform.
    Different customers use different metric names — this lets the config adapt."""
    successful_booking: str = "SUCCESSFUL_BOOKING"
    successful_booking_covers: str = "SUCCESSFUL_BOOKING_COVERS"
    successful_amend: str = "SUCCESSFUL_AMEND"
    successful_cancel: str = "SUCCESSFUL_CANCEL"
    ooh: str = "OOH"


@dataclass
class ReportConfig:
    name: str
    accounts: list[AccountConfig]
    period_days: int
    recipients: list[str]
    metric_names: MetricNames = field(default_factory=MetricNames)
    revenue_per_cover: float = 40.0
    currency_symbol: str = ""  # auto-resolved from region if not set

    @property
    def since(self) -> datetime:
        now = datetime.now(timezone.utc)
        return (now - timedelta(days=self.period_days)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    @property
    def until(self) -> datetime:
        return datetime.now(timezone.utc)


REGION_CURRENCY = {
    "uk-1": "£",
    "us-1": "$",
    "euw-1": "€",
}


def _resolve_currency(accounts: list[AccountConfig], explicit: str) -> str:
    if explicit:
        return explicit
    if accounts:
        return REGION_CURRENCY.get(accounts[0].region, "$")
    return "$"


def load_config(path: str | Path) -> ReportConfig:
    yml = YAML()
    with open(path) as f:
        raw = yml.load(f)

    accounts = []
    for a in raw["accounts"]:
        accounts.append(AccountConfig(
            name=a["name"],
            region=a["region"],
            account_id=a["account_id"],
            projects=a.get("projects", "all"),
        ))

    mn_raw = raw.get("metric_names", {})
    metric_names = MetricNames(**{k: v for k, v in mn_raw.items() if k in MetricNames.__dataclass_fields__})

    explicit_currency = raw.get("currency_symbol", "")
    currency = _resolve_currency(accounts, explicit_currency)

    return ReportConfig(
        name=raw["name"],
        accounts=accounts,
        period_days=raw.get("period_days", 7),
        recipients=raw.get("recipients", []),
        metric_names=metric_names,
        revenue_per_cover=raw.get("revenue_per_cover", 40.0),
        currency_symbol=currency,
    )
