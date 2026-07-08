APP_QSS = """
* {
    font-family: "Microsoft YaHei", "Segoe UI", Arial;
    font-size: 13px;
}
QMainWindow, QWidget {
    background: #0f172a;
    color: #e5e7eb;
}
#Sidebar {
    background: #111827;
    border-right: 1px solid #1f2937;
}
#TitleLabel {
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
}
#SubTitleLabel {
    color: #94a3b8;
}
QPushButton {
    background: #1f2937;
    color: #e5e7eb;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 12px;
}
QPushButton:hover { background: #334155; }
QPushButton:pressed { background: #475569; }
QPushButton#PrimaryButton {
    background: #2563eb;
    border: 1px solid #3b82f6;
    color: white;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover { background: #1d4ed8; }
QPushButton#DangerButton {
    background: #7f1d1d;
    border: 1px solid #991b1b;
}
QPushButton#GhostButton {
    background: transparent;
    border: 1px solid #334155;
    text-align: left;
}
QPushButton#GhostButton:checked {
    background: #1e293b;
    border-left: 4px solid #60a5fa;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QDateTimeEdit {
    background: #020617;
    color: #e5e7eb;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 6px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus, QDateTimeEdit:focus {
    border: 1px solid #60a5fa;
}
QGroupBox {
    border: 1px solid #334155;
    border-radius: 10px;
    margin-top: 12px;
    padding: 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #bfdbfe;
}
QTableWidget {
    background: #020617;
    alternate-background-color: #0b1120;
    border: 1px solid #1f2937;
    border-radius: 8px;
    gridline-color: #1f2937;
    selection-background-color: #1d4ed8;
}
QHeaderView::section {
    background: #111827;
    color: #cbd5e1;
    border: 0;
    border-right: 1px solid #1f2937;
    padding: 8px;
    font-weight: 600;
}
QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; }
QTabBar::tab { background: #111827; padding: 8px 12px; border: 1px solid #334155; }
QTabBar::tab:selected { background: #1e293b; color: #bfdbfe; }
QCheckBox { spacing: 8px; }
QScrollBar:vertical { background: #0f172a; width: 10px; }
QScrollBar::handle:vertical { background: #334155; border-radius: 5px; }
QStatusBar { background: #020617; color: #94a3b8; }
"""
