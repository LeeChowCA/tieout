from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Scale = Literal["unit", "thousand", "million", "billion"]
MetricUnit = Literal["currency", "percent", "count"]
SourceKind = Literal["table", "commentary", "footnote"]
MetricFlag = Literal[
    "ambiguous_alias",
    "restatement",
    "restricted_cash",
    "commentary_only",
    "footnote_only",
    "conflicting_value",
    "inferred_value",
    "unclear_unit",
]
ReportFlag = Literal[
    "restatement",
    "entity_rename",
    "period_mismatch",
    "extraction_warning",
]


class MetricValue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: float = Field(description="Numeric value as reported, before scale expansion.")
    scale: Scale
    unit: MetricUnit
    currency: str | None = Field(
        description="ISO-style currency code such as USD or GBP, or null."
    )
    reported_name: str
    evidence: str = Field(description="Short exact source text supporting the value.")
    page: int = Field(ge=1)
    source_kind: SourceKind
    confidence: float = Field(ge=0, le=1)
    review_flags: list[MetricFlag]


class ReportMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revenue: MetricValue | None
    gross_margin: MetricValue | None
    headcount: MetricValue | None
    arr: MetricValue | None
    net_revenue_retention: MetricValue | None
    customer_churn: MetricValue | None
    cash_balance: MetricValue | None
    cash_burn: MetricValue | None


class ExtractedReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str
    period: str
    reporting_currency: str | None
    source_file: str
    metrics: ReportMetrics
    report_flags: list[ReportFlag]
