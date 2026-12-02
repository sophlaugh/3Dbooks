"""Local EPUB 3 source adapter and persistent library. Private localhost only.
Run: uvicorn epub_library:app --host 127.0.0.1 --port 8002
Set 3DBOOKS_LIBRARY_DIR to a private directory outside the repository.
"""
from pathlib import Path, PurePosixPath
from contextlib import contextmanager
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile, BadZipFile
from xml.etree import ElementTree as ET
import hashlib, io, os, posixpath, sqlite3, re
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

MAX_BYTES=50*1024*1024
MAX_EXPANDED=200*1024*1024
SAFE_TYPES={"application/xhtml+xml","text/css","image/png","image/jpeg","image/gif","image/webp","font/woff","font/woff2","application/font-woff"}
CSP="default-src 'none'; img-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; base-uri 'none'; form-action 'none'; sandbox"
ID=re.compile(r'^[a-f0-9]{64}$')

def resolve(base, href):
    u=urlsplit(href)
    if u.scheme or u.netloc or u.query: raise ValueError("Unsupported external resource")
    target=posixpath.normpath(posixpath.join(posixpath.dirname(base),unquote(u.path)))
    if target.startswith(("../","/")) or target in (".","..") or "\\" in target:
        raise ValueError("Unsafe EPUB resource path")
    return target

def xml(data):
    # Initial adapter accepts UTF-8 XML only, avoiding alternate-encoding DTD bypass.
    data.decode("utf-8-sig")
    if b"\x00" in data: raise ValueError("Unsupported XML encoding")
    if re.search(br'<!\s*(DOCTYPE|ENTITY)',data,re.I):
        # Common XHTML HTML5 declaration is safe to strip, custom DTDs are not.
        data=re.sub(br'<!DOCTYPE\s+html\s*>',b'',data,flags=re.I)
        if re.search(br'<!\s*(DOCTYPE|ENTITY)',data,re.I): raise ValueError("External/custom DTD not supported")
    return ET.fromstring(data)

def parse(data):
    if not data or len(data)>MAX_BYTES: raise ValueError("Book exceeds 50 MiB limit or is empty")
    with ZipFile(io.BytesIO(data)) as z:
        entries=z.infolist()
        if len(entries)>10000 or sum(i.file_size for i in entries)>MAX_EXPANDED: raise ValueError("EPUB expanded size limit exceeded")
        names=set()
        for i in entries:
            name=i.filename
            if name in names or name.startswith("/") or ".." in PurePosixPath(name).parts or "\\" in name or i.flag_bits & 1: raise ValueError("Unsafe or encrypted archive")
            names.add(name)
        if z.read("mimetype")!=b"application/epub+zip": raise ValueError("Not an EPUB")
        if "META-INF/encryption.xml" in names: raise ValueError("Encrypted resources are not supported by this adapter")
        opf=xml(z.read("META-INF/container.xml")).find(".//{*}rootfile").attrib["full-path"]
        pkg=xml(z.read(opf))
        if pkg.attrib.get("version","").split(".")[0]!="3": raise ValueError("This adapter currently supports EPUB 3")
        items={}
        for item in pkg.findall(".//{*}manifest/{*}item"):
            a=item.attrib; href=resolve(opf,a["href"])
            if href not in names: raise ValueError("Manifest resource missing")
            if a["id"] in items: raise ValueError("Duplicate manifest identifier")
            items[a["id"]]={"path":href,"type":a["media-type"],"properties":a.get("properties","").split()}
        spine=[]
        for node in pkg.findall(".//{*}spine/{*}itemref"):
            item=items[node.attrib["idref"]]
            if item["type"]!="application/xhtml+xml": raise ValueError("Unsupported spine type")
            tree=xml(z.read(item["path"]))
            body=tree.find(".//{*}body")
            if body is None: raise ValueError("Missing chapter body")
            head=next((e for e in body.iter() if e.tag.split("}")[-1] in ("h1","h2","h3")),None)
            label="".join(head.itertext()).strip() if head is not None else Path(item["path"]).stem
            spine.append({"path":item["path"],"label":label,"linear":node.attrib.get("linear","yes")!="no"})
        if not spine: raise ValueError("Empty spine")
        def metadata(tag,default):
            node=pkg.find(f".//{{*}}metadata/{{*}}{tag}")
            return "".join(node.itertext()).strip() if node is not None else default
        cover=next((v["path"] for v in items.values() if "cover-image" in v["properties"] and v["type"] in SAFE_TYPES),None)
        nav=next((v["path"] for v in items.values() if "nav" in v["properties"]),None)
        toc=[]
        if nav:
            tree=xml(z.read(nav))
            navnode=next((e for e in tree.findall(".//{*}nav") if "toc" in e.attrib.get("{http://www.idpf.org/2007/ops}type","").split()),None)
            if navnode is not None:
                for a in navnode.findall(".//{*}a"):
                    href=a.get("href","")
                    if href and not urlsplit(href).scheme:
                        target=resolve(nav,href)
                        if target in [s["path"] for s in spine]:
                            toc.append({"label":"".join(a.itertext()).strip(),"path":target,"fragment":urlsplit(href).fragment})
        return {"title":metadata("title","Untitled"),"author":metadata("creator",""),"format":"epub","version":pkg.attrib["version"],"spine":spine,"cover":cover,"toc":toc,"resources":{v["path"]:v["type"] for v in items.values() if v["type"] in SAFE_TYPES}}

