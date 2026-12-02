"""3Dbooks local-first reader. Never expose this single-user service on a public interface."""
import argparse, hashlib, html, io, json, os, re, sqlite3, tempfile, zipfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET
import fitz
from fastapi import FastAPI, File, HTTPException, UploadFile, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from epub_library import parse, xml, resolve, SAFE_TYPES

MAX_BYTES=50*1024*1024
ROOT=Path(__file__).parent
DEMO=[
("The observatory","At the edge of a quiet town stood a small observatory. Mara climbed its narrow stairs and opened the roof to the night sky. In the telescope she saw the moon, its craters illuminated by sunlight. The stars seemed to move slowly as Earth turned."),
("The hidden workshop","Under the observatory was a workshop filled with gears, levers and notebooks. Mara turned a handle. The big gear drove a smaller gear in the opposite direction. She counted the teeth and watched how rotation changed. Every movement had a cause."),
("The river","The next morning Mara followed the river into a forest. Water flowed around rocks and carried tiny seeds downstream. Roots held the soil. Leaves caught the sunlight. The little ecosystem depended on water, energy and the season."),
("The library","Back in town, Mara met the librarian. On the table were books from different centuries. Each writer described a different way of knowing. They compared evidence, experience and inference. Two people could look at the same event and ask different questions."),
("A model of the world","Mara returned to her notebooks. She drew the moon, gear, river and library on separate pages. Each model revealed one relationship while leaving others out. She could change the gear ratio and examine the consequences, but the model was never the whole world."),
("The next question","That evening the telescope opened again. Mara understood more than she had the day before, yet the sky was full of new questions. She closed her notebook, leaving one blank page for tomorrow. The end.")]

def demo_epub():
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        def write(name, content, **kwargs):
            z.writestr(zipfile.ZipInfo(name), content, **kwargs)
        write("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
        write("META-INF/container.xml",'<container><rootfiles><rootfile full-path="book.opf"/></rootfiles></container>')
        manifest="".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(DEMO)))
        spine="".join(f'<itemref idref="c{i}"/>' for i in range(len(DEMO)))
        write("book.opf",f'<package version="3.0"><metadata><title>The Observatory Notebook</title><creator>3Dbooks Studio</creator></metadata><manifest>{manifest}</manifest><spine>{spine}</spine></package>')
        for i,(title,text) in enumerate(DEMO):
            write(f"c{i}.xhtml",f'<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>{html.escape(title)}</h1><p>{html.escape(text)}</p></body></html>')
    return buf.getvalue()

def safe_id(i): return bool(re.fullmatch(r"[a-f0-9]{64}",i))
def pdf_meta(data):
    with fitz.open(stream=data,filetype="pdf") as doc:
        if doc.needs_pass or not len(doc): raise ValueError("PDF is encrypted or empty.")
        if len(doc)>2000: raise ValueError("PDF exceeds 2,000-page limit.")
        md=doc.metadata or {}
        labels=[p.get_label() or str(p.number+1) for p in doc]
        toc=[{"label":row[1],"index":row[2]-1} for row in doc.get_toc() if 1<=row[2]<=len(doc)]
        return {"format":"pdf","title":md.get("title") or "Untitled PDF","author":md.get("author") or "", "spine":[{"label":label} for label in labels],"toc":toc}

def describe(data):
    if not data or len(data)>MAX_BYTES: raise ValueError("File must be at most 50 MiB.")
    return pdf_meta(data) if data.startswith(b"%PDF-") else parse(data)

# Render controlled XHTML-derived markup, retaining text, headings, lists, tables, emphasis and local images.
TAGS={"p","div","section","article","blockquote","h1","h2","h3","h4","h5","h6","em","i","b","strong","span","br","hr","ul","ol","li","table","thead","tbody","tr","th","td","figure","figcaption","sup","sub","pre","code","small","dl","dt","dd"}
def chapter_markup(data,meta,index,ident):
    path=meta["spine"][index]["path"]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        tree=xml(z.read(path)); body=tree.find(".//{*}body")
        if body is None: raise ValueError("Missing EPUB body")
    def render(e):
        tag=e.tag.split("}")[-1].lower()
        if tag in {"script","style","iframe","object","embed","form","input","button","link"}: return ""
        if tag=="img":
            try: target=resolve(path,e.get("src",""))
            except ValueError:return ""
            typ=meta["resources"].get(target,"")
            if typ.startswith("image/"):
                return f'<img src="/api/books/{ident}/resource/{quote(target,safe="/")}" alt="{html.escape(e.get("alt",""),quote=True)}">'
            return ""
        inner=html.escape(e.text or "")+"".join(render(c)+html.escape(c.tail or "") for c in e)
        if tag in TAGS:
            if tag in {"br","hr"}:return f"<{tag}>"
            return f"<{tag}>{inner}</{tag}>"
        return inner
    return render(body), " ".join(body.itertext()).strip()

class Position(BaseModel):
    index:int
    scroll:float=0

