from __future__ import annotations

import time
from typing import Any

from PySide6.QtCore import QThread, Signal

from .codec import compare_value, format_value, min_quantity_for_type
from .db import Database
from .modbus_service import ModbusService


class PollerThread(QThread):
    value_updated = Signal(dict)
    log_created = Signal(dict)
    status_changed = Signal(str)

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self._running = False
        self._last_poll: dict[int, float] = {}

    def stop(self) -> None:
        self._running = False

    def log(self, level: str, message: str, device_id: int | None = None) -> None:
        try:
            self.db.insert_log(level, message, device_id)
        finally:
            self.log_created.emit({"level": level, "message": message, "device_id": device_id})

    def run(self) -> None:
        self._running = True
        self.status_changed.emit("采集中")
        self.log("INFO", "采集线程已启动")
        while self._running:
            try:
                devices = self.db.list_devices(enabled_only=True)
                now = time.time()
                if not devices:
                    self.status_changed.emit("没有启用设备")
                    time.sleep(1)
                    continue
                for device in devices:
                    if not self._running:
                        break
                    did = int(device["id"])
                    interval = max(200, int(device.get("poll_interval_ms") or 1000)) / 1000
                    last = self._last_poll.get(did, 0)
                    if now - last < interval:
                        continue
                    self._last_poll[did] = now
                    self.poll_device(device)
            except Exception as exc:
                self.log("ERROR", f"采集主循环异常：{exc}")
                time.sleep(1)
            time.sleep(0.05)
        self.status_changed.emit("已停止")
        self.log("INFO", "采集线程已停止")

    def poll_device(self, device: dict[str, Any]) -> None:
        did = int(device["id"])
        dname = device.get("name", "")
        try:
            with ModbusService(device["host"], int(device["port"]), int(device["slave_id"]), float(device["timeout"])) as svc:
                if int(device.get("trigger_enabled") or 0):
                    if not self._check_trigger(svc, device):
                        return
                points = self.db.list_points(device_id=did, enabled_only=True)
                if not points:
                    self.log("WARN", f"设备 {dname} 没有启用采集点", did)
                    return
                ok_count = 0
                for p in points:
                    try:
                        raw, value = svc.read_decoded(p)
                        row = {
                            "device_id": did,
                            "point_id": p["id"],
                            "device_name": dname,
                            "point_name": p["name"],
                            "raw": raw,
                            "value": format_value(value),
                            "unit": p.get("unit", ""),
                            "quality": "OK",
                            "message": "",
                        }
                        if int(p.get("save_history") or 0):
                            self.db.insert_history(row)
                        self.value_updated.emit(row)
                        ok_count += 1
                    except Exception as exc:
                        msg = f"读取失败：设备={dname} 点位={p.get('name')} 地址={p.get('address')}，{exc}"
                        self.log("ERROR", msg, did)
                        self.db.insert_history({
                            "device_id": did,
                            "point_id": p.get("id"),
                            "device_name": dname,
                            "point_name": p.get("name"),
                            "raw": "",
                            "value": "",
                            "unit": p.get("unit", ""),
                            "quality": "ERROR",
                            "message": str(exc),
                        })
                if ok_count and int(device.get("trigger_enabled") or 0) and int(device.get("ack_enabled") or 0):
                    self._write_ack(svc, device)
        except Exception as exc:
            self.log("ERROR", f"设备连接/采集异常：{dname} {device.get('host')}:{device.get('port')}，{exc}", did)

    def _check_trigger(self, svc: ModbusService, device: dict[str, Any]) -> bool:
        trigger_point = {
            "fc": int(device.get("trigger_fc") or 3),
            "address": int(device.get("trigger_address") or 0),
            "quantity": min_quantity_for_type(device.get("trigger_data_type", "uint16")),
            "data_type": device.get("trigger_data_type", "uint16"),
            "byte_order": "big",
            "word_order": "big",
            "scale": 1,
            "offset": 0,
        }
        raw, val = svc.read_decoded(trigger_point)
        ok = compare_value(val, device.get("trigger_operator", "=="), str(device.get("trigger_value", "1")))
        if not ok:
            self.value_updated.emit({
                "device_id": device["id"],
                "point_id": None,
                "device_name": device.get("name"),
                "point_name": "触发判断",
                "raw": raw,
                "value": format_value(val),
                "unit": "",
                "quality": "WAIT",
                "message": "未满足触发条件，跳过本轮读取",
            })
        return ok

    def _write_ack(self, svc: ModbusService, device: dict[str, Any]) -> None:
        msg = svc.write_value(
            int(device.get("ack_fc") or 6),
            int(device.get("ack_address") or 0),
            str(device.get("ack_value", "0")),
            "uint16",
            "big",
            "big",
        )
        self.log("INFO", f"握手回写成功：设备={device.get('name')}，{msg}", int(device["id"]))
