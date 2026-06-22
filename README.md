# TieOut PDF Metric Extraction

Extract eight normalized portfolio metrics from quarterly PDF reports:

- Revenue
- Gross margin
- Headcount / FTE
- ARR
- NRR / NDR / NPR
- Logo/customer churn
- Cash balance/equivalents
- Monthly cash burn

The pipeline preserves page-level evidence, uses DeepSeek JSON output with local
Pydantic validation, normalizes numeric scales deterministically, and creates
review flags.

## Setup

```bash
uv sync
```

Create `.env` from `.env.example` and add your API key:

```env
DEEPSEEK_API_KEY=your_api_key_here
```

Optional `.env` settings:

```env
TIEOUT_INPUT_DIR=Tech Challenge Package
TIEOUT_OUTPUT_DIR=output
DEEPSEEK_MODEL=deepseek-v4-flash
```

## Run

Process every PDF in the input directory:

```bash
uv run python main.py
```

The runner intentionally has no command-line arguments. Change its input,
output, or model through `.env`.

Generated files:

```text
output/
|-- metrics.csv
|-- review_queue.csv
|-- errors.csv              # only created when failures occur
`-- raw_json/
    `-- one audit file per PDF
```
