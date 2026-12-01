# 3Dbooks — automated world lab (0.4)

An experimental local-first PDF-to-scene pipeline. It is separate from the curated cinematic prototype.

## Run

From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the unchanged cinematic reader (v0.3). To explicitly test the separate experimental automation lab, open http://127.0.0.1:8000/automated and select a PDF. The reader receives page plans from the Python API and places the original page image on the book surface, with a separate readable scan below. The 3D engine is loaded from a pinned CDN, requiring an internet connection; uploaded PDFs are not sent to that CDN. Select a PDF page using the jump control, orbit the world, replay the miniature unfolding, or remove the book when finished.

## Architecture

1. PyMuPDF opens and indexes the original document. Text blocks have physical page numbers, bounding boxes and evidence IDs. Existing PDF page labels and metadata are retained, where available. OCR is attempted on sparse pages; language is English and OCR dependencies are optional. Failures are explicit.
2. A deterministic director identifies candidate keywords and selects a historical, publishing, technical, natural, conceptual or reading-only template. These are generic illustrative categories, not verified scenes or scientific simulations.
3. Pydantic validates page identity, allowed asset keys, references to existing evidence, and interpretation labels before any scene is returned.
4. Three.js uses an allowlisted template to assemble page-anchored geometry. It consumes data, not generated executable code. Actual page raster is rendered on request, mapped to the left-hand page and shown as a full-size readable scan.
5. The local API exposes a book manifest and page-specific evidence, scene plans and raster images. PDF bytes and extracted text remain in process memory. DELETE discards the book from the session.

## Validation

Run `cd backend && python -m unittest -v test_engine`. Six tests cover document indexing, multiple unrelated subject types, evidence rejection, unsupported asset rejection, original page imaging, invalid PDFs, out-of-range pages, uploads, API navigation and deletion.

Private local integration test on the supplied Analecta Husserliana Vol. LII PDF: 565 pages indexed in approximately 5.75 seconds with existing text extraction (OCR disabled for timing); 565 valid page plans. Opening pages 9–14 selected historical, publishing and conceptual scene templates. This does not measure semantic accuracy or scene quality. No book PDF, extracted page content, historical photographs or user images are included in this commit.

Browser QA is pending: the JavaScript module passed syntax checking, but a launchable local browser was unavailable. Native fullscreen, mobile rotation, page texture orientation, and visual quality must be checked before release.

## Boundaries

This is a single-user localhost MVP, not a public production host. It has no authentication, persistence, external research, live LLM provider, automated custom 3D mesh generation, or multi-user isolation. PDF parsing should be isolated in a restricted worker before any public deployment; enforce resource/time limits and a per-user authorization boundary. The deterministic director does not understand scholarly claims. Generic worlds are deliberately labeled interpretive, and an unreadable page gets a reading-only scene. No book content leaves the machine during analysis.

Next: opt-in model provider behind a strict scene grammar; cross-page narrative memory; evidence-backed research and asset provenance; custom image import and generation; rigged characters and richer actual scene choreography; asynchronous jobs, cache and mobile QA.
