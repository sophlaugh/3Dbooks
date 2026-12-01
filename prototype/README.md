# 3Dbooks — Cinematic world lab (0.3)

This experimental branch is separate from the existing 0.2 reader. Open `cinematic.html` using a local static HTTP server (`python3 -m http.server 8000` from the repository root, then `http://localhost:8000/prototype/cinematic.html`). Requires a WebGL-capable browser and network access to the pinned Three.js CDN. No build step.

## Scope
- Actual 3D book geometry, individual modeled pages, lighting, shadows, orbitable camera and unfolding miniature sets.
- Three page-linked scenes: printed pages ix, x and xi. The youthful Anna-inspired stylized guide is modeled from primitive geometry and is not yet a polished custom character mesh.
- Select your own PDF to show the corresponding source page with the browser PDF viewer. No source PDF, archival photographs, or personal reader uploads are committed or transferred.
- Scene reconstructions and guide descriptions are interpretive, not authentic historical footage or quotations.

## QA before merge
- Test the page unfolding in desktop Chrome/Safari and mobile Safari/Android; check rotation and pinch zoom.
- Check the original PDF on printed ix–xi (physical PDF pages 9–11 for the specific source edition); native inline PDF behavior varies on phones.
- Test replay, pause, reset, page navigation, and fullscreen fallback.
- Verify visually that the models originate at the book surface, camera fits the miniature, and character is recognizable.

Status: source committed for review; browser runtime and visual QA pending. Do not merge or publish yet.
