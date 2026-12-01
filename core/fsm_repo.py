from sqlalchemy import text

ENTRY_MENU = "user_menu_utama"
ENTRY_WELCOME = "user_sambutan"


def get_node(conn, *, id_fsm: int | None = None, nama_state: str | None = None) -> dict | None:
    """Ambil satu node beserta tipenya."""
    if id_fsm is not None:
        where, value = "n.id_fsm = :v", id_fsm
    elif nama_state is not None:
        where, value = "n.nama_state = :v", nama_state
    else:
        raise ValueError("get_node membutuhkan id_fsm atau nama_state")

    row = conn.execute(
        text(f"""
            SELECT n.id_fsm, n.nama_state, t.type, n.label, n.message,
                   n.action, n.content, n.back_to
            FROM fsm_node n
            JOIN fsm_node_type t ON t.id_type = n.id_type
            WHERE {where}
        """),
        {"v": value},
    ).mappings().fetchone()

    if row is None:
        return None

    node = dict(row)
    node["params"] = {}

    # menu_state tidak memiliki params
    if node["type"] != "menu_state":
        rows = conn.execute(
            text("SELECT param_key, param_value FROM fsm_node_params WHERE id_fsm = :id"),
            {"id": node["id_fsm"]},
        ).mappings().all()
        node["params"] = {r["param_key"]: r["param_value"] for r in rows}

    return node

def get_option_target(conn, id_fsm: int, option_key: str) -> int | None:
    """Cari id_fsm tujuan untuk pilihan menu. None jika opsi tidak terdaftar."""
    row = conn.execute(
        text("""
            SELECT option_value
            FROM fsm_node_options
            WHERE id_fsm = :id AND option_key = :k
        """),
        {"id": id_fsm, "k": option_key},
    ).fetchone()
    return row[0] if row else None

def get_menu_items(conn, id_fsm: int) -> list[tuple[str, str]]:
    rows = conn.execute(
        text("""
            SELECT o.option_key, t.label
            FROM fsm_node_options o
            JOIN fsm_node t ON t.id_fsm = o.option_value
            WHERE o.id_fsm = :id
            ORDER BY (o.option_key = '0'), CAST(o.option_key AS int)
        """),
        {"id": id_fsm},
    ).all()
    return [(r[0], r[1]) for r in rows]