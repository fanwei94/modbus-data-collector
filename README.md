# Modbus Data Collector

## 免费开源的工业 Modbus TCP 数据采集工具


![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Modbus](https://img.shields.io/badge/Protocol-Modbus%20TCP-orange)
![License](https://img.shields.io/badge/License-MIT-green)


---

## 📖 项目介绍

Modbus Data Collector 是一款面向工业现场的通用 Modbus TCP 数据采集工具。

通过图形化配置，无需编写代码，即可快速连接 PLC、仪表、控制器等工业设备，实现设备数据读取、实时监控、历史查询以及 Modbus 写入调试。

项目目标：

> 让自动化工程师、设备工程师能够快速完成设备通讯验证，不再需要为了测试一个设备地址临时编写程序。


适用场景：

- PLC 数据采集
- 自动化设备调试
- 工业设备联网
- 传感器数据读取
- MES/WMS 系统开发前数据验证
- 设备通讯测试


---

# ✨ 功能特点


## 1. 图形化设备配置

无需修改代码，通过软件界面配置设备信息：

支持：

- 设备名称
- IP 地址
- Modbus TCP 端口
- Slave ID
- 通讯超时时间
- 数据读取周期


截图：

![软件主界面](screenshots/main.png)



---

## 2. 自定义 Modbus 数据采集


用户可以根据设备通讯协议，自定义采集点。


支持配置：

| 参数 | 说明 |
|-|-|
|功能码|01/02/03/04/05/06/15/16|
|地址|Modbus寄存器地址|
|数量|读取寄存器数量|
|数据类型|整数、浮点、字符串等|
|Byte Order|字节顺序|
|Word Order|字顺序|
|读取周期|数据刷新频率|


截图：

![采集点配置](screenshots/point_config.png)



---

# 3. 多种工业数据格式解析


支持常见数据类型：

| 类型 | 说明 |
|-|-|
|BOOL|开关量|
|UINT16|16位无符号整数|
|INT16|16位有符号整数|
|UINT32|32位整数|
|INT32|32位整数|
|FLOAT32|浮点数|
|FLOAT64|双精度浮点|
|ASCII|字符串|
|ASCII_SWAP|部分设备字符串格式|


支持：

- Big Endian
- Little Endian
- Word Swap
- Byte Swap


适配不同厂家 PLC、控制器数据格式。


---

# 4. 实时数据监控


实时查看设备当前状态：

- 数据值
- 更新时间
- 通讯状态
- 异常信息


截图：

![实时监控](screenshots/realtime.png)



---

# 5. Modbus 写入功能


支持向设备写入数据。


应用场景：

- PLC 参数修改
- 设备调试
- 控制信号测试


截图：

![写入设备](screenshots/write.png)



---

# 6. 条件触发采集


支持工业现场常见采集模式：

```
设备完成动作

↓

发送触发信号

↓

软件读取数据

↓

读取完成后写回复位信号
```


例如：

设备地址：

```
17020
```

当：

```
值 = 1
```

软件自动读取：

- 产品编号
- 测量数据
- 工艺参数


完成后：

自动写回：

```
17020 = 0
```


适用于：

- 检测设备
- 测试设备
- 自动化产线


---

# 7. 历史数据查询


软件支持本地保存采集数据。


保存内容：

- 采集时间
- 设备信息
- 数据点名称
- 数据值
- 异常日志


支持：

- 时间查询
- 数据追溯
- 异常分析


截图：

![历史数据](screenshots/history.png)



---

# 8. Modbus TCP 模拟设备


项目提供模拟设备程序。


无需真实 PLC，即可测试：

- 数据读取
- 数据解析
- 写入功能
- 触发采集流程





---

# 🚀 快速开始


## 环境要求

推荐：

```
Python >= 3.9
```


## 安装依赖

```bash
pip install -r requirements.txt
```


## 启动程序

```bash
python main.py
```


---

# 📂 项目结构


```
modbus-data-collector

├── ui                  # 界面代码
├── core                # 核心逻辑
├── tools               # 工具
│   └── modbus模拟设备
├── screenshots         # 软件截图
├── requirements.txt    # Python依赖
└── README.md
```


---

# 🏭 应用方向


## 自动化设备调试

快速验证：

```
PLC

↓

Modbus TCP

↓

数据采集软件
```


---

## MES/WMS 数据采集验证


在开发正式系统之前：

快速确认：

- 设备是否通讯正常
- 地址是否正确
- 数据格式是否正确


---

# 🔮 后续规划


## 免费功能持续完善

计划增加：

- 数据曲线
- 报警功能
- 配置导入导出
- 更多数据类型
- 更多工业协议支持


---

## 定制开发支持


如果现场存在个性化需求，可提供：

### 工业数据采集

- PLC数据采集
- 设备联网
- 产线数据采集


### 系统接口

- MES接口
- WMS接口
- ERP接口
- API接口


### 工业通讯

- MQTT
- OPC UA
- TCP/IP
- 自定义协议


### 数据平台

- 数据库存储
- Web数据看板
- 数据分析


---

# 🤝 联系方式


如果项目对你有帮助，欢迎 Star ⭐


如有：

- 使用问题
- 功能建议
- 工业现场需求
- 定制开发需求


欢迎联系：


微信：

```
kali_94
```


邮箱：

```
fw928723009@qq.com
```


---

# 📄 License


MIT License


欢迎：

- 学习使用
- 二次开发
- 商业应用

