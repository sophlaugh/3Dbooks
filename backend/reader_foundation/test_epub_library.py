"""Synthetic fixture regression tests; optional private EPUBs via CLI."""
import io, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
from fastapi.testclient import TestClient
from epub_library import create_app, parse

def fixture():
    out=io.BytesIO()
    with ZipFile(out,"w") as z:
        z.writestr("mimetype","application/epub+zip")
        z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
        z.writestr("OEBPS/book.opf",'<package version="3.0"><metadata><title>Test book</title><creator>Test author</creator></metadata><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        for name in ("a","b"):
            z.writestr(f"OEBPS/{name}.xhtml",f'<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>{name}</h1><p>Original content</p></body></html>')
    return out.getvalue()

class EpubTests(unittest.TestCase):
    def test_persistence_and_order(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            data=fixture()
            with TestClient(create_app(tmp)) as c:
                r=c.post("/api/library/epub",files={"file":("sample.epub",data)})
                self.assertEqual(r.status_code,200,r.text)
                book=r.json(); ident=book["id"]
                self.assertEqual([s["label"] for s in book["spine"]],["a","b"])
                self.assertEqual(c.post("/api/library/epub",files={"file":("again.epub",data)}).json()["id"],ident)
                self.assertEqual(len(c.get("/api/library").json()),1)
                self.assertEqual(c.put(f"/api/library/{ident}/progress",json={"spine_index":1,"offset":0.5}).status_code,200)
                self.assertEqual(c.put(f"/api/library/{ident}/progress",json={"spine_index":2}).status_code,400)
                r=c.get(f"/api/library/{ident}/resource/OEBPS/b.xhtml")
                self.assertIn(b"Original content",r.content)
                self.assertIn("sandbox",r.headers["Content-Security-Policy"])
            with TestClient(create_app(tmp)) as c:
                self.assertEqual(c.get(f"/api/library/{ident}").json()["progress"],{"spine_index":1,"offset":0.5})
    def test_invalid(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            with TestClient(create_app(tmp)) as c:
                self.assertEqual(c.post("/api/library/epub",files={"file":("bad.epub",b"x")}).status_code,400)
    def test_invalid_traversal(self):
        out=io.BytesIO()
        with ZipFile(out,"w") as z: z.writestr("../bad","x")
        with self.assertRaises(ValueError):parse(out.getvalue())

if __name__=="__main__":unittest.main()
