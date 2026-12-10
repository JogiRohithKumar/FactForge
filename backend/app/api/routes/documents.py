from app.api.access import actor, owned_case
import hashlib
import json
from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.database import get_db
from app.db.models import Investigation, SourceDocument
from app.services.documents import MAX_BYTES
from app.services.claims import extract_candidates
from app.services.parse_isolated import parse_isolated
from app.services.temporal import compare_temporal
from app.services.claim_similarity import semantic_candidates
from app.services.scraper import extract_text_from_url

router = APIRouter(prefix="/api/v1", tags=["documents"])

class TextInput(BaseModel):
    text: str = Field(min_length=1,max_length=100000)

class URLInput(BaseModel):
    url: str = Field(min_length=8,max_length=2048)

def persist(case_id, data, kind, db, source_url=None):
    if not db.get(Investigation,case_id):
        raise HTTPException(404,"Investigation not found")
    try:
        chunks = parse_isolated(data,kind)
        claims = extract_candidates(chunks)
        compare_temporal(claims)
        semantic_candidates(claims)
    except Exception:
        raise HTTPException(422,"Document could not be parsed")
    doc = SourceDocument(investigation_id=case_id,kind=kind,source_url=source_url,content_hash=hashlib.sha256(data).hexdigest(),chunks_json=json.dumps([asdict(c) for c in chunks]),claims_json=json.dumps(claims))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"id":doc.id,"claim_count":len(claims)}

@router.post("/investigations/{case_id}/documents/text",status_code=201)
def ingest_text(case_id:str,body:TextInput,db: Session = Depends(get_db), account=Depends(actor)):
    owned_case(db,case_id,account)
    return persist(case_id,body.text.encode(),"text",db)

@router.post("/investigations/{case_id}/documents/url",status_code=201)
def ingest_url(case_id:str,body:URLInput,db: Session = Depends(get_db), account=Depends(actor)):
    owned_case(db,case_id,account)
    try:
        data=extract_text_from_url(body.url).encode()
    except Exception:
        raise HTTPException(422,"URL extraction failed")
    return persist(case_id,data,"text",db,source_url=body.url)

@router.post("/investigations/{case_id}/documents/file",status_code=201)
def ingest_file(case_id:str,file:UploadFile=File(...),db: Session = Depends(get_db), account=Depends(actor)):
    owned_case(db,case_id,account)
    kind={"pdf":"pdf","docx":"docx","txt":"text"}.get((file.filename or "").rsplit(".",1)[-1].lower())
    if not kind:
        raise HTTPException(415,"Unsupported format")
    data=file.file.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        raise HTTPException(413,"Document too large")
    return persist(case_id,data,kind,db)

@router.get("/documents/{document_id}")
def read_document(document_id:str,db: Session = Depends(get_db), account=Depends(actor)):
    doc=db.get(SourceDocument,document_id)
    if not doc:
        raise HTTPException(404,"Document not found")
    owned_case(db,doc.investigation_id,account)
    return {"id":doc.id,"kind":doc.kind,"source_url":doc.source_url,"chunks":json.loads(doc.chunks_json),"claims":json.loads(doc.claims_json)}

@router.get("/investigations/{case_id}/documents")
def list_documents(case_id:str,db:Session=Depends(get_db),account=Depends(actor)):
    owned_case(db,case_id,account)
    docs=db.scalars(select(SourceDocument).where(SourceDocument.investigation_id==case_id).order_by(SourceDocument.id).limit(100)).all()
    return {"items":[{"id":d.id,"kind":d.kind,"source_url":d.source_url} for d in docs]}
