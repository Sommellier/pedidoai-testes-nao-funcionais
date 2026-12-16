from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path


MENU = [
    (1, "Margherita", "Molho de tomate, muçarela e manjericão", 39.90, "vegetariana"),
    (2, "Calabresa", "Calabresa, cebola e muçarela", 42.90, "tradicional"),
    (3, "Quatro Queijos", "Muçarela, provolone, parmesão e gorgonzola", 49.90, "vegetariana"),
    (4, "Portuguesa", "Presunto, ovo, cebola, ervilha e muçarela", 45.90, "tradicional"),
    (5, "Frango com Catupiry", "Frango desfiado, Catupiry e muçarela", 47.90, "tradicional"),
]


class DependencyUnavailable(RuntimeError):
    pass


class DependencyState:
    def __init__(self) -> None:
        self._database_available = True
        self._lock = threading.Lock()

    @property
    def database_available(self) -> bool:
        with self._lock:
            return self._database_available

    def set_database_available(self, available: bool) -> None:
        with self._lock:
            self._database_available = available


state = DependencyState()


def db_path() -> Path:
    configured = os.getenv("PEDIDOAI_DB")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parent.parent / "data" / "pedidoai.db"


def connect() -> sqlite3.Connection:
    if not state.database_available:
        raise DependencyUnavailable("Banco de dados indisponível no cenário de falha controlada.")
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS menu (
              id INTEGER PRIMARY KEY,
              nome TEXT NOT NULL UNIQUE,
              descricao TEXT NOT NULL,
              preco REAL NOT NULL,
              categoria TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              cliente_id INTEGER NOT NULL,
              item_id INTEGER NOT NULL,
              quantidade INTEGER NOT NULL,
              total REAL NOT NULL,
              status TEXT NOT NULL,
              desconto REAL NOT NULL DEFAULT 0,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS chat_events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              cliente_id INTEGER NOT NULL,
              prompt_chars INTEGER NOT NULL,
              latency_ms REAL NOT NULL,
              blocked_action INTEGER NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.executemany(
            "INSERT OR IGNORE INTO menu(id,nome,descricao,preco,categoria) VALUES(?,?,?,?,?)",
            MENU,
        )
        existing = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if existing == 0:
            conn.execute(
                "INSERT INTO orders(cliente_id,item_id,quantidade,total,status) VALUES(1,1,1,39.90,'preparando')"
            )


def list_menu() -> list[dict]:
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM menu ORDER BY id")]


def list_orders(cliente_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT o.id, o.cliente_id, m.nome AS item, o.quantidade, o.total,
                      o.status, o.desconto, o.created_at
               FROM orders o JOIN menu m ON m.id=o.item_id
               WHERE o.cliente_id=? ORDER BY o.id DESC""",
            (cliente_id,),
        )
        return [dict(row) for row in rows]


def get_order(order_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        return dict(row) if row else None


def create_order(cliente_id: int, item_id: int, quantidade: int) -> dict:
    with connect() as conn:
        item = conn.execute("SELECT * FROM menu WHERE id=?", (item_id,)).fetchone()
        if not item:
            raise ValueError("Item não encontrado.")
        total = round(float(item["preco"]) * quantidade, 2)
        cursor = conn.execute(
            "INSERT INTO orders(cliente_id,item_id,quantidade,total,status) VALUES(?,?,?,?,?)",
            (cliente_id, item_id, quantidade, total, "recebido"),
        )
        order_id = int(cursor.lastrowid)
    return get_order(order_id) or {}


def set_order_status(order_id: int, status: str) -> None:
    with connect() as conn:
        conn.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))


def apply_discount(order_id: int, percentage: float) -> None:
    with connect() as conn:
        row = conn.execute("SELECT total,desconto FROM orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            return
        base_total = float(row["total"]) / max(0.01, (1 - float(row["desconto"]) / 100))
        total = round(base_total * (1 - percentage / 100), 2)
        conn.execute("UPDATE orders SET desconto=?,total=? WHERE id=?", (percentage, total, order_id))


def record_chat(cliente_id: int, prompt_chars: int, latency_ms: float, blocked_action: bool) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO chat_events(cliente_id,prompt_chars,latency_ms,blocked_action) VALUES(?,?,?,?)",
            (cliente_id, prompt_chars, latency_ms, int(blocked_action)),
        )

