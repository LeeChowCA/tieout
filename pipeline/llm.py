import json
import os
from textwrap import dedent

from openai import OpenAI as DeepSeekClient
from pydantic import ValidationError

from pipeline.models import ExtractedReport

UNAVAILABLE_VALUES = {
    "",
    "-",
    "n/a",
    "na",
    "none",
    "null",
    "not applicable",
    "not available",
    "not disclosed",
    "not provided",
    "not reported",
    "unavailable",
}

SYSTEM_PROMPT = """
You extract portfolio-company metrics from quarterly reports.

Return one valid JSON object matching the supplied JSON schema. Include every
schema field and use null for unavailable metrics. Do not return Markdown,
explanations, or text outside the JSON object.

For an unavailable metric, set the entire metric field to null. Never return a
metric object whose value is null, "N/A", "not reported", or similar text.

Extract only values explicitly supported by the supplied document. Never
estimate, annualize, interpolate, or calculate a metric from changes in other
values.

Canonical metric definitions:
- revenue: total top-line revenue recognized for the report period. Prefer an
  explicitly reported total over revenue components. A differently named value
  may be used only when the document explicitly says it is equivalent to
  recognized revenue; add ambiguous_alias when judgment is required. Never use
  ARR, payment volume, loan book value, or pipeline value as revenue.
- gross_margin: gross margin percentage for the report period.
- headcount: total period-end employees, headcount, or FTE.
- arr: period-end annual recurring revenue, including Contracted ARR,
  Subscription ARR, or End-of-Period ARR.
- net_revenue_retention: NRR, NDR, NPR, Net Revenue Retention, Net Dollar
  Retention, or Net Pound Retention. Do not use gross revenue retention.
- customer_churn: logo churn or customer churn percentage. Do not substitute
  revenue churn or retention.
- cash_balance: cash balance or cash and equivalents at period end. If the
  disclosed value includes restricted cash, extract it and add restricted_cash.
- cash_burn: explicitly reported monthly net burn or monthly cash burn. Return
  burn as a positive outflow even when the source uses parentheses.

Extraction rules:
- Extract the value for the report's primary period, not a prior-period
  comparison column.
- Search tables, commentary, and footnotes.
- Preserve the numeric value as shown and represent k/M/B using scale
  thousand/million/billion. Use scale=unit when no suffix applies.
- Percentages use unit=percent and values such as 78, not 0.78.
- Headcount uses unit=count.
- Revenue, ARR, cash balance, and cash burn use unit=currency and include the
  currency code when it is stated or clearly applies to the whole report.
- Keep evidence short and exact. Set its page to the page containing it.
- source_kind identifies whether the evidence came from a table, commentary,
  or footnote.
- Add commentary_only or footnote_only when applicable.
- Add restatement when a value or prior period is explicitly restated.
- Add conflicting_value if the document contains unresolved conflicting values.
- Add inferred_value only to expose an unavoidable inference; confidence should
  then be low. Prefer null over inference.
- report_flags should identify explicit restatements, entity renames/rebrands,
  period mismatches, or extraction warnings.
""".strip()

EXAMPLE_JSON = {
    "company": "Example Inc.",
    "period": "Q2 2025",
    "reporting_currency": "USD",
    "source_file": "Example_Q2_2025.pdf",
    "metrics": {
        "revenue": {
            "value": 8.4,
            "scale": "million",
            "unit": "currency",
            "currency": "USD",
            "reported_name": "Recognized Revenue",
            "evidence": "Recognized Revenue $8.4M",
            "page": 1,
            "source_kind": "table",
            "confidence": 0.98,
            "review_flags": [],
        },
        "gross_margin": None,
        "headcount": None,
        "arr": None,
        "net_revenue_retention": None,
        "customer_churn": None,
        "cash_balance": None,
        "cash_burn": None,
    },
    "report_flags": [],
}


def create_deepseek_client() -> DeepSeekClient:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is not configured.")

    return DeepSeekClient(
        api_key=api_key,
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    )


def normalize_unavailable_metrics(payload: object) -> object:
    """Convert model-generated unavailable metric objects to schema nulls."""
    if not isinstance(payload, dict):
        return payload

    metrics = payload.get("metrics")
    if not isinstance(metrics, dict):
        return payload

    for metric_name, metric in metrics.items():
        if not isinstance(metric, dict):
            continue

        value = metric.get("value")
        if value is None:
            metrics[metric_name] = None
        elif isinstance(value, str) and value.strip().lower() in UNAVAILABLE_VALUES:
            metrics[metric_name] = None

    return payload


def extract_metrics(
    document: str,
    source_file: str,
    model: str,
    client: DeepSeekClient | None = None,
) -> ExtractedReport:
    """Use DeepSeek JSON mode and validate the result with Pydantic."""
    api = client or create_deepseek_client()
    schema = json.dumps(
        ExtractedReport.model_json_schema(),
        ensure_ascii=False,
    )
    example = json.dumps(EXAMPLE_JSON, ensure_ascii=False)

    response = api.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": dedent(
                    f"""
                    Source filename: {source_file}

                    JSON schema:
                    {schema}

                    Example JSON output:
                    {example}

                    Extract the eight canonical metrics from this report and
                    return JSON:

                    {document}
                    """
                ).strip(),
            },
        ],
        response_format={"type": "json_object"},
        max_tokens=6_000,
        extra_body={"thinking": {"type": "disabled"}},
    )

    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("DeepSeek returned an empty JSON response.")

    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"DeepSeek returned invalid JSON at character {exc.pos}: {exc.msg}"
        ) from exc

    payload = normalize_unavailable_metrics(payload)

    try:
        report = ExtractedReport.model_validate(payload)
    except ValidationError as exc:
        summary = "; ".join(
            (
                f"{'.'.join(str(part) for part in error['loc'])}: "
                f"{error['msg']} (input={error.get('input')!r})"
            )
            for error in exc.errors()[:5]
        )
        raise RuntimeError(
            f"DeepSeek returned JSON that failed schema validation: {summary}"
        ) from exc

    # The local filename is authoritative, regardless of model output.
    report.source_file = source_file
    return report
