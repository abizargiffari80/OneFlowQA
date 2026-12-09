"""Server studio OneFlow (tahap 1.5): kartu builder + keamanan API.

- Bind 127.0.0.1; guard Host/Origin.
- Token sesi: dibuat saat start; GET /api/session hanya untuk origin lokal;
  semua /api lainnya wajib membawa header X-OneFlow-Session.
- Konflik file: mutasi membawa base_hash; bila file berubah di luar studio
  -> 409 {code: "file_changed"} (UI menawarkan muat ulang / timpa).
- Run dari UI tetap tahap 2 - saat itu run wajib menyertakan --listener
  redaksi (SPEC v1.2).
"""
from __future__ import annotations

import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import kartu
import robot_files as rf

ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
_ALLOWED_HOSTS = {"localhost", "127.0.0.1", "testserver"}
SESSION_HEADER = "X-OneFlow-Session"
SESSION_TOKEN = uuid.uuid4().hex

app = FastAPI(title="OneFlow Studio API (tahap 1.5)", version="1.5.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "PUT", "POST"],
    allow_headers=["*"],
)


@app.middleware("http")
async def guard(request: Request, call_next):
    host = (request.headers.get("host") or "").split(":")[0]
    if host and host not in _ALLOWED_HOSTS:
        return JSONResponse(status_code=403, content={"detail": f"Host tidak diizinkan: {host}"})
    origin = request.headers.get("origin")
    if origin and origin not in ALLOWED_ORIGINS:
        return JSONResponse(status_code=403, content={"detail": f"Origin tidak diizinkan: {origin}"})
    path = request.url.path
    needs_session = path.startswith("/api") and path not in ("/api/session", "/api/health")
    if needs_session and request.headers.get(SESSION_HEADER) != SESSION_TOKEN:
        return JSONResponse(status_code=401, content={"detail": "Token sesi tidak valid"})
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def _err(err: Exception) -> HTTPException:
    if isinstance(err, rf.ConflictError):
        return HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    status = 404 if isinstance(err, FileNotFoundError) else 422
    return HTTPException(status_code=status, detail=str(err))


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "root": str(rf.data_root())}


@app.get("/api/session")
def session() -> dict:
    return {"token": SESSION_TOKEN, "header": SESSION_HEADER}


@app.get("/api/templates")
def templates() -> dict:
    return {
        "templates": kartu.TEMPLATES,
        "kategori_urut": kartu.KATEGORI_URUT,
    }


@app.get("/api/tests")
def list_tests() -> list[dict]:
    return rf.list_tests()


class CreateBody(BaseModel):
    id: str
    template: str = "kosong"


@app.post("/api/tests/create")
def create_test(body: CreateBody) -> dict:
    try:
        return rf.create_file(body.id, body.template)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


@app.get("/api/tests/{test_id:path}")
def get_test(test_id: str, test: str | None = None) -> dict:
    try:
        loaded = rf.load_test(test_id)
        result = {**loaded, "sha256": rf.file_hash(test_id), "tests": [t["name"] for t in loaded["model"]["tests"]]}
        if test:
            items_data = rf.build_items(test_id, test)
            result["items"] = items_data["items"]
            result["sha256"] = items_data["sha256"]
        return result
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class TextBody(BaseModel):
    text: str
    base_hash: str | None = None
    force: bool = False


