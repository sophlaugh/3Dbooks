# EPUB reader foundation

Run locally only, from this directory:
```sh
python -m unittest -v test_epub_library
3DBOOKS_LIBRARY_DIR=/path/to/private/library python -m uvicorn epub_library:app --host 127.0.0.1 --port 8002
```

POST /api/library/epub (multipart file) imports original EPUB bytes by content hash. GET /api/library lists existing imports. GET /api/library/{id} returns manifest/spine, cover and TOC with reading position. GET /api/library/{id}/resource/{path} serves original supported resources with restrictive CSP. PUT /api/library/{id}/progress stores spine index and fractional offset. The library uses a private local directory and SQLite. Duplicate import does not duplicate a book.

## Verification
Three synthetic regression tests passed, including malformed archive rejection, traversal rejection, stable ordering, deduplication and reopening with progress. Two separate authorized private EPUB 3 fixtures (16 and 15 spine entries; 19 and 18 supported resources) imported; all 37 resource responses matched their original bytes. Both reopened in a newly created app instance with persisted reading positions. No manuscript, cover asset, extracted text or private source path is committed.

## Limits
This is an initial local source adapter, not a full EPUB reading system or public application. It handles the supplied reflowable EPUB 3 fixtures; EPUB 2, fixed layout, DRM, complex markup and other encodings are not validated. Fractional progress is provisional; implement stable locators during browser integration. Resource serving is not a substitute for browser sandboxing, origin isolation and accessibility testing. Readium evaluation, user-facing reader integration, full visual verification, real-device testing, library management and immersive generation remain pending.
