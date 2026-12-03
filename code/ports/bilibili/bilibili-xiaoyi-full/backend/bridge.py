"""Private XiaoYi cloud-plugin adapter for the upstream Bilibili modules."""

import asyncio
import hashlib
import hmac
import inspect
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlsplit

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from main import BilibiliAllInOne

ACTIONS = {
    "hot_monitor": ("get_hot", "get_trending", "get_weekly", "get_rank"),
    "downloader": ("get_info", "get_formats", "download", "batch_download"),
    "watcher": ("watch", "get_stats", "track", "compare"),
    "subtitle": ("list", "download", "convert", "merge"),
    "player": ("play", "get_playurl", "get_danmaku", "get_playlist"),
    "publisher": ("upload", "draft", "schedule", "edit"),
}
ASSET_KEYS = {"file_path", "cover_path", "input_path", "input_paths"}
FORMATS = {"srt", "ass", "vtt", "txt", "json"}
PUBLIC_URL = os.environ["XIAOYI_PUBLIC_URL"].rstrip("/")
PLUGIN_KEY = os.environ["XIAOYI_PLUGIN_KEY"]
if len(PLUGIN_KEY) < 32 or urlsplit(PUBLIC_URL).scheme != "https":
    raise RuntimeError("Configure a strong plugin key and an HTTPS public URL")
ROOT = Path(os.environ.get("XIAOYI_DATA_DIR", "./data")).resolve()
INBOX = ROOT / "inbox"
JOBS = ROOT / "jobs"
INBOX.mkdir(parents=True, exist_ok=True)
JOBS.mkdir(exist_ok=True)
DATABASE = ROOT / "jobs.sqlite"
WORKERS = ThreadPoolExecutor(max_workers=4)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def db():
    return sqlite3.connect(DATABASE, timeout=2)


with db() as connection:
    connection.execute(
        "CREATE TABLE IF NOT EXISTS jobs "
        "(id TEXT PRIMARY KEY, state TEXT, payload TEXT, result TEXT)"
    )
    connection.execute("UPDATE jobs SET state='interrupted' WHERE state IN ('queued','running')")


class Request(BaseModel):
    module: str
    action: str
    params: dict = Field(default_factory=dict)


class JobRef(BaseModel):
    job_id: str


def authorize(x_xiaoyi_key: str = Header(default="")):
    if not hmac.compare_digest(x_xiaoyi_key.encode(), PLUGIN_KEY.encode()):
        raise HTTPException(401, "Invalid plugin identity")


def asset_path(name):
    if not isinstance(name, str) or not name or Path(name).name != name or ":" in name:
        raise HTTPException(422, "Use a staged asset filename")
    candidate = INBOX / name
    if candidate.is_symlink() or candidate.resolve().parent != INBOX or not candidate.is_file():
        raise HTTPException(422, "Staged asset is unavailable")
    return str(candidate)


def prepare(request):
    if request.action not in ACTIONS.get(request.module, ()):
        raise HTTPException(422, "Unsupported action")
    params = request.params.copy()
    if set(params) & {"credential", "credential_file", "sessdata", "bili_jct", "buvid3",
                      "output_path", "output_dir", "callback", "dry_run", "confirm"}:
        raise HTTPException(422, "Use plugin-managed credentials, confirmation and output storage")
    if len(json.dumps(params).encode()) > 16384:
        raise HTTPException(422, "Parameters are too large")
    modules = import_handlers()
    handler_name = "list_subtitles" if (request.module, request.action) == ("subtitle", "list") else request.action
    contract = inspect.signature(getattr(modules[request.module], handler_name))
    managed = {}
    if "output_path" in contract.parameters:
        managed["output_path"] = None
    try:
        contract.bind(None, **params, **managed)
    except TypeError as error:
        raise HTTPException(422, str(error)) from error
    for key in set(params) & ASSET_KEYS:
        value = params[key]
        if key == "input_paths":
            if not isinstance(value, list) or not value:
                raise HTTPException(422, "input_paths must list staged filenames")
            params[key] = [asset_path(name) for name in value]
        elif value is not None:
            params[key] = asset_path(value)
    for key in ("format", "output_format"):
        valid = {"mp4", "flv", "mp3"} if request.module == "downloader" else FORMATS
        if key in params and (not isinstance(params[key], str) or params[key] not in valid):
            raise HTTPException(422, "Unsupported format")
    if request.module == "watcher" and request.action == "track":
        for key in ("interval", "duration"):
            if key in params and (type(params[key]) is not int or params[key] < 1):
                raise HTTPException(422, "Tracking interval and duration must be positive integers")
    return params


