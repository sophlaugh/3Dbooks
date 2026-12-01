import unittest
import fitz
from fastapi.testclient import TestClient
from engine import ingest, compile_page, validate_plan, render_page, SceneKind
from server import app

def sample_pdf(*texts):
    with fitz.open() as d:
        for t in texts:
            p=d.new_page();p.insert_textbox(fitz.Rect(65,65,520,740),t,fontsize=13)
        d.set_metadata({"title":"Original test fixture","author":"3Dbooks"})
        return d.tobytes()

class TestEngine(unittest.TestCase):
    def setUp(self):
        self.doc=sample_pdf("Historical congress\nA conference held at a university in 1995. Historical participants gathered for the congress.",
            "Engineering\nThe motor applies torque using a gear mechanism. Force and acceleration depend on the model.",
            "Ecology\nPlants and species support an ecosystem. The forest contains many organisms.",
            "")
        self.book=ingest(self.doc,"sample.pdf",ocr=False)
    def test_index(self):
        self.assertEqual(len(self.book.pages),4);self.assertEqual(self.book.title,"Original test fixture")
        self.assertEqual(self.book.pages[0].dates,["1995"])
    def test_types(self):
        self.assertEqual([compile_page(self.book,i).kind for i in range(1,5)],
                         [SceneKind.HISTORICAL,SceneKind.TECHNICAL,SceneKind.NATURAL,SceneKind.READING])
    def test_evidence(self):
        plan=compile_page(self.book,1)
        self.assertTrue(plan.evidence_ids)
        with self.assertRaises(ValueError):validate_plan(plan.model_copy(update={"evidence_ids":["fake"]}),self.book.pages[0])
        with self.assertRaises(ValueError):validate_plan(plan.model_copy(update={"asset_keys":["shell_script"]}),self.book.pages[0])
    def test_render(self):
        self.assertTrue(render_page(self.book,1).startswith(b"\x89PNG"))
    def test_reject(self):
        with self.assertRaises(ValueError):ingest(b"not a pdf","bad.pdf")
        with self.assertRaises(IndexError):compile_page(self.book,99)
    def test_http(self):
        with TestClient(app) as c:
            r=c.post("/api/books",files={"file":("sample.pdf",self.doc,"application/pdf")})
            self.assertEqual(r.status_code,200,r.text)
            id=r.json()["id"]
            r=c.get(f"/api/books/{id}/pages/2");self.assertEqual(r.json()["scene"]["kind"],"technical")
            self.assertEqual(c.get(f"/api/books/{id}/pages/1/image").status_code,200)
            self.assertEqual(c.get(f"/api/books/{id}/pages/99").status_code,404)
            c.delete(f"/api/books/{id}");self.assertEqual(c.get(f"/api/books/{id}").status_code,404)
if __name__=="__main__":unittest.main(verbosity=2)
