from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)

from core.codec import DATA_TYPES, OPERATORS, READ_FC, WRITE_FC


def combo(items: list[str] | dict[int, str], current: Any = None) -> QComboBox:
    c = QComboBox()
    if isinstance(items, dict):
        for k, v in items.items():
            c.addItem(f"{k} - {v}", k)
        idx = c.findData(current)
        if idx >= 0:
            c.setCurrentIndex(idx)
    else:
        c.addItems(items)
        if current is not None:
            idx = c.findText(str(current))
            if idx >= 0:
                c.setCurrentIndex(idx)
    return c


class DeviceDialog(QDialog):
    def __init__(self, parent=None, data: dict[str, Any] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("设备配置")
        self.resize(620, 620)
        d = data or {}

        self.name = QLineEdit(str(d.get("name", "新设备")))
        self.host = QLineEdit(str(d.get("host", "192.168.1.100")))
        self.port = QSpinBox(); self.port.setRange(1, 65535); self.port.setValue(int(d.get("port", 502)))
        self.slave_id = QSpinBox(); self.slave_id.setRange(0, 247); self.slave_id.setValue(int(d.get("slave_id", 1)))
        self.timeout = QDoubleSpinBox(); self.timeout.setRange(0.2, 60); self.timeout.setDecimals(1); self.timeout.setValue(float(d.get("timeout", 3)))
        self.poll_interval = QSpinBox(); self.poll_interval.setRange(200, 3600000); self.poll_interval.setSingleStep(100); self.poll_interval.setValue(int(d.get("poll_interval_ms", 1000)))
        self.enabled = QCheckBox("启用该设备"); self.enabled.setChecked(bool(int(d.get("enabled", 1))))
        self.remark = QTextEdit(str(d.get("remark", ""))); self.remark.setFixedHeight(70)

        base = QFormLayout()
        base.addRow("设备名称", self.name)
        base.addRow("IP地址", self.host)
        base.addRow("端口", self.port)
        base.addRow("Slave ID/站号", self.slave_id)
        base.addRow("超时秒", self.timeout)
        base.addRow("读取频率ms", self.poll_interval)
        base.addRow("状态", self.enabled)
        base.addRow("备注", self.remark)
        base_group = QGroupBox("基础连接")
        base_group.setLayout(base)

        self.trigger_enabled = QCheckBox("启用触发读取：先读一个触发地址，满足条件才读取数据点")
        self.trigger_enabled.setChecked(bool(int(d.get("trigger_enabled", 0))))
        self.trigger_fc = combo(READ_FC, int(d.get("trigger_fc", 3)))
        self.trigger_address = QSpinBox(); self.trigger_address.setRange(0, 999999); self.trigger_address.setValue(int(d.get("trigger_address", 0)))
        self.trigger_data_type = combo(DATA_TYPES, d.get("trigger_data_type", "uint16"))
        self.trigger_operator = combo(OPERATORS, d.get("trigger_operator", "=="))
        self.trigger_value = QLineEdit(str(d.get("trigger_value", "1")))

        trig_layout = QFormLayout()
        trig_layout.addRow("触发开关", self.trigger_enabled)
        trig_layout.addRow("读取功能码", self.trigger_fc)
        trig_layout.addRow("触发地址", self.trigger_address)
        trig_layout.addRow("数据类型", self.trigger_data_type)
        trig_layout.addRow("判断符", self.trigger_operator)
        trig_layout.addRow("目标值", self.trigger_value)
        trigger_group = QGroupBox("PLC/设备握手触发")
        trigger_group.setLayout(trig_layout)

        self.ack_enabled = QCheckBox("读取成功后回写设备，例如把触发位清零")
        self.ack_enabled.setChecked(bool(int(d.get("ack_enabled", 0))))
        self.ack_fc = combo(WRITE_FC, int(d.get("ack_fc", 6)))
        self.ack_address = QSpinBox(); self.ack_address.setRange(0, 999999); self.ack_address.setValue(int(d.get("ack_address", 0)))
        self.ack_value = QLineEdit(str(d.get("ack_value", "0")))

        ack_layout = QFormLayout()
        ack_layout.addRow("回写开关", self.ack_enabled)
        ack_layout.addRow("写入功能码", self.ack_fc)
        ack_layout.addRow("回写地址", self.ack_address)
        ack_layout.addRow("回写值", self.ack_value)
        ack_group = QGroupBox("读取完成回写")
        ack_group.setLayout(ack_layout)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(base_group)
        layout.addWidget(trigger_group)
        layout.addWidget(ack_group)
        layout.addWidget(buttons)

    def validate_accept(self) -> None:
        if not self.name.text().strip() or not self.host.text().strip():
            QMessageBox.warning(self, "提示", "设备名称和IP不能为空")
            return
        self.accept()

    def get_data(self) -> dict[str, Any]:
        return {
            "name": self.name.text().strip(),
            "host": self.host.text().strip(),
            "port": self.port.value(),
            "slave_id": self.slave_id.value(),
            "timeout": self.timeout.value(),
            "poll_interval_ms": self.poll_interval.value(),
            "enabled": 1 if self.enabled.isChecked() else 0,
            "trigger_enabled": 1 if self.trigger_enabled.isChecked() else 0,
            "trigger_fc": self.trigger_fc.currentData(),
            "trigger_address": self.trigger_address.value(),
            "trigger_data_type": self.trigger_data_type.currentText(),
            "trigger_operator": self.trigger_operator.currentText(),
            "trigger_value": self.trigger_value.text().strip(),
            "ack_enabled": 1 if self.ack_enabled.isChecked() else 0,
            "ack_fc": self.ack_fc.currentData(),
            "ack_address": self.ack_address.value(),
            "ack_value": self.ack_value.text().strip(),
            "remark": self.remark.toPlainText().strip(),
        }


class PointDialog(QDialog):
    def __init__(self, parent=None, devices: list[dict[str, Any]] | None = None, data: dict[str, Any] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("采集点配置")
        self.resize(560, 520)
        d = data or {}
        devices = devices or []

        self.device = QComboBox()
        for dev in devices:
            self.device.addItem(f"{dev['name']} | {dev['host']}", dev["id"])
        if d.get("device_id"):
            idx = self.device.findData(d.get("device_id"))
            if idx >= 0:
                self.device.setCurrentIndex(idx)

        self.name = QLineEdit(str(d.get("name", "采集点")))
        self.fc = combo(READ_FC, int(d.get("fc", 3)))
        self.address = QSpinBox(); self.address.setRange(0, 999999); self.address.setValue(int(d.get("address", 0)))
        self.quantity = QSpinBox(); self.quantity.setRange(1, 125); self.quantity.setValue(int(d.get("quantity", 1)))
        self.data_type = combo(DATA_TYPES, d.get("data_type", "uint16"))
        self.byte_order = combo(["big", "little"], d.get("byte_order", "big"))
        self.word_order = combo(["big", "little"], d.get("word_order", "big"))
        self.scale = QDoubleSpinBox(); self.scale.setRange(-999999, 999999); self.scale.setDecimals(6); self.scale.setValue(float(d.get("scale", 1)))
        self.offset = QDoubleSpinBox(); self.offset.setRange(-999999, 999999); self.offset.setDecimals(6); self.offset.setValue(float(d.get("offset", 0)))
        self.unit = QLineEdit(str(d.get("unit", "")))
        self.enabled = QCheckBox("启用采集点"); self.enabled.setChecked(bool(int(d.get("enabled", 1))))
        self.save_history = QCheckBox("保存历史数据"); self.save_history.setChecked(bool(int(d.get("save_history", 1))))
        self.remark = QTextEdit(str(d.get("remark", ""))); self.remark.setFixedHeight(80)

        tip = QLabel("提示：常见 40001 对应保持寄存器地址 0，具体以设备说明书为准。float32 通常数量填 2，float64 通常数量填 4。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#93c5fd")

        form = QFormLayout()
        form.addRow("所属设备", self.device)
        form.addRow("点位名称", self.name)
        form.addRow("读取功能码", self.fc)
        form.addRow("起始地址", self.address)
        form.addRow("读取数量", self.quantity)
        form.addRow("数据类型", self.data_type)
        form.addRow("字节序", self.byte_order)
        form.addRow("字序", self.word_order)
        form.addRow("倍率Scale", self.scale)
        form.addRow("偏移Offset", self.offset)
        form.addRow("单位", self.unit)
        form.addRow("启用", self.enabled)
        form.addRow("历史", self.save_history)
        form.addRow("备注", self.remark)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(tip)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def validate_accept(self) -> None:
        if self.device.currentData() is None:
            QMessageBox.warning(self, "提示", "请先添加设备")
            return
        if not self.name.text().strip():
            QMessageBox.warning(self, "提示", "点位名称不能为空")
            return
        self.accept()

    def get_data(self) -> dict[str, Any]:
        return {
            "device_id": self.device.currentData(),
            "name": self.name.text().strip(),
            "fc": self.fc.currentData(),
            "address": self.address.value(),
            "quantity": self.quantity.value(),
            "data_type": self.data_type.currentText(),
            "byte_order": self.byte_order.currentText(),
            "word_order": self.word_order.currentText(),
            "scale": self.scale.value(),
            "offset": self.offset.value(),
            "unit": self.unit.text().strip(),
            "enabled": 1 if self.enabled.isChecked() else 0,
            "save_history": 1 if self.save_history.isChecked() else 0,
            "remark": self.remark.toPlainText().strip(),
        }


class ContactDialog(QDialog):
    def __init__(self, parent=None, wechat: str = "", email: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("联系方式设置")
        self.resize(420, 160)
        self.wechat = QLineEdit(wechat)
        self.email = QLineEdit(email)
        form = QFormLayout()
        form.addRow("微信", self.wechat)
        form.addRow("邮箱", self.email)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def get_data(self) -> dict[str, str]:
        return {"wechat": self.wechat.text().strip(), "email": self.email.text().strip()}