class Progress(BaseModel):
    spine_index:int
    offset:float=0

def create_app(directory=None):
    app=FastAPI(title="3Dbooks private EPUB library")
    root=Path(directory or os.environ.get("3DBOOKS_LIBRARY_DIR",str(Path.home()/".3dbooks-library")))
    @contextmanager
    def db():
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        conn=sqlite3.connect(root/"library.sqlite3")
        conn.execute("CREATE TABLE IF NOT EXISTS progress (id TEXT PRIMARY KEY, spine_index INTEGER NOT NULL, offset REAL NOT NULL)")
        try:
            with conn: yield conn
        finally: conn.close()
    def load(book_id):
        if not ID.fullmatch(book_id): raise HTTPException(404,"Book not found")
        p=root/(book_id+".epub")
        if not p.is_file(): raise HTTPException(404,"Book not found")
        data=p.read_bytes()
        return data,parse(data)
    def manifest(book_id,meta):
        with db() as conn: r=conn.execute("SELECT spine_index,offset FROM progress WHERE id=?",(book_id,)).fetchone()
        return dict(meta,id=book_id,progress={"spine_index":r[0],"offset":r[1]} if r else {"spine_index":0,"offset":0})
    @app.post("/api/library/epub")
    def import_book(file:UploadFile=File(...)):
        try:
            data=file.file.read(MAX_BYTES+1); meta=parse(data)
        except (ValueError,KeyError,AttributeError,BadZipFile,ET.ParseError) as e: raise HTTPException(400,"Invalid or unsupported EPUB: "+str(e))
        finally: file.file.close()
        book_id=hashlib.sha256(data).hexdigest()
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        path=root/(book_id+".epub")
        if not path.exists():
            import tempfile
            with tempfile.NamedTemporaryFile(dir=root,delete=False) as fp:
                fp.write(data); tmp=fp.name
            os.replace(tmp,path)
        return manifest(book_id,meta)
    @app.get("/api/library")
    def library():
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        return [manifest(p.stem,parse(p.read_bytes())) for p in sorted(root.glob("*.epub")) if ID.fullmatch(p.stem)]
    @app.get("/api/library/{book_id}")
    def book(book_id:str):
        _,meta=load(book_id);return manifest(book_id,meta)
    @app.put("/api/library/{book_id}/progress")
    def progress(book_id:str, state:Progress):
        _,meta=load(book_id)
        if not 0<=state.spine_index<len(meta["spine"]) or not 0<=state.offset<=1: raise HTTPException(400,"Invalid reading position")
        with db() as conn:
            conn.execute("INSERT OR REPLACE INTO progress VALUES (?,?,?)",(book_id,state.spine_index,state.offset))
        return state
    @app.get("/api/library/{book_id}/resource/{path:path}")
    def resource(book_id:str,path:str):
        data,meta=load(book_id); typ=meta["resources"].get(path)
        if not typ: raise HTTPException(404,"Unsupported resource")
        with ZipFile(io.BytesIO(data)) as z: content=z.read(path)
        return Response(content,media_type=typ,headers={"Content-Security-Policy":CSP,"X-Content-Type-Options":"nosniff","Cache-Control":"private, no-store"})
    return app

app=create_app()
