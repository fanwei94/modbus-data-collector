from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

APP_NAME = "ModbusDataHub"


def app_data_dir() -> Path:
    base = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


class Database:
    """Small SQLite wrapper. Each method opens its own connection so it can be used safely from UI and polling thread."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else app_data_dir() / "modbus_datahub.sqlite3"
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    host TEXT NOT NULL,
                    port INTEGER NOT NULL DEFAULT 502,
                    slave_id INTEGER NOT NULL DEFAULT 1,
                    timeout REAL NOT NULL DEFAULT 3,
                    poll_interval_ms INTEGER NOT NULL DEFAULT 1000,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    trigger_enabled INTEGER NOT NULL DEFAULT 0,
                    trigger_fc INTEGER NOT NULL DEFAULT 3,
                    trigger_address INTEGER NOT NULL DEFAULT 0,
                    trigger_data_type TEXT NOT NULL DEFAULT 'uint16',
                    trigger_operator TEXT NOT NULL DEFAULT '==',
                    trigger_value TEXT NOT NULL DEFAULT '1',
                    ack_enabled INTEGER NOT NULL DEFAULT 0,
                    ack_fc INTEGER NOT NULL DEFAULT 6,
                    ack_address INTEGER NOT NULL DEFAULT 0,
                    ack_value TEXT NOT NULL DEFAULT '0',
                    remark TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS points (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    fc INTEGER NOT NULL DEFAULT 3,
                    address INTEGER NOT NULL DEFAULT 0,
                    quantity INTEGER NOT NULL DEFAULT 1,
                    data_type TEXT NOT NULL DEFAULT 'uint16',
                    byte_order TEXT NOT NULL DEFAULT 'big',
                    word_order TEXT NOT NULL DEFAULT 'big',
                    scale REAL NOT NULL DEFAULT 1,
                    offset REAL NOT NULL DEFAULT 0,
                    unit TEXT DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    save_history INTEGER NOT NULL DEFAULT 1,
                    remark TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(device_id) REFERENCES devices(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    device_id INTEGER,
                    point_id INTEGER,
                    device_name TEXT,
                    point_name TEXT,
                    raw TEXT,
                    value TEXT,
                    unit TEXT,
                    quality TEXT,
                    message TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_history_ts ON history(ts);
                CREATE INDEX IF NOT EXISTS idx_history_point ON history(point_id, ts);

                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    level TEXT NOT NULL,
                    device_id INTEGER,
                    message TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_logs_ts ON logs(ts);

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            self._seed(conn)

    def _seed(self, conn: sqlite3.Connection) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        exists = conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
        if exists == 0:
            cur = conn.execute(
                """
                INSERT INTO devices(name, host, port, slave_id, timeout, poll_interval_ms, enabled, remark, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("示例设备-请修改IP", "127.0.0.1", 502, 1, 3, 1000, 0, "默认禁用，作为配置示例", now, now),
            )
            device_id = cur.lastrowid
            conn.execute(
                """
                INSERT INTO points(device_id, name, fc, address, quantity, data_type, unit, remark, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (device_id, "示例-保持寄存器0", 3, 0, 1, "uint16", "", "读取保持寄存器 40001 对应地址通常填 0，具体看设备说明书", now, now),
            )
        defaults = {
            "contact_wechat": "请在设置中填写微信",
            "contact_email": "fw928723009@qq.com",
            "product_name": "Modbus DataHub 免费版",
        }
        for k, v in defaults.items():
            conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (k, v))

    @staticmethod
    def now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def list_devices(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        sql = "SELECT * FROM devices"
        params: list[Any] = []
        if enabled_only:
            sql += " WHERE enabled=1"
        sql += " ORDER BY id DESC"
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def get_device(self, device_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM devices WHERE id=?", (device_id,)).fetchone()
            return dict(row) if row else None

    def upsert_device(self, data: dict[str, Any], device_id: int | None = None) -> int:
        now = self.now()
        cols = [
            "name", "host", "port", "slave_id", "timeout", "poll_interval_ms", "enabled",
            "trigger_enabled", "trigger_fc", "trigger_address", "trigger_data_type", "trigger_operator", "trigger_value",
            "ack_enabled", "ack_fc", "ack_address", "ack_value", "remark"
        ]
        values = [data.get(c) for c in cols]
        with self.connect() as conn:
            if device_id:
                sets = ", ".join([f"{c}=?" for c in cols])
                conn.execute(f"UPDATE devices SET {sets}, updated_at=? WHERE id=?", values + [now, device_id])
                return device_id
            cur = conn.execute(
                f"INSERT INTO devices({', '.join(cols)}, created_at, updated_at) VALUES ({', '.join(['?'] * len(cols))}, ?, ?)",
                values + [now, now],
            )
            return int(cur.lastrowid)

    def delete_device(self, device_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM devices WHERE id=?", (device_id,))

    def list_points(self, device_id: int | None = None, enabled_only: bool = False) -> list[dict[str, Any]]:
        sql = "SELECT p.*, d.name AS device_name FROM points p LEFT JOIN devices d ON d.id=p.device_id WHERE 1=1"
        params: list[Any] = []
        if device_id:
            sql += " AND p.device_id=?"
            params.append(device_id)
        if enabled_only:
            sql += " AND p.enabled=1"
        sql += " ORDER BY p.device_id, p.address, p.id"
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def get_point(self, point_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM points WHERE id=?", (point_id,)).fetchone()
            return dict(row) if row else None

    def upsert_point(self, data: dict[str, Any], point_id: int | None = None) -> int:
        now = self.now()
        cols = [
            "device_id", "name", "fc", "address", "quantity", "data_type", "byte_order", "word_order",
            "scale", "offset", "unit", "enabled", "save_history", "remark"
        ]
        values = [data.get(c) for c in cols]
        with self.connect() as conn:
            if point_id:
                sets = ", ".join([f"{c}=?" for c in cols])
                conn.execute(f"UPDATE points SET {sets}, updated_at=? WHERE id=?", values + [now, point_id])
                return point_id
            cur = conn.execute(
                f"INSERT INTO points({', '.join(cols)}, created_at, updated_at) VALUES ({', '.join(['?'] * len(cols))}, ?, ?)",
                values + [now, now],
            )
            return int(cur.lastrowid)

    def delete_point(self, point_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM points WHERE id=?", (point_id,))

    def insert_history(self, row: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO history(ts, device_id, point_id, device_name, point_name, raw, value, unit, quality, message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row.get("ts") or self.now(), row.get("device_id"), row.get("point_id"), row.get("device_name"),
                    row.get("point_name"), json.dumps(row.get("raw"), ensure_ascii=False), str(row.get("value", "")),
                    row.get("unit", ""), row.get("quality", "OK"), row.get("message", ""),
                ),
            )

    def query_history(self, start: str, end: str, keyword: str = "", limit: int = 5000) -> list[dict[str, Any]]:
        sql = "SELECT * FROM history WHERE ts BETWEEN ? AND ?"
        params: list[Any] = [start, end]
        if keyword.strip():
            sql += " AND (device_name LIKE ? OR point_name LIKE ? OR value LIKE ? OR message LIKE ?)"
            kw = f"%{keyword.strip()}%"
            params += [kw, kw, kw, kw]
        sql += " ORDER BY ts DESC LIMIT ?"
        params.append(limit)
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def insert_log(self, level: str, message: str, device_id: int | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO logs(ts, level, device_id, message) VALUES (?, ?, ?, ?)",
                (self.now(), level, device_id, message),
            )

    def list_logs(self, limit: int = 1000) -> list[dict[str, Any]]:
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM logs ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()]

    def get_setting(self, key: str, default: str = "") -> str:
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row[0] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as conn:
            conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (key, value))

    def export_history_csv(self, rows: Iterable[dict[str, Any]], path: str | Path) -> None:
        import csv
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["时间", "设备", "点位", "原始值", "工程值", "单位", "质量", "消息"])
            for r in rows:
                writer.writerow([r.get("ts"), r.get("device_name"), r.get("point_name"), r.get("raw"), r.get("value"), r.get("unit"), r.get("quality"), r.get("message")])
