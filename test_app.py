import tempfile, unittest, fitz
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app, demo_epub
class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(self.tmp.cleanup)
        self.root=self.tmp.name
    def test_sample(self):
        with TestClient(create_app(self.root)) as c:
            self.assertEqual(c.get("/").status_code,200)
            for p in ("app.js","scene.js","style.css"):self.assertEqual(c.get("/assets/"+p).status_code,200)
            m=c.get("/api/sample").json()
            self.assertEqual(len(m["spine"]),6)
            for i in range(6):self.assertTrue(c.get(f'/api/books/{m["id"]}/sections/{i}').json()["text"])
            self.assertEqual(c.get(f'/api/books/{m["id"]}/sections/6').status_code,404)
        with TestClient(create_app(self.root)) as c:self.assertEqual(len(c.get("/api/books").json()),1)
    def test_epub(self):
        with TestClient(create_app(self.root)) as c:
            m=c.post("/api/books",files={"file":("book.epub",demo_epub())}).json();i=m["id"]
            self.assertEqual(c.put(f"/api/books/{i}/position",json={"index":3,"scroll":.7}).status_code,200)
            self.assertEqual(c.post(f"/api/books/{i}/bookmark/3").json()["bookmarks"],[3])
        with TestClient(create_app(self.root)) as c:
            m=c.get(f"/api/books/{i}").json()
            self.assertEqual((m["position"],m["scroll"],m["bookmarks"]),(3,.7,[3]))
    def test_pdf(self):
        with fitz.open() as d:
            for i in range(3):d.new_page().insert_text((50,50),f"Test page {i}")
            raw=d.tobytes()
        with TestClient(create_app(self.root)) as c:
            r=c.post("/api/books",files={"file":("test.pdf",raw)})
            self.assertEqual(r.status_code,200,r.text);m=r.json();ident=m["id"]
            self.assertEqual(len(m["spine"]),3)
            self.assertIn("Test page 2",c.get(f"/api/books/{ident}/sections/2").json()["text"])
            self.assertTrue(c.get(f"/api/books/{ident}/image/2").content.startswith(b"\x89PNG"))
            self.assertEqual(c.post("/api/books",files={"file":("bad.epub",b"x")}).status_code,400)
if __name__=="__main__":unittest.main()
