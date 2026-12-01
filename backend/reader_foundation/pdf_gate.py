"""Private source-PDF acceptance gate. Does not retain or publish page content."""
import argparse
import json
import time
import fitz

def check_pdf(path, expected_pages=None):
    start = time.monotonic()
    failures, low_contrast, no_text = [], [], []
    with fitz.open(path) as doc:
        if doc.needs_pass:
            raise ValueError("Password-protected PDF; unlock with an authorized password.")
        count = len(doc)
        if not count:
            raise ValueError("PDF has no pages.")
        for i, page in enumerate(doc, 1):
            try:
                pix = page.get_pixmap(matrix=fitz.Matrix(.7, .7),
                                      colorspace=fitz.csGRAY, alpha=False)
                if not pix.width or not pix.height or not pix.samples:
                    raise ValueError("Empty raster")
                # Low contrast is a review flag, not automatic failure:
                # some books intentionally contain blank pages.
                if max(pix.samples) - min(pix.samples) < 10:
                    low_contrast.append(i)
                if not page.get_text().strip():
                    no_text.append(i)
            except Exception as exc:
                failures.append({"page": i, "error": type(exc).__name__})
    return {"pages":count, "expected_pages":expected_pages,
            "failures":failures, "low_contrast_pages": low_contrast,
            "pages_without_text":no_text, "seconds":round(time.monotonic()-start,2),
            "passed":not failures and (expected_pages is None or count == expected_pages)}

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf")
    cli.add_argument("--expected-pages", type=int)
    args=cli.parse_args()
    report=check_pdf(args.pdf, args.expected_pages)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
