import csv
import json
from pathlib import Path

from pipeline.models import ExtractedReport
from pipeline.normalize import metric_flags, normalized_value

METRIC_FIELDS = (
    "revenue",
    "gross_margin",
    "headcount",
    "arr",
    "net_revenue_retention",
    "customer_churn",
    "cash_balance",
    "cash_burn",
)

METRICS_HEADERS = (
    "company",
    "period",
    "reporting_currency",
    "revenue",
    "revenue_currency",
    "gross_margin_pct",
    "headcount",
    "arr",
    "arr_currency",
    "net_revenue_retention_pct",
    "customer_churn_pct",
    "cash_balance",
    "cash_balance_currency",
    "monthly_cash_burn",
    "cash_burn_currency",
    "review_flags",
    "source_file",
)

REVIEW_QUEUE_HEADERS = (
    "company",
    "period",
    "metric",
    "flag",
    "reported_name",
    "reported_value",
    "normalized_value",
    "currency",
    "page",
    "confidence",
    "evidence",
    "source_file",
)

MetricsRow = dict[str, str | int | float | None]
ReviewQueueRow = dict[str, str | float | int | None]


def _display_value(report: ExtractedReport, field: str) -> int | float | None:
    metric = getattr(report.metrics, field)
    return normalized_value(metric, cash_burn=field == "cash_burn")


def _currency(report: ExtractedReport, field: str) -> str:
    metric = getattr(report.metrics, field)
    return metric.currency if metric and metric.currency else ""


def write_audit_json(output_dir: Path, report: ExtractedReport) -> None:
    audit_dir = output_dir / "raw_json"
    audit_dir.mkdir(parents=True, exist_ok=True)
    destination = audit_dir / f"{Path(report.source_file).stem}.json"
    destination.write_text(
        report.model_dump_json(indent=2),
        encoding="utf-8",
    )


def build_metrics_row(report: ExtractedReport) -> MetricsRow:
    """Build one normalized metrics row."""
    all_flags = set(report.report_flags)
    for field in METRIC_FIELDS:
        metric = getattr(report.metrics, field)
        if metric:
            all_flags.update(metric_flags(field, metric))

    return {
        "company": report.company,
        "period": report.period,
        "reporting_currency": report.reporting_currency,
        "revenue": _display_value(report, "revenue"),
        "revenue_currency": _currency(report, "revenue") or None,
        "gross_margin_pct": _display_value(report, "gross_margin"),
        "headcount": _display_value(report, "headcount"),
        "arr": _display_value(report, "arr"),
        "arr_currency": _currency(report, "arr") or None,
        "net_revenue_retention_pct": _display_value(
            report, "net_revenue_retention"
        ),
        "customer_churn_pct": _display_value(report, "customer_churn"),
        "cash_balance": _display_value(report, "cash_balance"),
        "cash_balance_currency": _currency(report, "cash_balance") or None,
        "monthly_cash_burn": _display_value(report, "cash_burn"),
        "cash_burn_currency": _currency(report, "cash_burn") or None,
        "review_flags": "|".join(sorted(all_flags)),
        "source_file": report.source_file,
    }


def build_review_queue_rows(report: ExtractedReport) -> list[ReviewQueueRow]:
    """Build rows for values requiring human review."""
    rows: list[ReviewQueueRow] = []

    for flag in sorted(set(report.report_flags)):
        rows.append(
            {
                "company": report.company,
                "period": report.period,
                "metric": "report",
                "flag": flag,
                "reported_name": None,
                "reported_value": None,
                "normalized_value": None,
                "currency": None,
                "page": None,
                "confidence": None,
                "evidence": None,
                "source_file": report.source_file,
            }
        )

    for field in METRIC_FIELDS:
        metric = getattr(report.metrics, field)
        if metric is None:
            continue

        for flag in metric_flags(field, metric):
            rows.append(
                {
                    "company": report.company,
                    "period": report.period,
                    "metric": field,
                    "flag": flag,
                    "reported_name": metric.reported_name,
                    "reported_value": metric.value,
                    "normalized_value": normalized_value(
                        metric,
                        cash_burn=field == "cash_burn",
                    ),
                    "currency": metric.currency,
                    "page": metric.page,
                    "confidence": metric.confidence,
                    "evidence": metric.evidence,
                    "source_file": report.source_file,
                }
            )

    return rows


def write_metrics_csv(output_dir: Path, reports: list[ExtractedReport]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "metrics.csv"

    with destination.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=METRICS_HEADERS)
        writer.writeheader()
        writer.writerows(build_metrics_row(report) for report in reports)


def write_review_queue_csv(
    output_dir: Path,
    reports: list[ExtractedReport],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "review_queue.csv"

    with destination.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=REVIEW_QUEUE_HEADERS)
        writer.writeheader()
        for report in reports:
            writer.writerows(build_review_queue_rows(report))


def write_errors_csv(output_dir: Path, errors: list[dict[str, str]]) -> None:
    destination = output_dir / "errors.csv"
    if not errors:
        if destination.exists():
            destination.unlink()
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["source_file", "error_type", "message"],
        )
        writer.writeheader()
        writer.writerows(errors)
