"""Browser acceptance smoke test. Uses only synthetic content and a private temp library."""
import tempfile, subprocess, sys, time, unittest, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import fitz
from app import demo_epub

class BrowserTests(unittest.TestCase):
    def test_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            with fitz.open() as d:
                for i in range(3):d.new_page().insert_text((50,50),f"PDF test page {i+1}")
                d.save(path/"sample.pdf")
            (path/"sample.epub").write_bytes(demo_epub())
            proc=subprocess.Popen([sys.executable,"app.py","--library",str(path/"library"),"--port","18762"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                url="http://127.0.0.1:18762"
                for _ in range(100):
                    try:
                        urllib.request.urlopen(url,timeout=1).close();break
                    except OSError:time.sleep(.1)
                else:self.fail("Server did not start")
                with sync_playwright() as p:
                    browser=p.chromium.launch()
                    page=browser.new_page(viewport={"width":1380,"height":900})
                    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                    page.goto(url)
                    page.locator("#openDemo").click()
                    expect(page.locator("#reading")).to_contain_text("The observatory")
                    page.locator("#next").click()
                    expect(page.locator("#reading")).to_contain_text("hidden workshop")
                    page.locator("#mark").click()
                    expect(page.locator("#mark")).to_contain_text("Bookmarked")
                    expect(page.locator(".world")).to_have_count(0)
                    page.locator("summary").click()
                    page.locator("#query").fill("gears")
                    page.locator("#search button").click()
                    expect(page.locator("#matches")).to_contain_text("gears")
                    page.locator("#libraryNav").click()
                    page.get_by_role("button",name="The Observatory Notebook",exact=False).click()
                    expect(page.locator("#reading")).to_contain_text("hidden workshop")
                    page.locator("#libraryNav").click()
                    page.locator("#file").set_input_files(str(path/"sample.pdf"))
                    expect(page.locator("#reading img")).to_be_visible()
                    page.locator("#next").click()
                    expect(page.locator("#count")).to_have_text("2 / 3")
                    page.locator("#mode").click()
                    expect(page.locator("#reading")).to_contain_text("PDF test page 2")
                    page.locator("#libraryNav").click()
                    page.locator("#file").set_input_files(str(path/"sample.epub"))
                    expect(page.locator("#reading")).to_contain_text("hidden workshop")
                    page.set_viewport_size({"width":390,"height":844})
                    expect(page.locator("#reading")).to_be_visible()
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),400)
                    page.set_viewport_size({"width":844,"height":390})
                    page.locator("#full").click()
                    expect(page.locator("#full")).to_contain_text("Exit immersive")
                    page.locator("#full").click()
                    self.assertEqual(errors,[])
                    browser.close()
            finally:proc.terminate();proc.wait(timeout=10)
if __name__=="__main__":unittest.main()
