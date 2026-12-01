import re
from sqlalchemy import text

VALID_TYPES = ("menu_state", "terminal_state", "transitional_state")

REQUIRED_FIELDS = {
    "menu_state": ["message", "options"],
    "terminal_state": ["action", "back_to"],
    "transitional_state": ["message", "action", "param_key", "back_to"],
}

MAX_LEN = 50  # sesuai VARCHAR(50) pada nama_state, param_key, param_value, option_key
_ID_PATTERN = re.compile(r"[a-z0-9_]+")


class NodeValidationError(ValueError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("Validasi node gagal:\n" + "\n".join(f"  - {e}" for e in errors))


def _filled(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (dict, list)):
        return len(value) > 0
    return True


def collect_node_errors(payload: dict) -> list[str]:
    """Validasi struktur node tanpa akses DB. Mengembalikan daftar pesan error."""
    errors: list[str] = []

    node_id = (payload.get("id") or "").strip()
    if not node_id:
        errors.append("ID state wajib diisi")
    elif len(node_id) > MAX_LEN:
        errors.append(f"ID state maksimal {MAX_LEN} karakter")
    elif not _ID_PATTERN.fullmatch(node_id):
        errors.append("ID state hanya boleh huruf kecil, angka, dan underscore")

    node_type = payload.get("type")
    if node_type not in REQUIRED_FIELDS:
        errors.append(f"Node '{node_id}' memiliki type tidak dikenal: '{node_type}'")
        return errors

    for field in REQUIRED_FIELDS[node_type]:
        if not _filled(payload.get(field)):
            errors.append(
                f"Node '{node_id}' (type: {node_type}) tidak memiliki field wajib: '{field}'"
            )

    if node_type == "menu_state":
        options = payload.get("options")
        if _filled(options):
            if not isinstance(options, dict):
                errors.append(f"Node '{node_id}': options harus berupa objek {{pilihan: target}}")
            else:
                for key, target in options.items():
                    if not str(key).strip().isdigit():
                        errors.append(
                            f"Node '{node_id}': pilihan '{key}' harus angka (dipakai untuk pengurutan menu)"
                        )
                    if len(str(key)) > MAX_LEN:
                        errors.append(f"Node '{node_id}': pilihan '{key}' terlalu panjang")
                    if not _filled(target):
                        errors.append(f"Node '{node_id}': pilihan '{key}' belum memiliki target")

    if node_type == "terminal_state":
        if payload.get("action") == "static" and not _filled(payload.get("content")):
            errors.append(f"Node '{node_id}': action 'static' wajib memiliki content")
        for key, value in (payload.get("params") or {}).items():
            if len(str(key)) > MAX_LEN or (value is not None and len(str(value)) > MAX_LEN):
                errors.append(f"Node '{node_id}': param '{key}' melebihi {MAX_LEN} karakter")

    if node_type == "transitional_state":
        if len(str(payload.get("param_key") or "")) > MAX_LEN:
            errors.append(f"Node '{node_id}': param_key melebihi {MAX_LEN} karakter")

    return errors


def validate_node(payload: dict) -> None:
    """Versi yang melempar NodeValidationError (dipakai unit test)."""
    errors = collect_node_errors(payload)
    if errors:
        raise NodeValidationError(errors)


def validate_references(conn, payload: dict) -> list[str]:
    """
    Validasi yang membutuhkan database:
      - target setiap opsi harus sudah terdefinisi dan memiliki label
      - back_to harus sudah terdefinisi
      - node yang sedang menjadi target menu tidak boleh dikosongkan labelnya
    Catatan: node target harus dibuat lebih dulu daripada node yang merujuknya.
    """
    errors: list[str] = []
    node_id = payload.get("id")
    own_label = (payload.get("label") or "").strip()

    if payload.get("type") == "menu_state" and isinstance(payload.get("options"), dict):
        targets = {t for t in payload["options"].values() if _filled(t)}
        found: dict[str, str | None] = {}
        if targets:
            rows = conn.execute(
                text("SELECT nama_state, label FROM fsm_node WHERE nama_state = ANY(:n)"),
                {"n": list(targets)},
            ).all()
            found = {r[0]: r[1] for r in rows}
        for target in sorted(targets):
            if target == node_id:
                label = own_label
            elif target in found:
                label = (found[target] or "").strip()
            else:
                errors.append(f"Target opsi '{target}' belum terdefinisi")
                continue
            if not label:
                errors.append(
                    f"Node target '{target}' belum memiliki label (wajib untuk node yang menjadi target menu)"
                )

    back_to = payload.get("back_to")
    if _filled(back_to):
        exists = conn.execute(
            text("SELECT 1 FROM fsm_node WHERE nama_state = :n"), {"n": back_to}
        ).fetchone()
        if not exists:
            errors.append(f"back_to merujuk ke node '{back_to}' yang tidak terdefinisi")

    if not own_label and node_id:
        referenced = conn.execute(
            text("""
                SELECT 1
                FROM fsm_node_options o
                JOIN fsm_node n ON n.id_fsm = o.option_value
                WHERE n.nama_state = :n
                LIMIT 1
            """),
            {"n": node_id},
        ).fetchone()
        if referenced:
            errors.append(
                f"Label node '{node_id}' tidak boleh kosong karena node ini menjadi target menu lain"
            )

    return errors