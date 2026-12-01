from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from core.db import engine
from core.dependencies import get_current_admin
from core.validator import VALID_TYPES, collect_node_errors, validate_references

router = APIRouter(
    prefix="/admin/fsm",
    tags=["FSM Admin"],
    dependencies=[Depends(get_current_admin)],
)

# ─────────────────────────────────────────
# SCHEMA
# ─────────────────────────────────────────

class NodeCreate(BaseModel):
    id: str
    type: str
    label: Optional[str] = None
    message: Optional[str] = None
    options: Optional[dict] = None
    action: Optional[str] = None
    params: Optional[dict] = None
    content: Optional[str] = None
    param_key: Optional[str] = None
    back_to: Optional[str] = None

    @field_validator("type")
    @classmethod
    def type_valid(cls, v: str) -> str:
        if v not in VALID_TYPES:
            raise ValueError(f"type harus salah satu dari: {VALID_TYPES}")
        return v

class NodeUpdate(BaseModel):
    type: Optional[str] = None
    label: Optional[str] = None
    message: Optional[str] = None
    options: Optional[dict] = None
    action: Optional[str] = None
    params: Optional[dict] = None
    content: Optional[str] = None
    param_key: Optional[str] = None
    back_to: Optional[str] = None

    @field_validator("type")
    @classmethod
    def type_valid(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_TYPES:
            raise ValueError(f"type harus salah satu dari: {VALID_TYPES}")
        return v

# ─────────────────────────────────────────
# HELPER (baca)
# ─────────────────────────────────────────

_NODE_SQL = """
    SELECT n.id_fsm, n.nama_state AS id, t.type, n.label, n.message,
           n.action, n.content, b.nama_state AS back_to
    FROM fsm_node n
    JOIN fsm_node_type t ON t.id_type = n.id_type
    LEFT JOIN fsm_node b ON b.id_fsm = n.back_to
"""

def _assemble(row: dict, options: dict, params: dict) -> dict:
    node = {k: row[k] for k in ("id", "type", "label", "message", "action", "content", "back_to")}
    node["options"] = None
    node["param_key"] = None
    node["params"] = {}

    if row["type"] == "menu_state":
        node["options"] = dict(
            sorted(options.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 10**9)
        )
    elif row["type"] == "transitional_state":
        node["param_key"] = next(iter(params), None)
    elif row["type"] == "terminal_state":
        node["params"] = params
    return node

def _fetch_nodes(conn, nama_state: Optional[str] = None) -> list[dict]:
    where = "WHERE n.nama_state = :n" if nama_state else ""
    rows = conn.execute(
        text(f"{_NODE_SQL} {where} ORDER BY n.nama_state"),
        {"n": nama_state} if nama_state else {},
    ).mappings().all()
    if not rows:
        return []

    ids = [r["id_fsm"] for r in rows]
    opt_rows = conn.execute(
        text("""
            SELECT o.id_fsm, o.option_key, t.nama_state AS target
            FROM fsm_node_options o
            JOIN fsm_node t ON t.id_fsm = o.option_value
            WHERE o.id_fsm = ANY(:ids)
        """),
        {"ids": ids},
    ).mappings().all()
    par_rows = conn.execute(
        text("SELECT id_fsm, param_key, param_value FROM fsm_node_params WHERE id_fsm = ANY(:ids)"),
        {"ids": ids},
    ).mappings().all()

    options: dict[int, dict] = {}
    params: dict[int, dict] = {}
    for r in opt_rows:
        options.setdefault(r["id_fsm"], {})[r["option_key"]] = r["target"]
    for r in par_rows:
        params.setdefault(r["id_fsm"], {})[r["param_key"]] = r["param_value"]

    return [
        _assemble(dict(r), options.get(r["id_fsm"], {}), params.get(r["id_fsm"], {}))
        for r in rows
    ]


def _id_of(conn, nama_state: str) -> Optional[int]:
    row = conn.execute(
        text("SELECT id_fsm FROM fsm_node WHERE nama_state = :n"), {"n": nama_state}
    ).fetchone()
    return row[0] if row else None


def _resolve_ids(conn, names: set) -> dict:
    names = {n for n in names if n}
    if not names:
        return {}
    rows = conn.execute(
        text("SELECT nama_state, id_fsm FROM fsm_node WHERE nama_state = ANY(:n)"),
        {"n": list(names)},
    ).all()
    return {r[0]: r[1] for r in rows}


# ─────────────────────────────────────────
# HELPER (tulis)
# ─────────────────────────────────────────

def _check(conn, payload: dict) -> None:
    errors = collect_node_errors(payload)
    if not errors:
        errors += validate_references(conn, payload)
    if errors:
        raise HTTPException(status_code=422, detail="Validasi node gagal: " + "; ".join(errors))


def _type_id(conn, node_type: str) -> int:
    row = conn.execute(
        text("SELECT id_type FROM fsm_node_type WHERE type = :t"), {"t": node_type}
    ).fetchone()
    if not row:
        raise HTTPException(status_code=422, detail=f"Tipe '{node_type}' belum terdaftar di fsm_node_type")
    return row[0]


def _node_columns(conn, payload: dict, back_to_id: Optional[int]) -> dict:
    def nz(value):
        value = (value or "").strip() if isinstance(value, str) else value
        return value or None

    return {
        "t": _type_id(conn, payload["type"]),
        "label": nz(payload.get("label")),
        "message": nz(payload.get("message")),
        "action": nz(payload.get("action")),
        "content": nz(payload.get("content")),
        "back_to": back_to_id,
    }


def _write_children(conn, id_fsm: int, payload: dict) -> None:
    """Tulis ulang options/params milik node ini sesuai tipenya."""
    conn.execute(text("DELETE FROM fsm_node_options WHERE id_fsm = :i"), {"i": id_fsm})
    conn.execute(text("DELETE FROM fsm_node_params WHERE id_fsm = :i"), {"i": id_fsm})

    node_type = payload["type"]

    if node_type == "menu_state":
        options = payload["options"]
        ids = _resolve_ids(conn, set(options.values()))
        for key, target in options.items():
            conn.execute(
                text("""
                    INSERT INTO fsm_node_options (id_fsm, option_key, option_value)
                    VALUES (:i, :k, :v)
                """),
                {"i": id_fsm, "k": str(key).strip(), "v": ids[target]},
            )

    elif node_type == "transitional_state":
        conn.execute(
            text("""
                INSERT INTO fsm_node_params (id_fsm, param_key, param_value)
                VALUES (:i, :k, NULL)
            """),
            {"i": id_fsm, "k": payload["param_key"].strip()},
        )

    elif node_type == "terminal_state":
        for key, value in (payload.get("params") or {}).items():
            conn.execute(
                text("""
                    INSERT INTO fsm_node_params (id_fsm, param_key, param_value)
                    VALUES (:i, :k, :v)
                """),
                {"i": id_fsm, "k": str(key), "v": None if value is None else str(value)},
            )


# ─────────────────────────────────────────
# GET
# ─────────────────────────────────────────

@router.get("/nodes")
def list_nodes():
    with engine.connect() as conn:
        nodes = _fetch_nodes(conn)
    return {"total": len(nodes), "nodes": nodes}


@router.get("/nodes/{node_id}")
def get_node(node_id: str):
    with engine.connect() as conn:
        found = _fetch_nodes(conn, node_id)
    if not found:
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' tidak ditemukan")
    return found[0]


# ─────────────────────────────────────────
# POST
# ─────────────────────────────────────────

@router.post("/nodes", status_code=201)
def create_node(data: NodeCreate):
    payload = data.model_dump()
    payload["id"] = payload["id"].strip()

    with engine.begin() as conn:
        _check(conn, payload)

        if _id_of(conn, payload["id"]) is not None:
            raise HTTPException(status_code=409, detail=f"Node '{payload['id']}' sudah ada")

        back_to_id = _resolve_ids(conn, {payload.get("back_to")}).get(payload.get("back_to"))
        cols = _node_columns(conn, payload, back_to_id)

        id_fsm = conn.execute(
            text("""
                INSERT INTO fsm_node
                    (id_type, nama_state, label, message, action, content, back_to,
                     created_at, updated_at)
                VALUES
                    (:t, :n, :label, :message, :action, :content, :back_to, NOW(), NOW())
                RETURNING id_fsm
            """),
            {**cols, "n": payload["id"]},
        ).scalar_one()

        _write_children(conn, id_fsm, payload)

    return {"message": f"Node '{payload['id']}' berhasil dibuat", "id": payload["id"]}


# ─────────────────────────────────────────
# PUT
# ─────────────────────────────────────────

@router.put("/nodes/{node_id}")
def update_node(node_id: str, data: NodeUpdate):
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Tidak ada field yang diupdate")

    with engine.begin() as conn:
        found = _fetch_nodes(conn, node_id)
        if not found:
            raise HTTPException(status_code=404, detail=f"Node '{node_id}' tidak ditemukan")

        # Validasi dilakukan terhadap hasil gabungan, bukan hanya field yang dikirim
        merged = {**found[0], **changes, "id": node_id}
        _check(conn, merged)

        id_fsm = _id_of(conn, node_id)
        back_to_id = _resolve_ids(conn, {merged.get("back_to")}).get(merged.get("back_to"))
        cols = _node_columns(conn, merged, back_to_id)

        conn.execute(
            text("""
                UPDATE fsm_node
                SET id_type = :t, label = :label, message = :message, action = :action,
                    content = :content, back_to = :back_to, updated_at = NOW()
                WHERE id_fsm = :i
            """),
            {**cols, "i": id_fsm},
        )
        _write_children(conn, id_fsm, merged)

    return {"message": f"Node '{node_id}' berhasil diupdate"}


# ─────────────────────────────────────────
# DELETE
# ─────────────────────────────────────────

@router.delete("/nodes/{node_id}")
def delete_node(node_id: str):
    try:
        with engine.begin() as conn:
            id_fsm = _id_of(conn, node_id)
            if id_fsm is None:
                raise HTTPException(status_code=404, detail=f"Node '{node_id}' tidak ditemukan")

            conn.execute(text("DELETE FROM fsm_node_options WHERE id_fsm = :i"), {"i": id_fsm})
            conn.execute(text("DELETE FROM fsm_node_params WHERE id_fsm = :i"), {"i": id_fsm})
            conn.execute(text("DELETE FROM fsm_node WHERE id_fsm = :i"), {"i": id_fsm})
    except DBAPIError as exc:
        message = str(exc).lower()
        if "23503" in message or "foreign key" in message:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Node '{node_id}' tidak dapat dihapus karena masih dirujuk "
                    f"oleh node lain (opsi menu atau back_to). Ubah node tersebut terlebih dahulu."
                ),
            )
        raise

    return {"message": f"Node '{node_id}' berhasil dihapus"}