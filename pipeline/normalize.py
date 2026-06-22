import re
from decimal import Decimal

from pipeline.models import ExtractedReport, MetricValue


SCALE_MULTIPLIERS = {
    "unit": 1,
    "thousand": 1_000,
    "million": 1_000_000,
    "billion": 1_000_000_000,
}


def normalized_value(
    metric: MetricValue | None,
    *,
    cash_burn: bool = False,
) -> int | float | None:
    if metric is None:
        return None

    value = Decimal(str(metric.value)) * SCALE_MULTIPLIERS[metric.scale]
    if cash_burn:
        value = abs(value)

    if value == value.to_integral_value():
        return int(value)

    return float(value)


def metric_flags(name: str, metric: MetricValue) -> list[str]:
    flags = set(metric.review_flags)

    if metric.confidence < 0.90:
        flags.add("low_confidence")
    if metric.source_kind == "commentary":
        flags.add("commentary_only")
    if metric.source_kind == "footnote":
        flags.add("footnote_only")
    if metric.unit == "currency" and not metric.currency:
        flags.add("currency_missing")
    if name == "cash_balance" and "restricted" in metric.reported_name.lower():
        flags.add("restricted_cash")

    return sorted(flags)


def add_document_flags(report: ExtractedReport, document: str) -> None:
    """Add deterministic report-level flags from filename and source text."""
    flags = set(report.report_flags)

    if re.search(r"\brestat(?:e|ed|ement)\b", document, re.IGNORECASE):
        flags.add("restatement")

    filename_period = re.search(
        r"\b(Q[1-4])[_ -](20\d{2})\b",
        report.source_file,
        re.IGNORECASE,
    )
    if filename_period:
        expected = f"{filename_period.group(1).upper()} {filename_period.group(2)}"
        if expected.lower() not in report.period.lower():
            flags.add("period_mismatch")

    report.report_flags = sorted(flags)
