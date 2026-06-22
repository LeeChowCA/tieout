# Approach

1. **Scope:** Since the PDFs are inconsistent and this is a take-home hour
   assessment, the goal is to extract useful common metrics rather than every
   available data point.
2. **Metric selection:** Revenue, gross margin, headcount, ARR, NRR, customer
   churn, cash balance, and cash burn were selected because they are important
   for portfolio monitoring and appear across many of the reports(I asked Claude and Codex to scan all pdf files beforehand).
3. **Extraction method:** The pipeline uses a hybrid approach. `pdfplumber`
   extracts page-aware text and tables, while DeepSeek interprets and structures
   the messy content. This is more practical here than using only a traditional
   PDF parser or a fully AI-based extraction tool such as OpenDataLoader.
4. **Snapshot exclusion:** The portfolio snapshot is excluded because it
   duplicates selected standalone company reports.
5. **CSV output:** CSV is widely supported and easy to inspect, import, and
   export across spreadsheets, databases, and analytics tools.
6. **Why AI:** AI handles inconsistent labels and layouts precisely and
   cost-effectively. Pydantic validation, source evidence, and review flags help
   identify extraction errors. I extracted PDF files many times using Deepseek v4 flash, it only costs me 5 cents(refer to deepseek_usage.png in root)
7. **Future improvement:** Companies could be grouped by category, with
   category-specific metrics and extraction scripts applied to each group(because company from different fields have different type of reports and have different standards). Add
   OCR support for scanned PDFs(assume some companies may send non-pdf format reports, who knows.) and validate extracted values against prior
   reporting periods. Allow users to export more type of files such as excel sheet.
8. **DeekSeek key:** I Sent through email just in case you need it. 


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


Generated files:

```text
output/
|-- metrics.csv
|-- review_queue.csv
|-- errors.csv              # only created when failures occur
`-- raw_json/
    `-- one audit file per PDF
```
