import os
import uuid
import base64
import shutil
import time
import threading
from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
from pathlib import Path

from .jobs import JobManager

app = FastAPI(title='MagicDeck Backend')

SECRET = os.environ.get('MAGICDECK_SECRET_KEY', 'change-me')
STORAGE_DIR = os.environ.get('STORAGE_DIR', '/tmp/magicdeck_ppts')
os.makedirs(STORAGE_DIR, exist_ok=True)

jm = JobManager(storage_dir=STORAGE_DIR)

@app.get('/api/health')
def health():
    return {'status':'ok'}

class CreateJobReq(BaseModel):
    mode: str
    # for teacher: class, board, subject, chapter, slides
    data: dict

@app.post('/api/jobs/create')
async def create_job(req: CreateJobReq, request: Request):
    # basic auth by header X-Secret (optional but recommended)
    header_secret = request.headers.get('x-secret') or request.headers.get('X-Secret')
    if SECRET and header_secret != SECRET:
        raise HTTPException(status_code=403, detail='Forbidden: invalid secret')
    payload = req.data
    # validate minimal fields (frontend ensures proper form)
    job_id = jm.create_job(req.mode, payload)
    return JSONResponse({'job_id': job_id, 'status':'queued'})

@app.get('/api/jobs/status')
def job_status(job_id: str, request: Request):
    header_secret = request.headers.get('x-secret') or request.headers.get('X-Secret')
    if SECRET and header_secret != SECRET:
        raise HTTPException(status_code=403, detail='Forbidden: invalid secret')
    info = jm.get_status(job_id)
    if not info:
        raise HTTPException(status_code=404, detail='Job not found')
    return JSONResponse(info)

@app.get('/api/syllabus/chapters')
def syllabus_chapters(class_: str = None, board: str = None, subject: str = None, request: Request = None):
    header_secret = request.headers.get('x-secret') or request.headers.get('X-Secret')
    # no auth required for chapters list, but allow secret
    chapters = jm.get_chapters(class_, board, subject)
    return JSONResponse({'chapters': chapters})

@app.get('/api/files/{filename}')
def download_file(filename: str):
    path = Path(STORAGE_DIR)/filename
    if not path.exists():
        raise HTTPException(status_code=404, detail='File not found')
    return FileResponse(str(path), media_type='application/vnd.openxmlformats-officedocument.presentationml.presentation', filename=filename)