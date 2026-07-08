from __future__ import annotations

import math
import struct
from typing import Any

READ_FC = {
    1: "读线圈 01",
    2: "读离散输入 02",
    3: "读保持寄存器 03",
    4: "读输入寄存器 04",
}
WRITE_FC = {
    5: "写单线圈 05",
    6: "写单寄存器 06",
    15: "写多线圈 15",
    16: "写多寄存器 16",
}
DATA_TYPES = [
    "bool", "uint16", "int16", "uint32", "int32", "float32", "uint64", "int64", "float64", "ascii", "ascii_swap"
]
OPERATORS = ["==", "!=", ">", ">=", "<", "<="]


def min_quantity_for_type(data_type: str) -> int:
    if data_type == "bool":
        return 1
    if data_type in ("uint16", "int16"):
        return 1
    if data_type in ("uint32", "int32", "float32"):
        return 2
    if data_type in ("uint64", "int64", "float64"):
        return 4
    if data_type in ("ascii", "ascii_swap"):
        return 8
    return 1


def _normalize_registers(registers: list[int], data_type: str, byte_order: str, word_order: str) -> bytes:
    # 数字类型按固定寄存器数量解析；字符串类型按用户实际读取数量解析，避免 12 个寄存器只显示前 8 个的问题。
    if data_type in ("ascii", "ascii_swap"):
        need = max(1, len(registers))
    else:
        need = min_quantity_for_type(data_type)
    regs = list(registers[:need])
    if len(regs) < need:
        regs.extend([0] * (need - len(regs)))
    if word_order == "little" and len(regs) > 1:
        regs.reverse()
    out = bytearray()
    for reg in regs:
        reg = int(reg) & 0xFFFF
        hi = (reg >> 8) & 0xFF
        lo = reg & 0xFF
        if byte_order == "little":
            out.extend([lo, hi])
        else:
            out.extend([hi, lo])
    return bytes(out)


def decode_value(raw: Any, data_type: str, byte_order: str = "big", word_order: str = "big", scale: float = 1, offset: float = 0) -> Any:
    """Decode Modbus raw bits/registers into engineering value."""
    if raw is None:
        return None
    if data_type == "bool":
        if isinstance(raw, list):
            return bool(raw[0]) if raw else False
        return bool(raw)
    registers = [int(x) for x in raw]
    b = _normalize_registers(registers, data_type, byte_order, word_order)
    value: Any
    if data_type == "uint16":
        value = int.from_bytes(b[:2], "big", signed=False)
    elif data_type == "int16":
        value = int.from_bytes(b[:2], "big", signed=True)
    elif data_type == "uint32":
        value = int.from_bytes(b[:4], "big", signed=False)
    elif data_type == "int32":
        value = int.from_bytes(b[:4], "big", signed=True)
    elif data_type == "float32":
        value = struct.unpack(">f", b[:4])[0]
    elif data_type == "uint64":
        value = int.from_bytes(b[:8], "big", signed=False)
    elif data_type == "int64":
        value = int.from_bytes(b[:8], "big", signed=True)
    elif data_type == "float64":
        value = struct.unpack(">d", b[:8])[0]
    elif data_type == "ascii":
        value = b.decode("ascii", errors="ignore").rstrip("\x00").strip()
    elif data_type == "ascii_swap":
        raw_text = b.decode("ascii", errors="ignore").rstrip("\x00").strip()
        value = "".join(raw_text[i+1] + raw_text[i] for i in range(0, len(raw_text)-1, 2))
        if len(raw_text) % 2:
            value += raw_text[-1]
    else:
        value = registers[0] if registers else None
    if isinstance(value, (int, float)) and data_type != "bool":
        eng = value * float(scale) + float(offset)
        if isinstance(value, int) and float(scale) == 1 and float(offset) == 0:
            return value
        if math.isfinite(eng):
            return round(eng, 6)
    return value


def encode_registers(value: str, data_type: str, byte_order: str = "big", word_order: str = "big") -> list[int]:
    """Encode a value into Modbus register list."""
    value = str(value).strip()
    if data_type in ("uint16", "int16"):
        num = int(float(value))
        b = int(num).to_bytes(2, "big", signed=data_type.startswith("int"))
    elif data_type in ("uint32", "int32"):
        num = int(float(value))
        b = int(num).to_bytes(4, "big", signed=data_type.startswith("int"))
    elif data_type == "float32":
        b = struct.pack(">f", float(value))
    elif data_type in ("uint64", "int64"):
        num = int(float(value))
        b = int(num).to_bytes(8, "big", signed=data_type.startswith("int"))
    elif data_type == "float64":
        b = struct.pack(">d", float(value))
    elif data_type in ("ascii", "ascii_swap"):
        raw = value.encode("ascii", errors="ignore")
        if len(raw) % 2:
            raw += b"\x00"
        b = raw
    else:
        num = int(float(value))
        b = int(num).to_bytes(2, "big", signed=False)
    regs: list[int] = []
    for i in range(0, len(b), 2):
        pair = bytearray(b[i:i+2])
        if len(pair) < 2:
            pair.append(0)
        if byte_order == "little":
            pair.reverse()
        regs.append((pair[0] << 8) + pair[1])
    if word_order == "little" and len(regs) > 1:
        regs.reverse()
    return regs


def parse_bool_list(value: str) -> list[bool]:
    parts = [x.strip() for x in str(value).replace(";", ",").split(",") if x.strip()]
    if not parts:
        return [False]
    return [p.lower() in ("1", "true", "yes", "on", "开", "是") for p in parts]


def compare_value(actual: Any, operator: str, target: str) -> bool:
    if isinstance(actual, bool):
        target_value: Any = target.lower() in ("1", "true", "yes", "on", "开", "是")
    else:
        try:
            target_value = float(target)
            actual = float(actual)
        except Exception:
            target_value = str(target)
            actual = str(actual)
    if operator == "==":
        return actual == target_value
    if operator == "!=":
        return actual != target_value
    if operator == ">":
        return actual > target_value
    if operator == ">=":
        return actual >= target_value
    if operator == "<":
        return actual < target_value
    if operator == "<=":
        return actual <= target_value
    return False


def format_value(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.6f}".rstrip("0").rstrip(".")
    return str(value)