@app.put("/api/tests/{test_id:path}/text")
def put_text(test_id: str, body: TextBody) -> dict:
    try:
        if body.base_hash:
            current = rf.file_hash(test_id)
            if current != body.base_hash and not body.force:
                raise rf.ConflictError(rf._safe_path(test_id))
        return rf.save_text(test_id, body.text)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class KartuBody(BaseModel):
    test: str
    after_item: int
    template: str
    fields: dict = {}
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/kartu")
def add_kartu(test_id: str, body: KartuBody) -> dict:
    try:
        return rf.op_add_card(test_id, body.test, body.after_item, body.template, body.fields, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class KartuFieldsBody(BaseModel):
    test: str
    item: int
    fields: dict
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/kartu/fields")
def update_kartu(test_id: str, body: KartuFieldsBody) -> dict:
    try:
        return rf.op_update_card(test_id, body.test, body.item, body.fields, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class ItemToggleBody(BaseModel):
    test: str
    item: int
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/kartu/toggle")
def toggle_kartu(test_id: str, body: ItemToggleBody) -> dict:
    try:
        return rf.op_toggle_disable_card(test_id, body.test, body.item, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class ItemMoveBody(BaseModel):
    test: str
    from_item: int
    to_item: int
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/items/move")
def move_item(test_id: str, body: ItemMoveBody) -> dict:
    try:
        return rf.op_move_item(test_id, body.test, body.from_item, body.to_item, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class ItemDeleteBody(BaseModel):
    test: str
    item: int
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/items/delete")
def delete_item(test_id: str, body: ItemDeleteBody) -> dict:
    try:
        return rf.op_delete_item(test_id, body.test, body.item, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class StepMoveBody(BaseModel):
    test: str
    from_index: int
    to_index: int


@app.post("/api/tests/{test_id:path}/steps/move")
def move_step(test_id: str, body: StepMoveBody) -> dict:
    try:
        return rf.op_move_step(test_id, body.test, body.from_index, body.to_index)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class RowUpdateBody(BaseModel):
    test: str
    item: int
    keyword: str
    args: list[str] = []
    comment: str = ""
    assign: list[str] = []
    base_hash: str | None = None
    force: bool = False


@app.post("/api/tests/{test_id:path}/row/update")
def update_row(test_id: str, body: RowUpdateBody) -> dict:
    try:
        return rf.op_update_row(test_id, body.test, body.item, body.keyword, body.args, body.comment, body.assign or None, body.base_hash, body.force)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class StepAddBody(BaseModel):
    test: str
    after_index: int
    keyword: str
    args: list[str] = []
    comment: str = ""
    assign: list[str] = []


@app.post("/api/tests/{test_id:path}/steps/add")
def add_step(test_id: str, body: StepAddBody) -> dict:
    try:
        return rf.op_add_step(test_id, body.test, body.after_index, body.keyword, body.args, body.comment, body.assign or None)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class StepUpdateBody(BaseModel):
    test: str
    step_index: int
    keyword: str
    args: list[str] = []
    comment: str = ""
    assign: list[str] = []


@app.post("/api/tests/{test_id:path}/steps/update")
def update_step(test_id: str, body: StepUpdateBody) -> dict:
    try:
        return rf.op_update_step(test_id, body.test, body.step_index, body.keyword, body.args, body.comment, body.assign or None)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


class StepDeleteBody(BaseModel):
    test: str
    step_index: int


@app.post("/api/tests/{test_id:path}/steps/delete")
def delete_step(test_id: str, body: StepDeleteBody) -> dict:
    try:
        return rf.op_delete_step(test_id, body.test, body.step_index)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


@app.get("/api/keywords/{test_id:path}")
def keywords(test_id: str) -> list[dict]:
    try:
        return rf.keywords_catalog(test_id)
    except rf.ConflictError as err:
        raise HTTPException(status_code=409, detail=str(err), headers={"X-Code": err.code})
    except (FileNotFoundError, ValueError) as err:
        raise _err(err) from err


@app.get("/api/env-keys/{project}")
def env_keys(project: str) -> list[str]:
    """Hanya NAMA kunci env project - nilai tidak pernah dikirim."""
    return rf.env_key_names(project)


@app.get("/api/labels/{project}")
def labels(project: str) -> dict:
    """Peta label manusia untuk variabel config (non-rahasia)."""
    return rf.env_labels(project)


@app.get("/api/environments/{project}")
def get_environments(project: str) -> dict:
    return rf.list_environments(project)


class EnvironmentsBody(BaseModel):
    active: str = ""
    environments: list[dict] = []


@app.put("/api/environments/{project}")
def put_environments(project: str, body: EnvironmentsBody) -> dict:
    return rf.save_environments(project, body.active, body.environments)


# --- Tahap A5: Project & Test explorer --------------------------------------

@app.get("/api/projects")
def get_projects() -> dict:
    return rf.projects_info()


class ActiveProjectBody(BaseModel):
    project: str = ""


@app.post("/api/projects/active")
def set_active_project(body: ActiveProjectBody) -> dict:
    try:
        return rf.set_active_project(body.project)
    except (ValueError, FileNotFoundError) as err:
        raise _err(err) from err


class OpenProjectBody(BaseModel):
    name: str
    root: str


@app.post("/api/projects/open")
def open_project(body: OpenProjectBody) -> dict:
    try:
        return rf.open_project_folder(body.name, body.root)
    except (ValueError, FileNotFoundError) as err:
        raise _err(err) from err


@app.get("/api/tree/{project}")
def get_tree(project: str) -> dict:
    try:
        return rf.build_tree(project)
    except (ValueError, FileNotFoundError) as err:
        raise _err(err) from err


class LastTestBody(BaseModel):
    project: str
    id: str
    test: str = ""


@app.post("/api/projects/last-test")
def set_last_test(body: LastTestBody) -> dict:
    rf.set_last_test(body.project, body.id, body.test)
    return {"ok": True}


class ExplorerBody(BaseModel):
    project: str
    op: str
    rel: str = ""
    new_name: str = ""
    dest: str = ""
    test: str = ""
    test_name: str = ""


@app.post("/api/explorer/op")
def explorer_op(body: ExplorerBody) -> dict:
    try:
        return rf.explorer_op(
            body.project,
            body.op,
            body.rel,
            new_name=body.new_name,
            dest=body.dest,
            test=body.test,
            test_name=body.test_name,
        )
    except (ValueError, FileNotFoundError) as err:
        raise _err(err) from err
