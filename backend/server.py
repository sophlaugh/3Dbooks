"""Run locally: python -m uvicorn server:app --host 127.0.0.1 --port 8000."""
from pathlib import Path
from threading import Lock
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from engine import MAX_BYTES, ingest, compile_page, render_page

app=FastAPI(title="3Dbooks local intelligence engine",version="0.4.0")
books={}
lock=Lock()
ROOT=Path(__file__).resolve().parent.parent
def reader_file(name: str):
    fp=ROOT/"prototype"/name
    if not fp.exists():fp=Path(__file__).resolve().parent/"prototype"/name
    if not fp.exists():return {"status":"ready","docs":"/docs"}
    return FileResponse(fp)
@app.get("/")
def index():
    return reader_file("cinematic.html")
@app.get("/automated")
def automated():
    return reader_file("automated.html")
@app.post("/api/books")
def upload(file:UploadFile=File(...)):
    try:
        data=file.file.read(MAX_BYTES+1)
        book=ingest(data,file.filename or "uploaded.pdf")
    except ValueError as e:raise HTTPException(400,str(e))
    finally:file.file.close()
    with lock:
        if len(books)>=3 and book.id not in books:raise HTTPException(409,"Remove a book before uploading another.")
        books[book.id]=book
    return book.summary()
def get_book(book_id):
    with lock:b=books.get(book_id)
    if b is None:raise HTTPException(404,"Book not available in this session.")
    return b
@app.get("/api/books/{book_id}")
def manifest(book_id:str):return get_book(book_id).summary()
@app.get("/api/books/{book_id}/pages/{number}")
def page(book_id:str,number:int):
    b=get_book(book_id)
    try:plan=compile_page(b,number)
    except IndexError:raise HTTPException(404,"Page out of range.")
    p=b.pages[number-1]
    return {"page":p.model_dump(),"scene":plan.model_dump()}
@app.get("/api/books/{book_id}/pages/{number}/image")
def image(book_id:str,number:int):
    b=get_book(book_id)
    try:data=render_page(b,number)
    except IndexError:raise HTTPException(404,"Page out of range.")
    return Response(data,media_type="image/png",headers={"Cache-Control":"no-store"})
@app.delete("/api/books/{book_id}")
def remove(book_id:str):
    with lock:books.pop(book_id,None)
    return {"removed":True}
