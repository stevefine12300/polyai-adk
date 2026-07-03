"""CLI entry point for the Account Manager weekly KPI report.

Usage:
    python -m tools.account_manager.cli --config reports/example_weekly.yaml
    python -m tools.account_manager.cli --config reports/example_weekly.yaml --output report.html
    python -m tools.account_manager.cli --config reports/example_weekly.yaml --json
    python -m tools.account_manager.cli --config reports/example_weekly.yaml --email-body
"""

import argparse
import json
import sys

from tools.account_manager.config import load_config
from tools.account_manager.data import (
    fetch_conversations,
    fetch_conversation_details,
    resolve_projects,
)
from tools.account_manager.metrics.kpis import compute_kpis
from tools.account_manager.report import (
    generate_daily_table,
    generate_email_body,
    generate_summary_table,
)


def main():
    parser = argparse.ArgumentParser(description="Generate weekly KPI report for PolyAI voice agents")
    parser.add_argument("--config", required=True, help="Path to report YAML config")
    parser.add_argument("--output", help="Write output to file instead of stdout")
    parser.add_argument("--json", action="store_true", help="Output raw KPI data as JSON")
    parser.add_argument("--email-body", action="store_true", help="Output only the email body text")
    args = parser.parse_args()

    config = load_config(args.config)
    all_project_kpis = {}

    for account in config.accounts:
        projects = resolve_projects(account.region, account.account_id, account.projects)
        print(f"Processing {account.name}: {len(projects)} project(s)", file=sys.stderr)

        for project_id, project_name in projects.items():
            print(f"  Fetching conversations for {project_name} ({project_id})...", file=sys.stderr)
            conversations = fetch_conversations(
                region=account.region,
                project_id=project_id,
                since=config.since,
                until=config.until,
            )
            print(f"  Found {len(conversations)} conversations in period", file=sys.stderr)

            if not conversations:
                continue

            print(f"  Fetching conversation details...", file=sys.stderr)
            details = fetch_conversation_details(
                region=account.region,
                project_id=project_id,
                conversations=conversations,
            )

            kpis = compute_kpis(
                conversations=details,
                metric_names=config.metric_names,
                revenue_per_cover=config.revenue_per_cover,
            )

            key = f"{account.name} - {project_name}"
            all_project_kpis[key] = kpis

    if not all_project_kpis:
        print("No conversation data found for the configured period.", file=sys.stderr)
        sys.exit(1)

    output = _format_output(args, config, all_project_kpis)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Report written to {args.output}", file=sys.stderr)
    else:
        print(output)


def _format_output(args, config, all_project_kpis: dict) -> str:
    if args.json:
        return _to_json(all_project_kpis, config.currency_symbol)

    parts = []
    for label, kpis in all_project_kpis.items():
        if args.email_body:
            customer_name = config.accounts[0].name
            parts.append(generate_email_body(customer_name, kpis, config.currency_symbol))
        else:
            parts.append(f"# {label}")
            parts.append("")
            parts.append("## Weekly Summary")
            parts.append(generate_summary_table(kpis, config.currency_symbol))
            parts.append("")
            parts.append("## Daily Detail")
            parts.append(generate_daily_table(kpis, config.currency_symbol))
            parts.append("")

    return "\n".join(parts)


def _to_json(all_project_kpis: dict, symbol: str) -> str:
    result = {}
    for label, kpis in all_project_kpis.items():
        result[label] = {
            "period_start": kpis.period_start,
            "period_end": kpis.period_end,
            "summary": {
                "total_calls": kpis.total_calls,
                "calls_automated": kpis.calls_automated,
                "automation_rate": round(kpis.automation_rate),
                "total_bookings": kpis.total_bookings,
                "total_covers": int(kpis.total_covers),
                "estimated_revenue": kpis.total_estimated_revenue,
                "ooh_calls": kpis.total_ooh_calls,
                "ooh_covers": int(kpis.total_ooh_covers),
                "ooh_revenue": kpis.total_ooh_revenue,
                "ooh_cover_pct": round(kpis.ooh_cover_pct),
                "amendments": kpis.total_amendments,
                "cancellations": kpis.total_cancellations,
            },
            "daily": [
                {
                    "date": d.date,
                    "total_calls": d.total_calls,
                    "calls_automated": d.calls_automated,
                    "automation_rate": round(d.automation_rate),
                    "bookings": d.bookings,
                    "covers": int(d.covers),
                    "estimated_revenue": d.covers * kpis.revenue_per_cover,
                    "ooh_calls": d.ooh_calls,
                    "ooh_covers": int(d.ooh_covers),
                    "ooh_revenue": d.ooh_covers * kpis.revenue_per_cover,
                    "amendments": d.amendments,
                    "cancellations": d.cancellations,
                }
                for d in kpis.daily
            ],
        }
    return json.dumps(result, indent=2)


if __name__ == "__main__":
    main()
