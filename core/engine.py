import logging

from core.db import engine as db_engine
from core.fsm_repo import (
    ENTRY_MENU,
    ENTRY_WELCOME,
    get_node,
    get_option_target,
    get_menu_items,
)
from core.session import get_session, save_session
from core.dispatcher import dispatch
from core.formatter import format_response

logger = logging.getLogger(__name__)

# ENTRY POINT
def process_input(id_account: int, user_input: str) -> str:
    user_input = user_input.strip()
    session = get_session(id_account)

    with db_engine.connect() as conn:
        node = get_node(conn, id_fsm=session["id_fsm"]) if session["id_fsm"] else None

        if node is None or node["type"] == "terminal_state":
            logger.warning("Sesi akun %s tidak valid, reset ke '%s'", id_account, ENTRY_MENU)
            entry = _get_entry(conn)
            save_session(id_account, entry["id_fsm"])
            return _render_menu(conn, entry)

        if session["waiting_input"] and node["type"] == "transitional_state":
            return _handle_waiting_input(conn, id_account, user_input, node)

        return _handle_menu_input(conn, id_account, user_input, node)

def get_initial_message(id_account: int) -> str:
    with db_engine.connect() as conn:
        welcome = get_node(conn, nama_state=ENTRY_WELCOME)
        if welcome is None:
            raise RuntimeError(f"Node '{ENTRY_WELCOME}' tidak ditemukan di database")
        return _execute_node(conn, id_account, welcome)

# HANDLER INPUT
def _handle_waiting_input(conn, id_account: int, user_input: str, node: dict) -> str:
    action = node["action"]
    slot = next(iter(node["params"]), None)

    result = dispatch(action, {slot: user_input}, id_account) if slot else None

    back = _resolve_back(conn, node)
    _transition_to(id_account, back)
    return format_response(action, result) + "\n\n" + _render_menu(conn, back)

def _handle_menu_input(conn, id_account: int, user_input: str, node: dict) -> str:
    target_id = get_option_target(conn, node["id_fsm"], user_input)

    if target_id is None:
        return (
            f"Pilihan '{user_input}' tidak tersedia. "
            f"Silakan pilih dari opsi yang ada.\n\n" + _render_menu(conn, node)
        )

    next_node = get_node(conn, id_fsm=target_id)
    if next_node is None:
        logger.error("Target node id_fsm=%s tidak ditemukan", target_id)
        return "Terjadi kesalahan sistem. Silakan coba lagi.\n\n" + _render_menu(conn, node)

    return _execute_node(conn, id_account, next_node)

# NODE EXECUTION
def _execute_node(conn, id_account: int, node: dict) -> str:
    node_type = node["type"]

    if node_type == "menu_state":
        save_session(id_account, node["id_fsm"])
        return _render_menu(conn, node)

    if node_type == "transitional_state":
        save_session(id_account, node["id_fsm"], waiting_input=True)
        return node["message"] or ""

    if node_type == "terminal_state":
        return _execute_terminal(conn, id_account, node)

    logger.error("Tipe node tidak dikenal: '%s' (id_fsm=%s)", node_type, node["id_fsm"])
    return "Terjadi kesalahan sistem."

def _execute_terminal(conn, id_account: int, node: dict) -> str:
    action = node["action"]
    params = node["params"]

    if action == "static":
        params = {"content": node["content"] or ""}

    result = dispatch(action, params, id_account)

    back = _resolve_back(conn, node)
    _transition_to(id_account, back)
    return format_response(action, result) + "\n\n" + _render_menu(conn, back)

def _transition_to(id_account: int, target_node: dict) -> None:
    save_session(
        id_account,
        target_node["id_fsm"],
        waiting_input=(target_node["type"] == "transitional_state"),
    )

# HELPER
def _get_entry(conn) -> dict:
    entry = get_node(conn, nama_state=ENTRY_MENU)
    if entry is None:
        raise RuntimeError(f"Node '{ENTRY_MENU}' tidak ditemukan di database")
    return entry


def _resolve_back(conn, node: dict) -> dict:
    """Node tujuan back_to; jika tidak valid, fallback ke menu utama."""
    back = get_node(conn, id_fsm=node["back_to"]) if node.get("back_to") else None
    if back is None:
        logger.error("back_to tidak valid pada node '%s', fallback ke menu utama", node["nama_state"])
        back = _get_entry(conn)
    return back


def _render_menu(conn, node: dict) -> str:
    if node["type"] != "menu_state":
        return node["message"] or ""

    items = get_menu_items(conn, node["id_fsm"])
    lines = [
        f"0. Kembali ke {label}" if key == "0" else f"{key}. {label}"
        for key, label in items
    ]
    return (node["message"] or "") + "\n\n" + "\n".join(lines)