def import_handlers():
    from src.downloader import BilibiliDownloader
    from src.hot_monitor import HotMonitor
    from src.player import BilibiliPlayer
    from src.publisher import BilibiliPublisher
    from src.subtitle import SubtitleDownloader
    from src.watcher import BilibiliWatcher

    return {
        "downloader": BilibiliDownloader, "hot_monitor": HotMonitor, "player": BilibiliPlayer,
        "publisher": BilibiliPublisher, "subtitle": SubtitleDownloader, "watcher": BilibiliWatcher,
    }


def run_job(job_id):
    with db() as connection:
        row = connection.execute(
            "SELECT payload FROM jobs WHERE id=? AND state='queued'", (job_id,)
        ).fetchone()
        if row is None:
            return
        connection.execute("UPDATE jobs SET state='running' WHERE id=?", (job_id,))
    request = Request.model_validate_json(row[0])
    try:
        params = prepare(request)
        folder = JOBS / job_id
        folder.mkdir(exist_ok=True)
        if (request.module, request.action) in {
            ("downloader", "download"), ("downloader", "batch_download"),
            ("subtitle", "download"), ("subtitle", "convert"),
        }:
            params["output_dir"] = str(folder)
        if (request.module, request.action) == ("subtitle", "merge"):
            params["output_path"] = str(folder / ("merged." + params.get("output_format", "srt")))
        if request.module == "publisher":
            params.update(dry_run=False, confirm=True)

        result = asyncio.run(
            BilibiliAllInOne(persist=False).execute(request.module, request.action, **params)
        )
        state = "failed" if result.get("success") is False else "completed"
        result = json.dumps(result, ensure_ascii=False).replace(
            json.dumps(str(folder), ensure_ascii=False)[1:-1], "."
        )
    except Exception as error:
        logging.warning("Job %s failed (%s)", job_id, type(error).__name__)
        state = "failed"
        result = json.dumps({"success": False, "message": "Backend execution failed"})
    with db() as connection:
        connection.execute("UPDATE jobs SET state=?, result=? WHERE id=?", (state, result, job_id))


@app.post("/jobs", dependencies=[Depends(authorize)])
def start(request: Request):
    prepare(request)
    job_id = secrets.token_hex(16)
    state = "awaiting_confirmation" if request.module == "publisher" else "queued"
    with db() as connection:
        connection.execute(
            "INSERT INTO jobs VALUES (?, ?, ?, NULL)", (job_id, state, request.model_dump_json())
        )
    if state == "queued":
        WORKERS.submit(run_job, job_id)
    return {"job_id": job_id, "state": state,
            "preview": request.model_dump() if state != "queued" else None}


@app.post("/confirm", dependencies=[Depends(authorize)])
def confirm(request: JobRef):
    with db() as connection:
        changed = connection.execute(
            "UPDATE jobs SET state='queued' WHERE id=? AND state='awaiting_confirmation'",
            (request.job_id,),
        ).rowcount
    if changed:
        WORKERS.submit(run_job, request.job_id)
    return status(request)


def signature(job_id, filename, expiry):
    message = json.dumps([job_id, filename, expiry]).encode()
    return hmac.new(PLUGIN_KEY.encode(), message, hashlib.sha256).hexdigest()


@app.post("/status", dependencies=[Depends(authorize)])
def status(request: JobRef):
    with db() as connection:
        row = connection.execute(
            "SELECT state, result FROM jobs WHERE id=?", (request.job_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown job")
    state, result = row
    files = []
    if state == "completed":
        expiry = int(time.time()) + 900
        for path in sorted((JOBS / request.job_id).iterdir()):
            if path.is_file() and not path.is_symlink() and path.suffix != ".tmp":
                token = signature(request.job_id, path.name, expiry)
                files.append({
                    "name": path.name,
                    "url": f"{PUBLIC_URL}/files/{request.job_id}/{quote(path.name)}"
                           f"?expires={expiry}&token={token}",
                })
    return {"job_id": request.job_id, "state": state, "result": json.loads(result) if result else None,
            "files": files}


@app.get("/files/{job_id}/{filename}")
def download(job_id: str, filename: str, expires: int, token: str):
    if (not re.fullmatch(r"[a-f0-9]{32}", job_id)
            or Path(filename).name != filename or ":" in filename
            or expires < time.time()
            or not hmac.compare_digest(token.encode(), signature(job_id, filename, expires).encode())):
        raise HTTPException(404)
    folder = JOBS / job_id
    path = folder / filename
    if not path.is_file() or path.is_symlink() or path.resolve().parent != folder:
        raise HTTPException(404)
    return FileResponse(path, filename=filename, headers={"Cache-Control": "private, no-store"})
