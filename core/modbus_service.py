from __future__ import annotations

from typing import Any

from pymodbus.client import ModbusTcpClient

from .codec import decode_value, encode_registers, parse_bool_list, min_quantity_for_type


class ModbusService:
    def __init__(self, host: str, port: int = 502, slave_id: int = 1, timeout: float = 3) -> None:
        self.host = host
        self.port = int(port)
        self.slave_id = int(slave_id)
        self.timeout = float(timeout)
        self.client: ModbusTcpClient | None = None

    def __enter__(self) -> "ModbusService":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        self.client = ModbusTcpClient(host=self.host, port=self.port, timeout=self.timeout)
        ok = self.client.connect()
        if not ok:
            raise ConnectionError(f"连接失败：{self.host}:{self.port}")

    def close(self) -> None:
        if self.client:
            self.client.close()
            self.client = None

    def _ensure(self) -> ModbusTcpClient:
        if not self.client:
            raise RuntimeError("Modbus 客户端未连接")
        return self.client

    @staticmethod
    def _check_response(resp: Any) -> Any:
        if resp is None:
            raise RuntimeError("设备无响应")
        if hasattr(resp, "isError") and resp.isError():
            raise RuntimeError(f"Modbus 异常响应：{resp}")
        return resp

    def read_raw(self, fc: int, address: int, quantity: int) -> list[int] | list[bool]:
        client = self._ensure()
        fc = int(fc)
        address = int(address)
        quantity = max(1, int(quantity))
        if fc == 1:
            resp = client.read_coils(address=address, count=quantity, slave=self.slave_id)
            self._check_response(resp)
            return list(resp.bits[:quantity])
        if fc == 2:
            resp = client.read_discrete_inputs(address=address, count=quantity, slave=self.slave_id)
            self._check_response(resp)
            return list(resp.bits[:quantity])
        if fc == 3:
            resp = client.read_holding_registers(address=address, count=quantity, slave=self.slave_id)
            self._check_response(resp)
            return list(resp.registers[:quantity])
        if fc == 4:
            resp = client.read_input_registers(address=address, count=quantity, slave=self.slave_id)
            self._check_response(resp)
            return list(resp.registers[:quantity])
        raise ValueError(f"不支持的读取功能码：{fc}")

    def read_decoded(self, point: dict[str, Any]) -> tuple[list[int] | list[bool], Any]:
        data_type = point.get("data_type", "uint16")
        quantity = max(int(point.get("quantity") or 1), min_quantity_for_type(data_type))
        raw = self.read_raw(int(point.get("fc", 3)), int(point.get("address", 0)), quantity)
        value = decode_value(
            raw,
            data_type,
            point.get("byte_order", "big"),
            point.get("word_order", "big"),
            float(point.get("scale") or 1),
            float(point.get("offset") or 0),
        )
        return raw, value

    def write_value(self, fc: int, address: int, value: str, data_type: str = "uint16", byte_order: str = "big", word_order: str = "big") -> str:
        client = self._ensure()
        fc = int(fc)
        address = int(address)
        if fc == 5:
            val = str(value).strip().lower() in ("1", "true", "yes", "on", "开", "是")
            resp = client.write_coil(address=address, value=val, slave=self.slave_id)
            self._check_response(resp)
            return f"写单线圈成功：{address}={val}"
        if fc == 6:
            regs = encode_registers(value, data_type, byte_order, word_order)
            resp = client.write_register(address=address, value=regs[0], slave=self.slave_id)
            self._check_response(resp)
            return f"写单寄存器成功：{address}={regs[0]}"
        if fc == 15:
            vals = parse_bool_list(value)
            resp = client.write_coils(address=address, values=vals, slave=self.slave_id)
            self._check_response(resp)
            return f"写多线圈成功：{address} 数量={len(vals)}"
        if fc == 16:
            regs = encode_registers(value, data_type, byte_order, word_order)
            resp = client.write_registers(address=address, values=regs, slave=self.slave_id)
            self._check_response(resp)
            return f"写多寄存器成功：{address} 数量={len(regs)}"
        raise ValueError(f"不支持的写入功能码：{fc}")
