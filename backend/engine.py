"""Local, read-only PDF intelligence and validated scene planning.

This is the deterministic baseline, not a language model or autonomous researcher.
All page text stays on the local server; scenes reference evidence by ID.
"""
from __future__ import annotations
import hashlib
import re
from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Literal

import fitz
from pydantic import BaseModel, ConfigDict, Field, ValidationError

MAX_PAGES = 1200
MAX_BYTES = 50 * 1024 * 1024
MAX_CHARS_PER_PAGE = 24000
STOP = set("about above across after against also among another been before being between both could does during each either even every from further have having here into itself just like made make many might more most much must neither only other ought over same shall should since some such take than that their them then there these they this those through thus under until upon very what when where which while will with within without would your".split())
WORD = re.compile(r"\b[^\W\d_][^\W\d_'-]{3,}\b", re.UNICODE)
YEAR = re.compile(r"\b(?:1[4-9]\d\d|20\d\d)\b")
# Documentary hints, not historical claims or named-entity verification.
RULES = {
    "historical": {"congress", "conference", "meeting", "history", "historical", "university", "participants", "held", "founded", "battle", "century"},
    "publishing": {"editor", "editorial", "proofreading", "publication", "press", "manuscript", "indexing", "editing", "publisher", "bibliography"},
    "technical": {"equation", "velocity", "acceleration", "force", "mechanism", "circuit", "pressure", "voltage", "formula", "algorithm", "torque", "energy", "motor", "piston"},
    "natural": {"organism", "species", "ecosystem", "cell", "cells", "photosynthesis", "biology", "forest", "climate", "leaf", "plant", "plants", "animal", "population"},
    "conceptual": {"phenomenology", "philosophy", "consciousness", "experience", "concept", "perception", "ethics", "evidence", "inference", "knowledge", "individualization"},
}
class SceneKind(str, Enum):
    HISTORICAL = "historical"
    PUBLISHING = "publishing"
    TECHNICAL = "technical"
    NATURAL = "natural"
    CONCEPTUAL = "conceptual"
    READING = "reading"

class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    page: int
    bbox: tuple[float,float,float,float]
    text: str
    extraction: Literal["native", "ocr"]

class Page(BaseModel):
    number: int
    label: str
    heading: str
    text: str
    keywords: list[str]
    dates: list[str]
    evidence: list[Evidence]
    extraction: Literal["native","ocr","empty","failed"]
    has_figures: bool

class ScenePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    page: int = Field(ge=1)
    label: str = Field(max_length=40)
    title: str = Field(max_length=180)
    kind: SceneKind
    asset_keys: list[str] = Field(max_length=12)
    evidence_ids: list[str] = Field(max_length=8)
    keywords: list[str] = Field(max_length=8)
    guide: str = Field(max_length=1000)
    interpretation: Literal["illustrative", "reading_only"]
    director: Literal["rules", "provider"]
    camera: Literal["orbit"] = "orbit"
    transition: Literal["unfold_from_page"] = "unfold_from_page"
    research_status: Literal["not_run"] = "not_run"

ASSETS = {
    SceneKind.HISTORICAL: ["book", "guide", "courtyard", "scholars"],
    SceneKind.PUBLISHING: ["book", "guide", "desk", "books"],
    SceneKind.TECHNICAL: ["book", "guide", "abstract_machine", "gears"],
    SceneKind.NATURAL: ["book", "guide", "landscape", "trees"],
    SceneKind.CONCEPTUAL: ["book", "guide", "concept_globe"],
    SceneKind.READING: ["book"],
}
DESCRIPTIONS = {
    SceneKind.HISTORICAL: "An illustrative gathering evokes historical context. Its buildings and figures are generic, not verified reconstructions.",
    SceneKind.PUBLISHING: "A miniature editorial workspace illustrates the work of producing a publication.",
    SceneKind.TECHNICAL: "An abstract machine suggests technical inquiry. It is not a validated mechanism or simulation of the text.",
    SceneKind.NATURAL: "A miniature landscape evokes the natural world; it does not simulate biological processes.",
    SceneKind.CONCEPTUAL: "A spatial concept display invites exploration of themes; its geometry is interpretive, not an empirical model.",
    SceneKind.READING: "The original page is available. There is insufficient extracted text for an evidence-grounded scene.",
}
def keywords(text: str, n: int = 8) -> list[str]:
    words = [m.group().casefold() for m in WORD.finditer(text)]
    return [k for k,_ in Counter(w for w in words if w not in STOP).most_common(n)]

def classify(text: str) -> SceneKind:
    tokens = Counter(m.group().casefold() for m in WORD.finditer(text))
    scores = {k: sum(min(tokens[t],3) for t in terms) for k,terms in RULES.items()}
    best = max(scores, key=scores.get)
    return SceneKind(best) if scores[best] else SceneKind.CONCEPTUAL

def heading(page: fitz.Page, blocks: list[tuple]) -> str:
    # First short text block only; no inferred authorship or fabricated title.
    for b in blocks:
        line = str(b[4]).strip().splitlines()[0] if str(b[4]).strip() else ""
        if 4 <= len(line) <= 100 and not line.isdecimal():
            return line
    return f"Page {page.number + 1}"

