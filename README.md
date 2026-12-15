# 3Dbooks

**Read the original. Enter the world. Explore the ideas.**

3Dbooks is an independent project by Dr. Sophy M. Laughing exploring how original books, textbooks and scholarly works can become immersive, interactive learning environments. The goal is to retain the source text while adding cinematic and three-dimensional companion worlds, interpretable concepts, and reader-driven exploration.

## Try the private hosted reader

[Open 3Dbooks](https://living-books-studio.sophlaugh.chatgpt.site). The hosted browser-only edition stores books and progress on your device. The local Python version is separately maintained.

## Run the application

The first integrated local reader is available on this branch. Python 3.11+ is recommended. On macOS/Linux:

```bash
git clone https://github.com/sophlaugh/3Dbooks.git
cd 3Dbooks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:8000**. The complete six-section original short story *The Observatory Notebook* is already available, no upload necessary. Add your own PDF or EPUB using the library. The source files, bookmarks and progress are saved locally under ~/.3dbooks. Do not expose the single-user server publicly.

To provision complete private books when starting the app, repeat --seed for each authorized file:

```bash
python app.py --seed "/path/to/Book One.epub" --seed "/path/to/Book Two.epub" --seed "/path/to/book.pdf"
```

Selecting the book from the library then opens it without a file picker. No private book is bundled with the public code. A separate library directory can be supplied with --library. Windows: use py -m venv .venv and .venv\Scripts\activate before installing requirements.

## Current app (0.5 integrated local development build)

- Actual personal book library: complete EPUB 3 and PDF imports, cover images, persistent storage, content-hash deduplication.
- Reader: source-preserving EPUB reading text and local images (reflowed in the reader's layout); PDF raster pages, selectable extracted text mode, font/zoom, page/chapter jump, contents, keyboard navigation.
- Persistence: saved section, approximate scroll progress, bookmarks and reopening across server restarts.
- Reading-first layout: the experimental generic scene panel is retired pending development of source-grounded illustrations. The underlying procedural experiments remain in the repository history.
- Browser read-aloud (where speech synthesis is supported), passage search, responsive portrait/landscape layout and fullscreen with fallback.
- Parchment and maroon visual identity with a focused original-source reading view.

## Architecture

Browser UI (HTML/CSS/JavaScript) → FastAPI source/reading API → PDF renderer or EPUB adapter → private file storage and SQLite. A future companion engine will consume text from the current original section. The original book remains available independently of the companion visualization.

Run `python -m unittest -v test_app` for the synthetic integration tests. The full previously supplied private sample PDF was independently rasterized in the reader-foundation work (565 pages, no exceptions). The integrated app's test loaded a complete short story, two EPUBs (31 spine sections total) and a 565-page PDF. All 37 EPUB reading sections including the story rendered as API markup, both private covers returned, six representative PDF page images returned, and all four books reopened with their stored bookmarks and positions. JavaScript syntax and all five procedural scene types' finite projected geometry also passed. Live browser/device QA remains pending.

## Product roadmap

| Workstream | Current status |
| --- | --- |
| PDF/EPUB source reading and persistent local library | Implemented and API-tested |
| Responsive reader, navigation, bookmarks, read-aloud, search | Implemented; interactive browser validation pending |
| EPUB standards conformance, fixed-layout, embedded fonts and styles, OCR | Further engineering required |
| Stable EPUB locators, accessibility and synchronized word highlighting | In development |
| Automated context-grounded AI scene direction, character continuity, custom illustrations, spoiler-safe Q&A | Planned |
| Cinematic page-emergent spatial worlds with validated simulations | Generic scene panel removed; passage-grounded generation planned |
| Native mobile apps and secure hosted multi-user application | Planned |

The established cinematic prototype and engineering research branches remain available for reference. Dependencies need a commercial-distribution licensing review (notably PyMuPDF). This local development build has no multi-user authentication or production upload sandbox; do not deploy publicly. No original private manuscripts or photographs are committed.

## Next engine research

- [Hugging Face Diffusers](https://github.com/huggingface/diffusers): candidate for passage-conditioned text-to-image and image-guided generation.
- [OpenAI Shap-E](https://github.com/openai/shap-e): experimental individual 3D asset generation, not a complete scene engine.
- [Mermaid](https://github.com/mermaid-js/mermaid): structured diagrams from explicit text definitions, for scholarly concepts.

The proposed pipeline extracts explicit source descriptions and produces a scene prompt, either an illustration, a structured diagram, or a 3D asset. It retains a passage anchor, model metadata and reviewer feedback. Generation is optional and cached. No remote processing of uploaded text without consent. ElevenLabs narration is a proposed optional service using the owner-selected voice; current read-aloud uses browser speech synthesis. Provider charges and public distribution rights must be checked before enabling an owner-funded free-to-reader service.

## License

Source code is released under the [MIT License](LICENSE). The bundled short story and other written or visual content remain © 2026 Sophy M. Laughing. Third-party dependencies keep their own licenses; PyMuPDF in particular is AGPL-3.0 or commercially licensed.
