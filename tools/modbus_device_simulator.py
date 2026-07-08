"""
Modbus TCP 模拟设备：用于测试 Modbus DataHub 免费版。

模拟你现场设备的地址逻辑：
- 17020：触发位，1=设备数据已准备好；采集软件读完后写 0
- 7500：电芯码/产品码，12 个保持寄存器，24 字节字符串
- 8000：箱号/容器码，6 个保持寄存器，12 字节字符串
- 17000：左推力 float32，2 个保持寄存器
- 17004：右推力 float32，2 个保持寄存器
- 17008：左浮动值 float32，2 个保持寄存器
- 17012：右浮动值 float32，2 个保持寄存器
- 17016：当前层 uint16
- 17018：当前列 uint16

运行：
    python tools/modbus_device_simulator.py

默认监听：127.0.0.1:1502，Slave ID=1
"""
from __future__ import annotations

import asyncio
import random
import struct
from datetime import datetime

from pymodbus.datastore import ModbusSequentialDataBlock, ModbusServerContext, ModbusSlaveContext
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.server import StartAsyncTcpServer

HOST = "127.0.0.1"
PORT = 1502
SLAVE_ID_FOR_UPDATE = 0x00  # single=True 时，更新内部数据用 0x00
TRIGGER_ADDRESS = 17020


def _swap_adjacent(text: str) -> str:
    """每两个字符交换一次，和你原来的 swap_adjacent_chars 逻辑互为逆运算。"""
    if len(text) % 2:
        text += "\x00"
    return "".join(text[i + 1] + text[i] for i in range(0, len(text), 2))


def encode_ascii_for_app_ascii_swap(final_text: str, byte_len: int) -> list[int]:
    """
    生成保持寄存器，让软件配置为：
    data_type=ascii_swap, byte_order=big, word_order=little 时，可以显示 final_text。

    你的旧代码是：BinaryPayloadDecoder(byteorder=Big, wordorder=Little) 解字符串后，再相邻字符交换。
    这里按同类效果准备寄存器。
    """
    final_text = final_text[:byte_len].ljust(byte_len, "\x00")
    raw_text = _swap_adjacent(final_text)
    raw = raw_text.encode("ascii", errors="ignore")[:byte_len]
    if len(raw) % 2:
        raw += b"\x00"

    regs = []
    for i in range(0, len(raw), 2):
        regs.append((raw[i] << 8) + raw[i + 1])

    # word_order=little 时，软件会反转寄存器，所以这里先反转存进去。
    regs.reverse()
    return regs


def encode_float_for_your_old_decoder(value: float) -> list[int]:
    """
    生成保持寄存器，让你原来的 jiema_float() 能解出 value。
    对应软件配置：data_type=float32, byte_order=big, word_order=little。
    """
    b = struct.pack("<f", float(value))
    return [b[0] | (b[1] << 8), b[2] | (b[3] << 8)]


def set_hr(context: ModbusServerContext, address: int, values: list[int] | int) -> None:
    if isinstance(values, int):
        values = [values]
    context[SLAVE_ID_FOR_UPDATE].setValues(3, address, [int(v) & 0xFFFF for v in values])


def get_hr(context: ModbusServerContext, address: int, count: int = 1) -> list[int]:
    return context[SLAVE_ID_FOR_UPDATE].getValues(3, address, count=count)


_cycle = 0


def write_one_cycle_data(context: ModbusServerContext) -> None:
    """模拟设备完成一次动作后，把本次数据写到寄存器，并置触发位=1。"""
    global _cycle
    _cycle += 1

    now = datetime.now()
    cell_code = f"CELL{now:%m%d%H%M%S}{_cycle:06d}"[:24]
    container_code = f"BOX{now:%m%d}{_cycle:04d}"[:11]

    left_thrust = round(100.0 + random.uniform(-5, 5), 2)
    right_thrust = round(101.0 + random.uniform(-5, 5), 2)
    left_float = round(10.0 + random.uniform(-1, 1), 2)
    right_float = round(10.5 + random.uniform(-1, 1), 2)
    tier = random.randint(1, 8)
    train = random.randint(1, 20)

    set_hr(context, 7500, encode_ascii_for_app_ascii_swap(cell_code, 24))
    set_hr(context, 8000, encode_ascii_for_app_ascii_swap(container_code, 12))
    set_hr(context, 17000, encode_float_for_your_old_decoder(left_thrust))
    set_hr(context, 17004, encode_float_for_your_old_decoder(right_thrust))
    set_hr(context, 17008, encode_float_for_your_old_decoder(left_float))
    set_hr(context, 17012, encode_float_for_your_old_decoder(right_float))
    set_hr(context, 17016, tier)
    set_hr(context, 17018, train)
    set_hr(context, TRIGGER_ADDRESS, 1)

    print(
        f"[READY] trigger=1 | container={container_code} | cell={cell_code} | "
        f"left={left_thrust} right={right_thrust} tier={tier} train={train}"
    )


async def device_loop(context: ModbusServerContext) -> None:
    """
    设备模拟循环：
    - 初始写一笔数据，触发位=1
    - 采集软件读取后会把 17020 写 0
    - 检测到 17020=0 后，等待几秒，再生成下一笔数据并置 1
    """
    write_one_cycle_data(context)
    while True:
        await asyncio.sleep(1)
        trigger = get_hr(context, TRIGGER_ADDRESS, 1)[0]
        if trigger == 0:
            print("[ACK] 采集软件已回写 17020=0，3 秒后模拟下一笔数据")
            await asyncio.sleep(3)
            write_one_cycle_data(context)


def build_context() -> ModbusServerContext:
    # 地址最高用到 17020，所以保持寄存器初始化大一点。
    hr = ModbusSequentialDataBlock(0, [0] * 20000)
    ir = ModbusSequentialDataBlock(0, [0] * 20000)
    co = ModbusSequentialDataBlock(0, [False] * 20000)
    di = ModbusSequentialDataBlock(0, [False] * 20000)

    # zero_mode=True：客户端读 17020 就对应内部 17020，避免地址 +1 偏移。
    store = ModbusSlaveContext(di=di, co=co, hr=hr, ir=ir, zero_mode=True)
    return ModbusServerContext(slaves=store, single=True)


async def main() -> None:
    context = build_context()
    identity = ModbusDeviceIdentification(
        info_name={
            "VendorName": "FanWei Demo",
            "ProductName": "Modbus Mock Device",
            "ModelName": "PLC-Simulator",
            "MajorMinorRevision": "1.0",
        }
    )
    asyncio.create_task(device_loop(context))
    print(f"Modbus TCP 模拟设备已启动：{HOST}:{PORT}，Slave ID=1")
    print("用 Ctrl+C 停止。")
    await StartAsyncTcpServer(context=context, identity=identity, address=(HOST, PORT))


if __name__ == "__main__":
    asyncio.run(main())
