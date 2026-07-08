from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from PySide6.QtCore import QDateTime, Qt, QTimer
from PySide6.QtWidgets import (
    QFileDialog,
    QAbstractItemView,
    QComboBox,
    QDateTimeEdit,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.codec import DATA_TYPES, READ_FC, WRITE_FC
from core.db import Database
from core.modbus_service import ModbusService
from core.poller import PollerThread
from ui.dialogs import ContactDialog, DeviceDialog, PointDialog
from ui.style import APP_QSS


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.db = Database()
        self.poller: PollerThread | None = None
        self.current_rows: dict[tuple[int, Any], int] = {}
        self.setWindowTitle("Modbus DataHub 免费版 - 设备数据采集工具")
        self.resize(1280, 780)
        self.setStyleSheet(APP_QSS)
        self._build_ui()
        self._load_all()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_logs)
        self.refresh_timer.start(3000)

    # ---------- UI skeleton ----------
    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(root)

        sidebar = QFrame(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 16)
        title = QLabel("Modbus\nDataHub")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("免费版 · 本地采集")
        subtitle.setObjectName("SubTitleLabel")
        side_layout.addWidget(title)
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(16)

        self.stack = QStackedWidget()
        self.nav_buttons: list[QPushButton] = []
        pages = [
            ("实时监控", self._page_dashboard()),
            ("设备配置", self._page_devices()),
            ("采集点配置", self._page_points()),
            ("手动写入", self._page_write()),
            ("历史查询", self._page_history()),
            ("本地日志", self._page_logs()),
            ("帮助 / 定制", self._page_help()),
        ]
        for i, (name, page) in enumerate(pages):
            btn = QPushButton(name)
            btn.setObjectName("GhostButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, idx=i: self.switch_page(idx))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)
            self.stack.addWidget(page)
        side_layout.addStretch()
        self.status_label = QLabel("就绪")
        self.status_label.setObjectName("SubTitleLabel")
        side_layout.addWidget(self.status_label)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.stack, 1)
        self.switch_page(0)
        self.statusBar().showMessage(f"数据文件：{self.db.path}")

    def switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(i == index)
        if index == 1:
            self.refresh_devices()
        elif index == 2:
            self.refresh_points()
        elif index == 4:
            self.query_history()
        elif index == 5:
            self.refresh_logs()
        elif index == 6:
            self.refresh_help()

    def make_table(self, headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)
        return table

    def item(self, text: Any) -> QTableWidgetItem:
        it = QTableWidgetItem(str(text if text is not None else ""))
        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        return it

    # ---------- Dashboard ----------
    def _page_dashboard(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        head = QHBoxLayout()
        info = QVBoxLayout()
        t = QLabel("实时监控")
        t.setObjectName("TitleLabel")
        st = QLabel("启用设备后点击开始采集，数据会保存到本地 SQLite，可按时间查询。")
        st.setObjectName("SubTitleLabel")
        info.addWidget(t); info.addWidget(st)
        head.addLayout(info); head.addStretch()
        self.start_btn = QPushButton("开始采集"); self.start_btn.setObjectName("PrimaryButton"); self.start_btn.clicked.connect(self.start_polling)
        self.stop_btn = QPushButton("停止"); self.stop_btn.setObjectName("DangerButton"); self.stop_btn.clicked.connect(self.stop_polling); self.stop_btn.setEnabled(False)
        head.addWidget(self.start_btn); head.addWidget(self.stop_btn)
        layout.addLayout(head)

        self.current_table = self.make_table(["时间", "设备", "点位", "原始值", "工程值", "单位", "质量", "消息"])
        layout.addWidget(self.current_table, 1)
        return w

    def start_polling(self) -> None:
        if self.poller and self.poller.isRunning():
            return
        self.poller = PollerThread(self.db)
        self.poller.value_updated.connect(self.on_value_updated)
        self.poller.log_created.connect(lambda _: self.refresh_logs())
        self.poller.status_changed.connect(self.on_status_changed)
        self.poller.start()
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

    def stop_polling(self) -> None:
        if self.poller:
            self.poller.stop()
            self.poller.wait(3000)
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.on_status_changed("已停止")

    def on_status_changed(self, text: str) -> None:
        self.status_label.setText(text)
        self.statusBar().showMessage(text)

    def on_value_updated(self, row: dict[str, Any]) -> None:
        key = (int(row.get("device_id") or 0), row.get("point_id") or row.get("point_name"))
        if key in self.current_rows:
            r = self.current_rows[key]
        else:
            r = self.current_table.rowCount()
            self.current_table.insertRow(r)
            self.current_rows[key] = r
        values = [
            datetime.now().strftime("%H:%M:%S"), row.get("device_name"), row.get("point_name"), row.get("raw"),
            row.get("value"), row.get("unit"), row.get("quality"), row.get("message"),
        ]
        for c, v in enumerate(values):
            self.current_table.setItem(r, c, self.item(v))
        self.current_table.resizeColumnsToContents()

    # ---------- Devices ----------
    def _page_devices(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        head = QHBoxLayout()
        title = QLabel("设备配置"); title.setObjectName("TitleLabel")
        head.addWidget(title); head.addStretch()
        add = QPushButton("新增设备"); add.setObjectName("PrimaryButton"); add.clicked.connect(self.add_device)
        edit = QPushButton("编辑"); edit.clicked.connect(self.edit_device)
        delete = QPushButton("删除"); delete.setObjectName("DangerButton"); delete.clicked.connect(self.delete_device)
        head.addWidget(add); head.addWidget(edit); head.addWidget(delete)
        layout.addLayout(head)
        self.device_table = self.make_table(["ID", "名称", "IP", "端口", "站号", "频率ms", "启用", "触发", "回写", "备注"])
        layout.addWidget(self.device_table, 1)
        return w

    def selected_id(self, table: QTableWidget) -> int | None:
        rows = table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "提示", "请先选择一行")
            return None
        return int(table.item(rows[0].row(), 0).text())

    def refresh_devices(self) -> None:
        rows = self.db.list_devices()
        self.device_table.setRowCount(0)
        for d in rows:
            r = self.device_table.rowCount(); self.device_table.insertRow(r)
            vals = [d["id"], d["name"], d["host"], d["port"], d["slave_id"], d["poll_interval_ms"], "是" if d["enabled"] else "否", "是" if d["trigger_enabled"] else "否", "是" if d["ack_enabled"] else "否", d.get("remark", "")]
            for c, v in enumerate(vals):
                self.device_table.setItem(r, c, self.item(v))
        self.device_table.resizeColumnsToContents()
        self.refresh_device_combos()

    def add_device(self) -> None:
        dlg = DeviceDialog(self)
        if dlg.exec():
            self.db.upsert_device(dlg.get_data())
            self.refresh_devices()

    def edit_device(self) -> None:
        did = self.selected_id(self.device_table)
        if not did:
            return
        data = self.db.get_device(did)
        dlg = DeviceDialog(self, data)
        if dlg.exec():
            self.db.upsert_device(dlg.get_data(), did)
            self.refresh_devices()

    def delete_device(self) -> None:
        did = self.selected_id(self.device_table)
        if not did:
            return
        if QMessageBox.question(self, "确认", "删除设备会同时删除采集点配置，历史数据不会删除。确定删除？") == QMessageBox.Yes:
            self.db.delete_device(did)
            self.refresh_devices()
            self.refresh_points()

    # ---------- Points ----------
    def _page_points(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        head = QHBoxLayout()
        title = QLabel("采集点配置"); title.setObjectName("TitleLabel")
        head.addWidget(title); head.addStretch()
        add = QPushButton("新增点位"); add.setObjectName("PrimaryButton"); add.clicked.connect(self.add_point)
        edit = QPushButton("编辑"); edit.clicked.connect(self.edit_point)
        delete = QPushButton("删除"); delete.setObjectName("DangerButton"); delete.clicked.connect(self.delete_point)
        head.addWidget(add); head.addWidget(edit); head.addWidget(delete)
        layout.addLayout(head)
        self.point_table = self.make_table(["ID", "设备", "名称", "FC", "地址", "数量", "类型", "字节序", "字序", "倍率", "偏移", "单位", "启用", "历史", "备注"])
        layout.addWidget(self.point_table, 1)
        return w

    def refresh_points(self) -> None:
        rows = self.db.list_points()
        self.point_table.setRowCount(0)
        for p in rows:
            r = self.point_table.rowCount(); self.point_table.insertRow(r)
            vals = [p["id"], p.get("device_name"), p["name"], p["fc"], p["address"], p["quantity"], p["data_type"], p["byte_order"], p["word_order"], p["scale"], p["offset"], p.get("unit", ""), "是" if p["enabled"] else "否", "是" if p["save_history"] else "否", p.get("remark", "")]
            for c, v in enumerate(vals):
                self.point_table.setItem(r, c, self.item(v))
        self.point_table.resizeColumnsToContents()

    def add_point(self) -> None:
        devices = self.db.list_devices()
        dlg = PointDialog(self, devices)
        if dlg.exec():
            self.db.upsert_point(dlg.get_data())
            self.refresh_points()

    def edit_point(self) -> None:
        pid = self.selected_id(self.point_table)
        if not pid:
            return
        devices = self.db.list_devices()
        data = self.db.get_point(pid)
        dlg = PointDialog(self, devices, data)
        if dlg.exec():
            self.db.upsert_point(dlg.get_data(), pid)
            self.refresh_points()

    def delete_point(self) -> None:
        pid = self.selected_id(self.point_table)
        if not pid:
            return
        if QMessageBox.question(self, "确认", "确定删除该采集点？历史数据不会删除。") == QMessageBox.Yes:
            self.db.delete_point(pid)
            self.refresh_points()

    # ---------- Manual write ----------
    def _page_write(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("手动写入")
        title.setObjectName("TitleLabel")
        tip = QLabel("用于调试：向线圈/保持寄存器写值。生产现场操作前请确认地址和安全逻辑。")
        tip.setObjectName("SubTitleLabel")
        layout.addWidget(title); layout.addWidget(tip)
        group = QGroupBox("写入参数")
        grid = QGridLayout(group)
        self.write_device = QComboBox()
        self.write_fc = QComboBox()
        for k, v in WRITE_FC.items():
            self.write_fc.addItem(f"{k} - {v}", k)
        self.write_address = QSpinBox(); self.write_address.setRange(0, 999999)
        self.write_type = QComboBox(); self.write_type.addItems(DATA_TYPES)
        self.write_byte_order = QComboBox(); self.write_byte_order.addItems(["big", "little"])
        self.write_word_order = QComboBox(); self.write_word_order.addItems(["big", "little"])
        self.write_value = QLineEdit("1")
        btn = QPushButton("写入设备"); btn.setObjectName("PrimaryButton"); btn.clicked.connect(self.manual_write)
        widgets = [
            ("设备", self.write_device), ("功能码", self.write_fc), ("地址", self.write_address),
            ("数据类型", self.write_type), ("字节序", self.write_byte_order), ("字序", self.write_word_order),
            ("写入值", self.write_value), ("", btn)
        ]
        for i, (lab, wid) in enumerate(widgets):
            grid.addWidget(QLabel(lab), i // 2, (i % 2) * 2)
            grid.addWidget(wid, i // 2, (i % 2) * 2 + 1)
        layout.addWidget(group)
        layout.addStretch()
        return w

    def refresh_device_combos(self) -> None:
        if hasattr(self, "write_device"):
            current = self.write_device.currentData()
            self.write_device.clear()
            for d in self.db.list_devices():
                self.write_device.addItem(f"{d['name']} | {d['host']}:{d['port']}", d["id"])
            if current:
                idx = self.write_device.findData(current)
                if idx >= 0:
                    self.write_device.setCurrentIndex(idx)

    def manual_write(self) -> None:
        did = self.write_device.currentData()
        if did is None:
            QMessageBox.warning(self, "提示", "请先添加设备")
            return
        dev = self.db.get_device(int(did))
        try:
            with ModbusService(dev["host"], dev["port"], dev["slave_id"], dev["timeout"]) as svc:
                msg = svc.write_value(
                    self.write_fc.currentData(),
                    self.write_address.value(),
                    self.write_value.text().strip(),
                    self.write_type.currentText(),
                    self.write_byte_order.currentText(),
                    self.write_word_order.currentText(),
                )
            self.db.insert_log("INFO", f"手动写入成功：{dev['name']} {msg}", dev["id"])
            QMessageBox.information(self, "成功", msg)
        except Exception as exc:
            self.db.insert_log("ERROR", f"手动写入失败：{exc}", int(did))
            QMessageBox.critical(self, "失败", str(exc))

    # ---------- History ----------
    def _page_history(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        head = QHBoxLayout()
        title = QLabel("历史查询"); title.setObjectName("TitleLabel")
        head.addWidget(title); head.addStretch()
        layout.addLayout(head)
        filters = QHBoxLayout()
        self.h_start = QDateTimeEdit(QDateTime.currentDateTime().addDays(-1)); self.h_start.setCalendarPopup(True); self.h_start.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.h_end = QDateTimeEdit(QDateTime.currentDateTime()); self.h_end.setCalendarPopup(True); self.h_end.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.h_keyword = QLineEdit(); self.h_keyword.setPlaceholderText("设备/点位/值/消息关键字")
        query = QPushButton("查询"); query.setObjectName("PrimaryButton"); query.clicked.connect(self.query_history)
        export = QPushButton("导出CSV"); export.clicked.connect(self.export_history)
        filters.addWidget(QLabel("开始")); filters.addWidget(self.h_start)
        filters.addWidget(QLabel("结束")); filters.addWidget(self.h_end)
        filters.addWidget(QLabel("关键字")); filters.addWidget(self.h_keyword, 1)
        filters.addWidget(query); filters.addWidget(export)
        layout.addLayout(filters)
        self.history_table = self.make_table(["时间", "设备", "点位", "原始值", "工程值", "单位", "质量", "消息"])
        layout.addWidget(self.history_table, 1)
        self._last_history_rows: list[dict[str, Any]] = []
        return w

    def query_history(self) -> None:
        if not hasattr(self, "history_table"):
            return
        start = self.h_start.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        end = self.h_end.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        rows = self.db.query_history(start, end, self.h_keyword.text())
        self._last_history_rows = rows
        self.history_table.setRowCount(0)
        for h in rows:
            r = self.history_table.rowCount(); self.history_table.insertRow(r)
            vals = [h.get("ts"), h.get("device_name"), h.get("point_name"), h.get("raw"), h.get("value"), h.get("unit"), h.get("quality"), h.get("message")]
            for c, v in enumerate(vals):
                self.history_table.setItem(r, c, self.item(v))
        self.history_table.resizeColumnsToContents()
        self.statusBar().showMessage(f"查询到 {len(rows)} 条历史记录")

    def export_history(self) -> None:
        if not self._last_history_rows:
            QMessageBox.information(self, "提示", "没有可导出的数据")
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出历史数据", f"modbus_history_{datetime.now():%Y%m%d_%H%M%S}.csv", "CSV 文件 (*.csv)")
        if path:
            self.db.export_history_csv(self._last_history_rows, path)
            QMessageBox.information(self, "成功", f"已导出：{path}")

    # ---------- Logs ----------
    def _page_logs(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("本地日志"); title.setObjectName("TitleLabel")
        layout.addWidget(title)
        self.log_table = self.make_table(["时间", "级别", "设备ID", "消息"])
        layout.addWidget(self.log_table, 1)
        return w

    def refresh_logs(self) -> None:
        if not hasattr(self, "log_table"):
            return
        rows = self.db.list_logs(500)
        self.log_table.setRowCount(0)
        for lg in rows:
            r = self.log_table.rowCount(); self.log_table.insertRow(r)
            vals = [lg.get("ts"), lg.get("level"), lg.get("device_id"), lg.get("message")]
            for c, v in enumerate(vals):
                self.log_table.setItem(r, c, self.item(v))
        self.log_table.resizeColumnsToContents()

    # ---------- Help ----------
    def _page_help(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("帮助 / 定制")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        self.help_text = QTextEdit(); self.help_text.setReadOnly(True)
        layout.addWidget(self.help_text, 1)
        btns = QHBoxLayout()
        # contact = QPushButton("修改联系方式"); contact.setObjectName("PrimaryButton"); contact.clicked.connect(self.edit_contact)
        # btns.addStretch(); btns.addWidget(contact)
        layout.addLayout(btns)
        return w

    def refresh_help(self) -> None:
        wechat = self.db.get_setting("contact_wechat", "")
        email = self.db.get_setting("contact_email", "")
        text = f"""
<h2>Modbus DataHub 免费版</h2>
<p>这个工具用于 Modbus TCP 设备的基础数据采集、历史保存、手动写入和现场调试。</p>
<h3>免费功能</h3>
<ul>
<li>添加多个设备：IP、端口、站号、超时、读取频率。</li>
<li>自定义采集点：功能码、起始地址、数量、数据类型、字节序、字序、倍率、偏移、单位。</li>
<li>支持触发读取：先读一个地址判断是否满足条件，读取完成后可回写设备。</li>
<li>采集数据本地展示、本地 SQLite 保存、按时间段查询、CSV 导出。</li>
<li>支持手动写线圈/保持寄存器，用于调试。</li>
</ul>
<h3>常见定制方向</h3>
<ul>
<li>采集值写入 MySQL / PostgreSQL / SQL Server / Oracle。</li>
<li>通过 HTTP API / MQTT / OPC UA / WebSocket 推送到 MES、WMS、看板或第三方系统。</li>
<li>上位机与设备交互：扫码触发、工单下发、配方下发、结果回写、NG拦截。</li>
<li>多设备并发采集、断线重连、缓存补传、权限管理、报表看板、安装包授权。</li>
</ul>
<p>基础功能使用问题、现场小修改可以联系交流；复杂对接和项目化需求可按实际情况定制开发。</p>
<p><b>微信：</b>kali_94<br><b>邮箱：</b>fw928723009@qq.com</p>
<p style='color:#93c5fd'>提示：现场写值有风险，使用前请和设备/PLC工程师确认地址、功能码和联锁逻辑。</p>
"""
        self.help_text.setHtml(text)

    def edit_contact(self) -> None:
        dlg = ContactDialog(self, self.db.get_setting("contact_wechat", ""), self.db.get_setting("contact_email", ""))
        if dlg.exec():
            data = dlg.get_data()
            self.db.set_setting("contact_wechat", data["wechat"])
            self.db.set_setting("contact_email", data["email"])
            self.refresh_help()

    def _load_all(self) -> None:
        self.refresh_devices()
        self.refresh_points()
        self.refresh_logs()
        self.refresh_help()

    def closeEvent(self, event) -> None:
        self.stop_polling()
        event.accept()
