"""
测试读取模拟设备，使用 pymodbus 3.x 写法。
运行前先启动：python tools/modbus_device_simulator.py
"""
from __future__ import annotations

import struct
from pymodbus.client import ModbusTcpClient


def swap_adjacent_chars_from_regs(registers: list[int], num: int) -> str:
    # 对应软件里的 ascii_swap + big/little 逻辑
    regs = list(registers)
    regs.reverse()
    raw = bytearray()
    for reg in regs:
        raw.extend([(reg >> 8) & 0xFF, reg & 0xFF])
    s = raw[:num].decode("ascii", errors="ignore").strip("\x00")
    return "".join([s[i+1] + s[i] for i in range(0, len(s)-1, 2)]) + (s[-1] if len(s) % 2 else "")


def jiema_float(registers: list[int]) -> float:
    f_bytes = bytearray(4)
    f_bytes[0] = registers[0] & 0xFF
    f_bytes[1] = (registers[0] >> 8) & 0xFF
    f_bytes[2] = registers[1] & 0xFF
    f_bytes[3] = (registers[1] >> 8) & 0xFF
    return round(struct.unpack("<f", bytes(f_bytes))[0], 2)


def main() -> None:
    client = ModbusTcpClient("127.0.0.1", port=1502, timeout=3)
    if not client.connect():
        raise RuntimeError("连接模拟设备失败，请先启动 modbus_device_simulator.py")
    try:
        trigger = client.read_holding_registers(address=17020, count=1, slave=1).registers[0]
        print("触发位:", trigger)
        if trigger == 1:
            cell_regs = client.read_holding_registers(address=7500, count=12, slave=1).registers
            container_regs = client.read_holding_registers(address=8000, count=6, slave=1).registers
            print("电芯码:", swap_adjacent_chars_from_regs(cell_regs, 24))
            print("箱号:", swap_adjacent_chars_from_regs(container_regs, 12)[:11])
            print("左推力:", jiema_float(client.read_holding_registers(address=17000, count=2, slave=1).registers))
            print("右推力:", jiema_float(client.read_holding_registers(address=17004, count=2, slave=1).registers))
            print("左浮动:", jiema_float(client.read_holding_registers(address=17008, count=2, slave=1).registers))
            print("右浮动:", jiema_float(client.read_holding_registers(address=17012, count=2, slave=1).registers))
            print("当前层:", client.read_holding_registers(address=17016, count=1, slave=1).registers[0])
            print("当前列:", client.read_holding_registers(address=17018, count=1, slave=1).registers[0])
            client.write_register(address=17020, value=0, slave=1)
            print("已回写 17020=0")
    finally:
        client.close()


if __name__ == "__main__":
    main()
