"""Private localhost-only source service, separate from the curated 3D reader.

Run: 3DBOOKS_SAMPLE_PATH=/absolute/book.pdf uvicorn sample_reader:app --host 127.0.0.1
The app never embeds private PDF bytes into an HTML download or Git.
"""
import os
from pathlib import Path
from contextlib import asynccontextmanager
import fitz
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response

def create_app(source=None):
    @asynccontextmanager
    async def lifespan(app):
        raw=source or os.environ.get("3DBOOKS_SAMPLE_PATH")
        app.state.sample=None
        if raw:
            path=Path(raw).expanduser().resolve(strict=True)
            with fitz.open(path) as doc:
                if not doc.is_pdf or doc.needs_pass or len(doc)==0:
                    raise ValueError("Sample must be a complete readable PDF.")
                app.state.sample=(path, len(doc), dict(doc.metadata or {}))
        yield

    app=FastAPI(title="3Dbooks private sample source", lifespan=lifespan)
    def sample():
        if app.state.sample is None:
            raise HTTPException(503,"The host must provision the sample PDF before launch.")
        return app.state.sample

    @app.get("/api/sample")
    def manifest():
        path,count,metadata=sample()
        return {"id":"sample","format":"pdf","page_count":count,
                "title":metadata.get("title") or path.stem,
                "source_url":"/api/sample/source",
                "first_page_url":"/api/sample/pages/1/image"}

    @app.get("/api/sample/source")
    def original():
        path,_,_=sample()
        return FileResponse(path, media_type="application/pdf",
                            headers={"Cache-Control":"private, no-store"})

    @app.get("/api/sample/pages/{number}/image")
    def raster(number:int, width:int=1200):
        path,count,_=sample()
        if not 1<=number<=count:
            raise HTTPException(404,"Page out of range.")
        if not 320<=width<=2400:
            raise HTTPException(400,"Width must be between 320 and 2400 pixels.")
        with fitz.open(path) as doc:
            page=doc[number-1]
            scale=width/page.rect.width
            if page.rect.height*scale>4000:
                scale=4000/page.rect.height
            png=page.get_pixmap(matrix=fitz.Matrix(scale,scale), alpha=False).tobytes("png")
        return Response(png, media_type="image/png",
                        headers={"Cache-Control":"private, no-store"})
    return app
app=create_app()
