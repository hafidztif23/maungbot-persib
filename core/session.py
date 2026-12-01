from sqlalchemy import text
from core.db import engine
from core.fsm_repo import ENTRY_MENU

def get_session(id_account: int) -> dict:
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT s.id_fsm, n.nama_state AS current_node, s.waiting_input
                FROM fsm_session s
                LEFT JOIN fsm_node n ON n.id_fsm = s.id_fsm
                WHERE s.id_account = :a
            """),
            {"a": id_account},
        ).mappings().fetchone()

    if row is None:
        return _default_session()
    return dict(row)

def save_session(id_account: int, id_fsm: int, waiting_input: bool = False) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO fsm_session (id_account, id_fsm, waiting_input, updated_at)
                VALUES (:a, :f, :w, NOW())
                ON CONFLICT (id_account) DO UPDATE SET
                    id_fsm        = EXCLUDED.id_fsm,
                    waiting_input = EXCLUDED.waiting_input,
                    updated_at    = NOW()
            """),
            {"a": id_account, "f": id_fsm, "w": waiting_input},
        )

def reset_session(id_account: int) -> None:
    """Kembalikan sesi ke menu utama."""
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO fsm_session (id_account, id_fsm, waiting_input, updated_at)
                SELECT :a, id_fsm, FALSE, NOW() FROM fsm_node WHERE nama_state = :entry
                ON CONFLICT (id_account) DO UPDATE SET
                    id_fsm        = EXCLUDED.id_fsm,
                    waiting_input = FALSE,
                    updated_at    = NOW()
            """),
            {"a": id_account, "entry": ENTRY_MENU},
        )

def delete_session(id_account: int) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM fsm_session WHERE id_account = :a"),
            {"a": id_account},
        )

def _default_session() -> dict:
    return {"id_fsm": None, "current_node": None, "waiting_input": False}