@dataclass
class Book:
    id: str
    name: str
    pdf: bytes
    pages: list[Page]
    title: str
    author: str
    outline: list[dict]
    def summary(self):
        return {"id":self.id, "name":self.name, "title":self.title,
                "author":self.author, "page_count":len(self.pages),
                "outline":self.outline,
                "pages":[{"number":p.number,"label":p.label,"heading":p.heading,
                           "keywords":p.keywords,"extraction":p.extraction,
                           "has_figures":p.has_figures} for p in self.pages]}

def ingest(data: bytes, name: str, *, ocr: bool=True) -> Book:
    if not data or len(data)>MAX_BYTES or not data.startswith(b"%PDF-"):
        raise ValueError("Select a PDF of at most 50 MiB.")
    try:
        doc=fitz.open(stream=data,filetype="pdf")
    except Exception as e:
        raise ValueError("Unable to open PDF.") from e
    with doc:
        if doc.needs_pass: raise ValueError("Password-protected PDFs must be unlocked locally first.")
        if not 1 <= len(doc) <= MAX_PAGES: raise ValueError("PDF must have 1–1200 pages.")
        pages=[]
        for p in doc:
            extraction="native"
            try:
                blocks=[b for b in p.get_text("blocks",sort=True) if len(b)>6 and b[6]==0]
                text="\n".join(str(b[4]).strip() for b in blocks).strip()
                if len(text)<30 and ocr:
                    try:
                        tp=p.get_textpage_ocr(language="eng",dpi=150,full=True)
                        blocks=[b for b in p.get_text("blocks",textpage=tp,sort=True) if len(b)>6 and b[6]==0]
                        text="\n".join(str(b[4]).strip() for b in blocks).strip()
                        extraction="ocr"
                    except Exception:
                        extraction="failed" if not text else "native"
                if not text and extraction!="failed": extraction="empty"
            except Exception:
                text="";blocks=[];extraction="failed"
            ev=[]
            for j,b in enumerate(blocks):
                snippet=" ".join(str(b[4]).split())
                if len(snippet)>=25 and len(ev)<100:
                    ev.append(Evidence(id=f"p{p.number+1}-b{j+1}",page=p.number+1,
                        bbox=tuple(round(float(x),2) for x in b[:4]),text=snippet[:1000],
                        extraction="ocr" if extraction=="ocr" else "native"))
            pages.append(Page(number=p.number+1,label=p.get_label() or str(p.number+1),
                heading=heading(p,blocks),text=text[:MAX_CHARS_PER_PAGE],keywords=keywords(text),
                dates=sorted(set(YEAR.findall(text)))[:12],evidence=ev,extraction=extraction,
                has_figures=bool(p.get_images(full=True))))
        md=doc.metadata or {}
        outline=[{"level":int(level),"title":str(title)[:180],"page":int(number)}
                 for level,title,number in doc.get_toc() if 1<=number<=len(pages)]
    return Book(hashlib.sha256(data).hexdigest()[:32],name[:200],data,pages,
        str(md.get("title") or name)[:300],str(md.get("author") or "")[:200],outline)

def validate_plan(plan: ScenePlan, page: Page) -> ScenePlan:
    if plan.page != page.number or plan.label != page.label:
        raise ValueError("Scene points to wrong source page.")
    if plan.asset_keys != ASSETS[plan.kind]:
        raise ValueError("Scene assets must match an approved template.")
    allowed={e.id for e in page.evidence}
    if len(set(plan.evidence_ids))!=len(plan.evidence_ids) or not set(plan.evidence_ids)<=allowed:
        raise ValueError("Scene references unavailable evidence.")
    if plan.kind != SceneKind.READING and not plan.evidence_ids:
        raise ValueError("Illustrative scene requires source evidence.")
    if plan.kind==SceneKind.READING and plan.interpretation!="reading_only":
        raise ValueError("Reading-only page must be labeled as such.")
    if plan.kind!=SceneKind.READING and plan.interpretation!="illustrative":
        raise ValueError("Template output must be labeled as illustrative.")
    return plan

def compile_page(book: Book, number: int) -> ScenePlan:
    if not 1<=number<=len(book.pages): raise IndexError("page out of range")
    p=book.pages[number-1]
    kind=classify(p.text) if len(p.text)>=30 and p.evidence else SceneKind.READING
    terms=p.keywords[:6]
    # Select blocks that actually contain terms used for classification.
    ranked=sorted(p.evidence,key=lambda b:sum(t in b.text.casefold() for t in terms),reverse=True)
    refs=[e.id for e in ranked[:3]] if kind!=SceneKind.READING else []
    plan=ScenePlan(page=p.number,label=p.label,title=p.heading[:180],kind=kind,
        asset_keys=ASSETS[kind],evidence_ids=refs,keywords=p.keywords,
        guide=DESCRIPTIONS[kind],interpretation="reading_only" if kind==SceneKind.READING else "illustrative",
        director="rules")
    return validate_plan(plan,p)

def render_page(book:Book,number:int)->bytes:
    if not 1<=number<=len(book.pages):raise IndexError("page out of range")
    with fitz.open(stream=book.pdf,filetype="pdf") as doc:
        p=doc[number-1]; scale=min(2.0,1600/max(1,p.rect.width,p.rect.height))
        return p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).tobytes("png")
