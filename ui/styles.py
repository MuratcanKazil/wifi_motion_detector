"""
Uygulama Tema Stilleri — Koyu/Pro Tema
"""

DARK_STYLE = """
/* === ANA PENCERE === */
QMainWindow, QWidget {
    background-color: #0d1117;
    color: #c9d1d9;
    font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    font-size: 12px;
}

/* === HEADER === */
QFrame#header {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #161b22,
        stop:1 #0d1117
    );
    border-bottom: 1px solid #21262d;
}

QLabel#titleLabel {
    color: #f0f6fc;
    font-size: 16px;
    font-weight: bold;
    letter-spacing: 0.5px;
}

QLabel#subtitleLabel {
    color: #8b949e;
    font-size: 13px;
}

/* === PANEL HEADER === */
QFrame#panelHeader {
    background: #161b22;
    border-bottom: 1px solid #21262d;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QLabel#panelTitle {
    color: #c9d1d9;
    font-size: 12px;
    font-weight: bold;
}

/* === PANEL ÇERÇEVE === */
QFrame#leftPanel {
    background: #0d1117;
}

QWidget#locationPanel {
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 10px;
}

/* === BUTONLAR === */
QPushButton#primaryButton {
    background: #1f6feb;
    color: #ffffff;
    border: 1px solid #388bfd44;
    border-radius: 6px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background: #388bfd;
}

QPushButton#primaryButton:pressed {
    background: #1158c7;
}

QPushButton#secondaryButton {
    background: #21262d;
    color: #c9d1d9;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 7px 14px;
    font-size: 12px;
}

QPushButton#secondaryButton:hover {
    background: #30363d;
    border-color: #8b949e;
}

QPushButton#secondaryButton:checked {
    background: #2d333b;
    border-color: #ffa657;
    color: #ffa657;
}

/* === BADGE'LER === */
QLabel#simBadge {
    color: #ffa657;
    background: #2d1e00;
    border: 1px solid #d1810044;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#liveBadge {
    color: #3fb950;
    background: #0f291e;
    border: 1px solid #2ea04344;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#motionBadgeIdle {
    color: #8b949e;
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
}

QLabel#motionBadgeActive {
    color: #f78166;
    background: #2d0f0f;
    border: 1px solid #f7816644;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: bold;
}

/* === SLIDER === */
QSlider::groove:horizontal {
    background: #21262d;
    height: 4px;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: #58a6ff;
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}

QSlider::handle:horizontal:hover {
    background: #79b8ff;
}

QSlider::sub-page:horizontal {
    background: #1f6feb;
    border-radius: 2px;
}

/* === SCROLL BAR === */
QScrollBar:vertical {
    background: #0d1117;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #30363d;
    border-radius: 4px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background: #484f58;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

/* === MATPLOTLIB CANVAS === */
FigureCanvasQTAgg {
    background: #0d1117;
}
"""