def create_app(directory=None,seeds=()):
    root=Path(directory or os.environ.get("3DBOOKS_LIBRARY_DIR",str(Path.home()/".3dbooks")))
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    @contextmanager
    def db():
        c=sqlite3.connect(root/"library.db")
        c.execute("CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, metadata TEXT, position INTEGER DEFAULT 0, scroll REAL DEFAULT 0)")
        c.execute("CREATE TABLE IF NOT EXISTS bookmarks (book TEXT, position INTEGER, PRIMARY KEY(book,position))")
        try:
            with c:yield c
        finally:c.close()
    def add(data,name=None):
        ident=hashlib.sha256(data).hexdigest()
        with db() as c:
            old=c.execute("SELECT id FROM books WHERE id=?",(ident,)).fetchone()
        if old:return get(ident)
        meta=describe(data)
        if meta["title"]=="Untitled PDF" and name:meta["title"]=Path(name).stem
        path=root/(ident+"."+meta["format"])
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as t:t.write(data);tmp=t.name
        os.replace(tmp,path)
        with db() as c:c.execute("INSERT OR IGNORE INTO books (id,metadata) VALUES (?,?)",(ident,json.dumps(meta)))
        return get(ident)
    def get(ident):
        if not safe_id(ident):raise HTTPException(404,"Book not found")
        with db() as c:
            r=c.execute("SELECT metadata,position,scroll FROM books WHERE id=?",(ident,)).fetchone()
            marks=[v[0] for v in c.execute("SELECT position FROM bookmarks WHERE book=? ORDER BY position",(ident,))]
        if not r:raise HTTPException(404,"Book not found")
        m=json.loads(r[0]);m.update(id=ident,position=r[1],scroll=r[2],bookmarks=marks)
        return m
    def data(m):return (root/(m["id"]+"."+m["format"])).read_bytes()
    def check(m,i):
        if not 0<=i<len(m["spine"]):raise HTTPException(404,"Reading section not found")
    demo=add(demo_epub())
    for p in seeds:
        p=Path(p);add(p.read_bytes(),p.name)
    app=FastAPI(title="3Dbooks",version="0.5.0")
    app.mount("/assets",StaticFiles(directory=ROOT/"web"),name="assets")
    @app.get("/")
    def home():return FileResponse(ROOT/"web/index.html")
    @app.get("/api/books")
    def books():
        with db() as c:ids=[r[0] for r in c.execute("SELECT id FROM books ORDER BY rowid")]
        return [get(i) for i in ids]
    @app.post("/api/books")
    def upload(file:UploadFile=File(...)):
        try:return add(file.file.read(MAX_BYTES+1),file.filename)
        except (ValueError,KeyError,AttributeError,ET.ParseError,zipfile.BadZipFile,RuntimeError) as exc:raise HTTPException(400,"Invalid or unsupported book: "+str(exc))
        finally:file.file.close()
    @app.get("/api/books/{ident}")
    def book(ident:str):return get(ident)
    @app.get("/api/books/{ident}/sections/{i}")
    def section(ident:str,i:int):
        m=get(ident);check(m,i);raw=data(m)
        if m["format"]=="epub":
            markup,text=chapter_markup(raw,m,i,ident)
            return {"label":m["spine"][i]["label"],"html":markup,"text":text}
        with fitz.open(stream=raw,filetype="pdf") as d:
            return {"label":m["spine"][i]["label"],"text":d[i].get_text(),"image":f"/api/books/{ident}/image/{i}"}
    @app.get("/api/books/{ident}/image/{i}")
    def image(ident:str,i:int,width:int=Query(1400,ge=320,le=2400)):
        m=get(ident);check(m,i)
        if m["format"]!="pdf":raise HTTPException(400,"Not a PDF")
        with fitz.open(stream=data(m),filetype="pdf") as d:
            p=d[i];s=min(width/p.rect.width,4000/p.rect.height);png=p.get_pixmap(matrix=fitz.Matrix(s,s),alpha=False).tobytes("png")
        return Response(png,media_type="image/png")
    @app.get("/api/books/{ident}/resource/{path:path}")
    def resource(ident:str,path:str):
        m=get(ident);typ=m.get("resources",{}).get(path,"")
        if not typ.startswith("image/"):raise HTTPException(404,"Image unavailable")
        with zipfile.ZipFile(io.BytesIO(data(m))) as z:raw=z.read(path)
        return Response(raw,media_type=typ,headers={"X-Content-Type-Options":"nosniff"})
    @app.get("/api/books/{ident}/cover")
    def cover(ident:str):
        m=get(ident)
        if m["format"]=="pdf":return image(ident,0,480)
        if m.get("cover"):return resource(ident,m["cover"])
        raise HTTPException(404,"No cover image")
    @app.put("/api/books/{ident}/position")
    def position(ident:str,p:Position):
        m=get(ident);check(m,p.index)
        if not 0<=p.scroll<=1:raise HTTPException(400,"Invalid scroll position")
        with db() as c:c.execute("UPDATE books SET position=?,scroll=? WHERE id=?",(p.index,p.scroll,ident))
        return {"ok":True}
    @app.post("/api/books/{ident}/bookmark/{i}")
    def bookmark(ident:str,i:int):
        m=get(ident);check(m,i)
        with db() as c:
            if i in m["bookmarks"]:c.execute("DELETE FROM bookmarks WHERE book=? AND position=?",(ident,i))
            else:c.execute("INSERT OR IGNORE INTO bookmarks VALUES (?,?)",(ident,i))
        return {"bookmarks":get(ident)["bookmarks"]}
    @app.get("/api/sample")
    def sample():return get(demo["id"])
    return app

if __name__=="__main__":
    import uvicorn
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--library",default=None)
    cli.add_argument("--seed",action="append",default=[],help="Preload an authorized local book; repeat as needed")
    cli.add_argument("--port",type=int,default=8000)
    args=cli.parse_args()
    uvicorn.run(create_app(args.library,args.seed),host="127.0.0.1",port=args.port)
