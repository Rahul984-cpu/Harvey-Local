"""Local-only Sales Desk. Start with python -m uvicorn app:app."""
import json
import os
import platform
import sqlite3
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

import psutil
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, field_validator
import engine

ROOT=Path(__file__).resolve().parent
DATABASE=Path(os.getenv("SALES_DB",str(ROOT/"sales.sqlite3")))
app=FastAPI(title="Harvey Local Sales Desk", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1","localhost","testserver"])
app.mount("/assets",StaticFiles(directory=ROOT/"static"),name="assets")

@contextmanager
def store():
    conn=sqlite3.connect(DATABASE,timeout=20)
    conn.row_factory=sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

@app.on_event("startup")
def setup():
    with store() as c:
        c.execute("CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, snapshot TEXT NOT NULL, status TEXT NOT NULL, results TEXT DEFAULT '{}', logs TEXT DEFAULT '[]', error TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP)")
        c.execute("UPDATE jobs SET status='queued',error='Application restarted. Resume this run.' WHERE status='running'")

class Campaign(BaseModel):
    company:str=Field(min_length=1,max_length=150)
    notes:str=Field(min_length=5,max_length=4500)
    product:str=Field(min_length=1,max_length=150)
    offer:str=Field(min_length=5,max_length=2200)
    prospect:str=Field(min_length=1,max_length=150)
    source:str=Field(min_length=1,max_length=500)
    evidence:str=Field(min_length=10,max_length=25000)
    reply:str=Field(min_length=1,max_length=1500)
    @field_validator("*",mode="before")
    @classmethod
    def trim(cls,value):
        return value.strip() if isinstance(value,str) else value

@app.get("/")
def home():
    return FileResponse(ROOT/"static/index.html")

@app.get("/api/system")
def system():
    memory=psutil.virtual_memory()
    gpu=""
    try:
        gpu=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total","--format=csv,noheader,nounits"],text=True,timeout=3).strip()
    except (OSError,subprocess.SubprocessError):
        pass
    recommended="qwen2.5:1.5b"
    if memory.total>=30*1024**3 or (gpu and gpu.split(",")[-1].strip().isdigit() and int(gpu.split(",")[-1])>=8000):
        recommended="qwen3:8b"
    try:
        installed=[m["name"] for m in engine.request("/api/tags")["models"]]
        status="Ready" if engine.MODEL in installed else "Install the selected local model"
    except Exception as exc:
        status="Ollama unavailable: "+str(exc)
    return dict(cpu=platform.processor(),cores=psutil.cpu_count(),ram_gib=round(memory.total/1024**3,1),
                available_gib=round(memory.available/1024**3,1),gpu=gpu or "CPU mode / no NVIDIA GPU detected",
                model=engine.MODEL,recommended=recommended,status=status,
                network_mode="Application restricted to loopback" if os.getenv("SALES_OFFLINE_GUARD")=="1" else "Local inference")

def load_job(job_id):
    with store() as c:
        row=c.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not row:
        raise HTTPException(404,"Run not found")
    item=dict(row)
    for key in ("snapshot","results","logs"):
        item[key]=json.loads(item[key])
    return item

def run(job_id):
    with engine.lock:
        with store() as c:
            if not c.execute("UPDATE jobs SET status='running',error='' WHERE id=? AND status='queued'",(job_id,)).rowcount:
                return
        job=load_job(job_id)
        try:
            for stage in engine.STAGES:
                if stage in job["results"]:
                    continue
                result,log=engine.generate(stage,job["snapshot"],job["results"])
                job["results"][stage]=result
                job["logs"].append({"stage":stage,**log})
                with store() as c:
                    c.execute("UPDATE jobs SET results=?,logs=? WHERE id=?",(json.dumps(job["results"]),json.dumps(job["logs"]),job_id))
            with store() as c:
                c.execute("UPDATE jobs SET status='complete' WHERE id=?",(job_id,))
        except Exception as exc:
            with store() as c:
                c.execute("UPDATE jobs SET status='queued',error=? WHERE id=?",(f"{type(exc).__name__}: {exc}",job_id))

@app.post("/api/jobs",status_code=202)
def create(data:Campaign,tasks:BackgroundTasks):
    with store() as c:
        job_id=c.execute("INSERT INTO jobs(snapshot,status) VALUES(?,'queued')",(data.model_dump_json(),)).lastrowid
    tasks.add_task(run,job_id)
    return {"id":job_id}

@app.get("/api/jobs/{job_id}")
def detail(job_id:int):
    return load_job(job_id)

@app.post("/api/jobs/{job_id}/retry")
def retry(job_id:int,tasks:BackgroundTasks):
    job=load_job(job_id)
    if job["status"]=="queued":
        tasks.add_task(run,job_id)
    return {"id":job_id}

@app.get("/api/jobs")
def jobs():
    with store() as c:
        rows=c.execute("""SELECT id,status,created,json_extract(snapshot,'$.company') company,
        json_extract(snapshot,'$.product') product,json_extract(snapshot,'$.prospect') prospect,
        json_extract(results,'$.Qualification.score') score FROM jobs ORDER BY score DESC,id DESC""")
        return [dict(row) for row in rows]
