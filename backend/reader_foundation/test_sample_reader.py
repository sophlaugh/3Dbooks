import tempfile
from pathlib import Path
import unittest
import fitz
from fastapi.testclient import TestClient
from sample_reader import create_app
from pdf_gate import check_pdf

class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"sample.pdf"
        with fitz.open() as doc:
            for n in range(3):
                page=doc.new_page()
                page.insert_text((80,80),f"Original test page {n+1}")
            doc.set_metadata({"title":"Full sample"})
            doc.save(self.path)
    def test_full_sample_without_upload(self):
        with TestClient(create_app(self.path)) as c:
            manifest=c.get("/api/sample").json()
            self.assertEqual(manifest["page_count"],3)
            self.assertEqual(c.get(manifest["source_url"]).content,self.path.read_bytes())
            for i in range(1,4):
                r=c.get(f"/api/sample/pages/{i}/image")
                self.assertEqual(r.status_code,200)
                self.assertTrue(r.content.startswith(b"\x89PNG"))
            self.assertEqual(c.get("/api/sample/pages/4/image").status_code,404)
            self.assertEqual(c.get("/api/sample/pages/1/image?width=100000").status_code,400)
    def test_range(self):
        with TestClient(create_app(self.path)) as c:
            r=c.get("/api/sample/source", headers={"Range":"bytes=0-4"})
            self.assertEqual(r.status_code,206)
            self.assertEqual(r.content,b"%PDF-")
    def test_pdf_gate(self):
        self.assertTrue(check_pdf(self.path,3)["passed"])
        self.assertFalse(check_pdf(self.path,4)["passed"])
    def test_no_sample(self):
        with TestClient(create_app()) as c:
            self.assertEqual(c.get("/api/sample").status_code,503)

if __name__=="__main__":
    unittest.main()
