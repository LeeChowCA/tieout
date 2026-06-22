import os
from pathlib import Path

from dotenv import load_dotenv

from pipeline.export import (
    write_audit_json,
    write_errors_csv,
    write_metrics_csv,
    write_review_queue_csv,
)
from pipeline.llm import extract_metrics
from pipeline.normalize import add_document_flags
from pipeline.pdf import extract_pdf, format_document


def main() -> int:
    load_dotenv()

    input_dir = Path(os.getenv("TIEOUT_INPUT_DIR", "Tech Challenge Package"))
    output_dir = Path(os.getenv("TIEOUT_OUTPUT_DIR", "output"))
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    if not input_dir.is_dir():
        raise SystemExit(f"Input directory does not exist: {input_dir}")

    pdf_paths = sorted(input_dir.glob("*.pdf"))
    if not pdf_paths:
        raise SystemExit(f"No PDF files found in {input_dir}")

    if not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit(
            "DEEPSEEK_API_KEY is missing. Add it to .env or your shell environment."
        )

    reports = []
    errors: list[dict[str, str]] = []

    for index, pdf_path in enumerate(pdf_paths, start=1):
        print(f"[{index}/{len(pdf_paths)}] {pdf_path.name}")
        try:
            pages = extract_pdf(pdf_path)
            document = format_document(pages)
            report = extract_metrics(
                document=document,
                source_file=pdf_path.name,
                model=model,
            )
            add_document_flags(report, document)
            write_audit_json(output_dir, report)
            reports.append(report)
        except Exception as exc:
            errors.append(
                {
                    "source_file": pdf_path.name,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                }
            )
            print(f"  ERROR: {type(exc).__name__}: {exc}")

    write_metrics_csv(output_dir, reports)
    write_review_queue_csv(output_dir, reports)
    write_errors_csv(output_dir, errors)
    print(f"Wrote {len(reports)} report(s) to {output_dir}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
