# Private reader foundation (engineering branch)

This is an independently testable source service, not a replacement UI, public deployment, or finished 3Dbooks reader. The existing opening experience and main branch remain unchanged.

## Run locally
From backend/reader_foundation:
```sh
python -m pip install -r requirements.txt
python -m unittest -v test_sample_reader
python pdf_gate.py /path/to/authorized/book.pdf --expected-pages 565
3DBOOKS_SAMPLE_PATH=/path/to/authorized/book.pdf python -m uvicorn sample_reader:app --host 127.0.0.1 --port 8001
```
Use /api/sample for the manifest, /api/sample/source for complete original bytes and byte-range responses, and /api/sample/pages/{number}/image?width=1200 for on-demand original raster. The source is pre-provisioned by the host, not selected repeatedly by the reader. A missing source produces an explicit 503. Keep files outside the repo; localhost only, no public bind. A public service needs authorization and isolated parsing.

## Validation on 2026-12-01
- Four unittest cases passed: pre-provisioned sample all fixture pages, original byte integrity and page bounds, HTTP ranges, count gate, missing source behavior.
- Native rendering sweep: 565/565 private sample pages, no rendering exceptions, no low-contrast flags, text extraction nonempty on all pages, 25.34 seconds. Printed page 18 / physical page 34 visually checked.
- Actual sample API manifest: 565 pages. HTTP 200 and valid PNG for physical pages 1, 9, 34, 100, 283, 565 at 1200px width; HTTP 206 partial original source.
- Browser launch failed in this environment; browser rendering/integration, responsive UI and native fullscreen are unverified. This is not an app release; do not distribute until reader UI tests pass.
- EPUB, durable import library, reader progress, audio, AI and immersive pipeline are not implemented by this module. Next integrate this service into the approved reader via a format-independent source adapter, evaluate Readium Web for EPUB, add private library persistence and actual browser tests. See the REA benchmark branch for release gates.
