# Modbus DataHub 免费版

一个 Python + PySide6 + pymodbus 编写的 Modbus TCP 设备数据采集桌面工具。

## 已实现的免费功能
![Uploading b8f201c2b03a87566a4e66a98d64dc71.png…]()

- 多设备配置：IP、端口、Slave ID、超时、采集频率、启用/停用。
- 多采集点配置：读取功能码、起始地址、数量、数据类型、字节序、字序、倍率、偏移、单位。
- 支持 Modbus TCP 读取：01 线圈、02 离散输入、03 保持寄存器、04 输入寄存器。
- 支持手动写入：05 单线圈、06 单寄存器、15 多线圈、16 多寄存器。
- 支持设备握手：读取触发位/触发寄存器，满足条件才采集；采集成功后可回写设备。
- 本地 SQLite 保存历史数据和错误日志。
- 实时监控、历史查询、CSV 导出、本地日志查看。
- 帮助页可维护微信和邮箱，作为温和的定制开发入口。

## 环境要求

建议：Python 3.10+ / Windows 10 或 Windows 11。

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

也可以直接运行：

```bash
scripts\run.bat
```

## 打包 EXE

先确认在虚拟环境中能正常运行，然后执行：

```bash
scripts\build_windows.bat
```

打包后文件在 `dist/ModbusDataHub`。

## 地址填写说明

很多设备说明书会写 40001、40002 这类地址，但多数 Modbus 库实际读取时地址从 0 开始。例如说明书里的 40001，软件里通常填 0；40002 通常填 1。也有部分设备文档直接写 0 基地址，具体以设备说明书为准。

## 数据类型建议

- `bool`：线圈/离散输入。
- `uint16/int16`：单个寄存器。
- `uint32/int32/float32`：2 个寄存器。
- `uint64/int64/float64`：4 个寄存器。
- `ascii`：多个寄存器组成字符串。

如果 float32 读出来明显不对，优先尝试调整“字节序”和“字序”。不同 PLC/仪表的字序可能不同。

## 握手采集示例

典型流程：

1. PLC 把地址 100 写成 1，表示一组数据准备好了。
2. 软件读取地址 100，判断 `== 1`。
3. 条件满足后读取配置好的采集点。
4. 读取保存成功后，软件把地址 100 写回 0，告诉 PLC 已读取完成。

在设备配置里启用“触发读取”和“读取完成回写”即可。

## 后续可以做成付费/定制的功能

- 数据写入 MySQL / PostgreSQL / SQL Server / Oracle。
- HTTP API / MQTT / OPC UA / WebSocket 推送。
- 上位机交互：扫码触发、工单下发、配方下发、结果回写、NG拦截。
- 多线程/多进程高频采集、断线重连、缓存补传、数据补传队列。
- 用户权限、项目配置导入导出、图表看板、报表统计。
- 按电脑机器码授权、试用期、注册码、离线授权。

## 联系方式

软件内“帮助 / 定制”页可以修改微信和邮箱。

## 模拟设备测试

本版本新增 `tools/modbus_device_simulator.py`，可以在没有真实设备的情况下模拟 Modbus TCP 设备。

启动：

```bat
scripts\run_simulator.bat
```

详细配置见：`README_SIMULATOR.md`。
"# modbus-data-collector"  
