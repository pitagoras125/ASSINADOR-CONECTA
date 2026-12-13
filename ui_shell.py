"""Interface nativa moderna do Conecta PDF."""
from pathlib import Path
from conversion_ui import convert
from PySide6.QtCore import Qt, QSize, QByteArray, QRectF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPalette
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QGridLayout, QTabBar, QComboBox, QLineEdit, QScrollArea,
    QListWidget, QTextEdit, QDialog, QMenu, QToolButton, QListView,
    QStackedWidget, QSizePolicy,
)

PATHS = {
    'merge': '<rect x="3" y="3" width="11" height="14" rx="2"/><rect x="10" y="7" width="11" height="14" rx="2"/>',
    'split': '<path d="M12 21v-7L4 6m0 5V5h6m2 9 8-8m-6-1h6v6"/>',
    'image': '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8" cy="8" r="1.5"/><path d="m4 17 5-5 3 3 4-6 5 7"/>',
    'scan': '<path d="m4 10 14-7 2 2-14 7M3 14h18v6H3zM16 17h2"/>',
    'rotate': '<path d="M4 11a8 8 0 1 1 2 8M4 4v7h7"/>',
    'pages': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
    'home': '<path d="m3 10 9-7 9 7v10H5V10m4 10v-7h6v7"/>',
    'file': '<path d="M6 3h8l5 5v13H6zM14 3v6h5"/>',
    'folder': '<path d="M3 6h7l2 3h9v11H3z"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v6l4 2"/>',
    'settings': '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    'save': '<path d="M4 3h14l3 3v15H3V3zm3 0v7h10V3M7 21v-7h10v7"/>',
    'print': '<path d="M7 8V3h10v5M7 17H3V9h18v8h-4M7 14h10v7H7z"/><path d="M17 11h1"/>',
    'cert': '<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9h18M7 13h4v4H7zM14 13h4m-4 3h4"/>',
    'user': '<circle cx="12" cy="7" r="4"/><path d="M4 21v-3c0-7 16-7 16 0v3z"/>',
    'cursor': '<path d="M5 3v17l5-5 4 7 3-2-4-7h7z"/>',
    'pen': '<path d="m6 14 10-11 5 5-11 10-7 3zM6 14l4 4M3 21l5-5M14 5l5 5"/>',
    'search': '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
    'left': '<path d="m15 5-7 7 7 7"/>',
    'right': '<path d="m9 5 7 7-7 7"/>',
    'more': '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v7m0-12v2"/>',
}


def icon(name, color='#374151', size=20):
    glyph = PATHS.get(name, PATHS['file'])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.9" '
        f'stroke-linecap="round" stroke-linejoin="round">{glyph}</svg>'
    )
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.GlobalColor.transparent)
    pix.setDevicePixelRatio(2)
    painter = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pix)


STYLE = '''
QWidget { font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; color: #111827; background: transparent; }
QMainWindow, QWidget#surface { background: #f3f4f6; }
QDialog, QMessageBox, QProgressDialog, QFileDialog { background-color: #ffffff; color: #111827; }
QMessageBox QLabel, QDialog QLabel { color: #111827; background: transparent; }
QDialog QLineEdit, QDialog QTextEdit, QDialog QListWidget {
    background-color: #ffffff; color: #111827;
    selection-background-color: #e0e7ff; selection-color: #1e1b4b;
}
QDialog QDialogButtonBox { background: transparent; }
QDialog#signatureDialog { background: transparent; }

QFrame#topbar { background: #ffffff; border-bottom: 1px solid #e5e7eb; }
QLabel#brandTitle { font-size: 15px; font-weight: 700; color: #0f172a; }
QFrame#tabPillWrap { background: #f3f4f6; border-radius: 10px; }
QTabBar::tab {
    background: transparent; color: #6b7280; border: 0; border-radius: 7px;
    padding: 6px 12px; margin: 3px 2px; min-width: 100px; max-width: 210px; font-weight: 500;
}
QTabBar::tab:selected { background: #ffffff; color: #111827; font-weight: 600; }
QTabBar::tab:hover:!selected { color: #111827; background: rgba(255,255,255,0.55); }
QTabBar::close-button { image: url(__CLOSE__); width: 12px; height: 12px; }

QPushButton {
    background: #ffffff; border: 1px solid #e5e7eb; border-radius: 8px;
    padding: 7px 12px; color: #1f2937; font-weight: 500; text-align: center;
}
QPushButton:hover { background: #f9fafb; border-color: #d1d5db; }
QPushButton:focus { border: 2px solid #4f46e5; }
QPushButton:disabled { color: #9ca3af; background: #f3f4f6; border-color: #e5e7eb; }

QPushButton#primary {
    background: #4f46e5; color: #ffffff; border: 0; border-radius: 9px;
    padding: 9px 16px; font-size: 13px; font-weight: 600;
}
QPushButton#primary:hover { background: #4338ca; }
QPushButton#primary:disabled { background: #c7d2fe; color: #ffffff; }

QPushButton#ctaTop {
    background: #111827; color: #ffffff; border: 0; border-radius: 9px;
    padding: 7px 14px; font-size: 13px; font-weight: 600;
}
QPushButton#ctaTop:hover { background: #1f2937; }
QPushButton#ctaTop:disabled { background: #d1d5db; color: #6b7280; }

QPushButton#secondary {
    background: #f3f4f6; color: #111827; border: 1px solid #e5e7eb;
    border-radius: 8px; padding: 8px 13px; font-weight: 600;
}
QPushButton#secondary:hover { background: #e5e7eb; }

QPushButton#headerGhost {
    background: #f9fafb; color: #374151; border: 1px solid #e5e7eb;
    border-radius: 8px; padding: 6px 11px; font-weight: 600; font-size: 12.5px;
}
QPushButton#headerGhost:hover { background: #f3f4f6; color: #111827; }

QPushButton#headerIcon {
    background: #f9fafb; color: #374151; border: 1px solid #e5e7eb;
    border-radius: 8px; padding: 6px 8px;
}
QPushButton#headerIcon:hover { background: #f3f4f6; }

QToolButton#topAction {
    background: transparent; color: #374151; border: 1px solid transparent;
    border-radius: 8px; padding: 6px 9px; font-size: 13px; font-weight: 500;
}
QToolButton#topAction:hover { background: #f3f4f6; color: #111827; }
QToolButton#topAction:disabled { color: #9ca3af; }
QToolButton#topAction::menu-button { border: 0; width: 14px; }

QPushButton#icon {
    border: 0; background: transparent; padding: 4px 8px; border-radius: 6px;
    color: #374151; font-weight: 600; font-size: 14px;
}
QPushButton#icon:hover { background: #f3f4f6; }

QPushButton#tab {
    padding: 8px 10px; border: 1px solid #e5e7eb; border-radius: 8px;
    background: #f9fafb; color: #4b5563; font-weight: 600;
}
QPushButton#tab:checked {
    background: #ffffff; color: #111827; border-color: #4f46e5;
}

QPushButton#details {
    background: #ffffff; border: 1px solid #d1d5db; color: #111827;
    font-weight: 600; padding: 10px; border-radius: 8px;
}

QFrame#pagesPanel { background: #f9fafb; border-right: 1px solid #e5e7eb; }
QLabel#kicker { font-size: 11px; font-weight: 700; color: #6b7280; letter-spacing: 0.6px; }
QLabel#heading { font-size: 18px; font-weight: 700; color: #111827; }
QLabel#muted { color: #6b7280; font-size: 12px; }

QFrame#floatingPill {
    background: rgba(255, 255, 255, 0.96); border: 1px solid #e5e7eb;
    border-radius: 18px;
}

QFrame#searchBar { background: #ffffff; border-bottom: 1px solid #e5e7eb; }
QComboBox, QLineEdit, QSpinBox {
    background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px;
    padding: 6px 10px; color: #111827;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #4f46e5; background: #ffffff; }
QComboBox::drop-down { border: 0; width: 20px; }
QComboBox::down-arrow {
    image: none; border-top: 5px solid #4b5563;
    border-left: 4px solid transparent; border-right: 4px solid transparent; width: 0; height: 0;
}

QScrollArea { border: 0; background: #eef1f5; }
QListWidget { background: #f9fafb; border: 0; outline: 0; }
QListWidget::item { padding: 6px; margin: 4px 6px; border: 2px solid transparent; border-radius: 8px; }
QListWidget::item:selected { background: #eef2ff; border: 2px solid #4f46e5; color: #4338ca; }

QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #cbd5e1; min-height: 32px; border-radius: 4px; }
QScrollBar::handle:vertical:hover { background: #94a3b8; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QTextEdit { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px; }
QMenu { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 8px 18px; border-radius: 6px; }
QMenu::item:selected { background: #eef2ff; color: #4338ca; }

QCheckBox { spacing: 8px; color: #1f2937; }
QSlider::groove:horizontal { height: 5px; background: #e5e7eb; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #4f46e5; border-radius: 2px; }
QSlider::handle:horizontal { background: #ffffff; border: 2px solid #4f46e5; width: 15px; margin: -5px 0; border-radius: 8px; }

QFrame#footerBar { background: #ffffff; border-top: 1px solid #e5e7eb; }
QPushButton#sigBadge {
    border: 0; border-radius: 10px; padding: 2px 9px; font-size: 11px; font-weight: 600;
    background: #f3f4f6; color: #4b5563;
}
'''


def apply_light_palette():
    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: '#ffffff',
        QPalette.ColorRole.WindowText: '#111827',
        QPalette.ColorRole.Base: '#ffffff',
        QPalette.ColorRole.AlternateBase: '#f9fafb',
        QPalette.ColorRole.Text: '#111827',
        QPalette.ColorRole.Button: '#ffffff',
        QPalette.ColorRole.ButtonText: '#111827',
        QPalette.ColorRole.ToolTipBase: '#ffffff',
        QPalette.ColorRole.ToolTipText: '#111827',
        QPalette.ColorRole.Highlight: '#e0e7ff',
        QPalette.ColorRole.HighlightedText: '#1e1b4b',
        QPalette.ColorRole.PlaceholderText: '#6b7280',
        QPalette.ColorRole.Link: '#4f46e5',
    }
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
        for role, color in roles.items():
            palette.setColor(group, role, QColor(color))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor('#9ca3af'))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor('#9ca3af'))
    QApplication.instance().setPalette(palette)


def build_shell(w):
    from inline_preview import DocumentPreview
    apply_light_palette()
    old = w.takeCentralWidget()
    root = QWidget()
    root.setObjectName('surface')
    w.setCentralWidget(root)
    close_path = (Path(__file__).parent / 'assets/close.svg').as_posix()
    w.setStyleSheet(STYLE.replace('__CLOSE__', close_path))

    w.actions = []
    outer = QVBoxLayout(root)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    # 1. Unified Modern Topbar
    topbar = QFrame()
    topbar.setObjectName('topbar')
    topbar.setFixedHeight(54)
    header = QHBoxLayout(topbar)
    header.setContentsMargins(14, 6, 14, 6)
    header.setSpacing(10)

    logo = QLabel()
    logo_pix = QPixmap(str(Path(__file__).parent / 'assets/app_icon.png')).scaled(
        28, 28, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    logo.setPixmap(logo_pix)
    header.addWidget(logo)

    brand_title = QLabel('Conecta PDF')
    brand_title.setObjectName('brandTitle')
    header.addWidget(brand_title)

    sep = QFrame()
    sep.setFrameShape(QFrame.Shape.VLine)
    sep.setFixedHeight(22)
    sep.setStyleSheet('color: #e5e7eb;')
    header.addWidget(sep)

    tab_wrap = QFrame()
    tab_wrap.setObjectName('tabPillWrap')
    tab_layout = QHBoxLayout(tab_wrap)
    tab_layout.setContentsMargins(3, 1, 3, 1)
    tab_layout.setSpacing(2)

    w.tabs = QTabBar()
    w.tabs.setExpanding(False)
    w.tabs.setTabsClosable(True)
    w.tabs.setElideMode(Qt.TextElideMode.ElideMiddle)
    w.tabs.setUsesScrollButtons(True)
    w.tabs.currentChanged.connect(w.switch_tab)
    w.tabs.tabCloseRequested.connect(w.close_tab)
    tab_layout.addWidget(w.tabs)

    add_tab_btn = QPushButton('+')
    add_tab_btn.setObjectName('icon')
    add_tab_btn.setToolTip('Abrir documento em uma nova aba (Ctrl+O)')
    add_tab_btn.setFixedSize(26, 26)
    add_tab_btn.clicked.connect(w.open_pdf)
    tab_layout.addWidget(add_tab_btn)
    w.actions.append(add_tab_btn)
    header.addWidget(tab_wrap, 1)

    commands = [
        ('folder', 'Abrir', w.open_pdf, []),
        ('merge', 'Organizar', w.merge_pdfs, [
            ('Juntar PDFs…', w.merge_pdfs),
            ('Separar PDF…', w.split_pdf),
            ('Alternar miniaturas', lambda: w.pages_panel.setVisible(not w.pages_panel.isVisible())),
            ('Detalhes do documento', w.show_details),
        ]),
        ('file', 'Converter', lambda: convert(w), [
            ('Office para PDF…', lambda: convert(w)),
            ('Imagens para PDF…', w.convert_images),
            ('Exportar PDF…', lambda: convert(w, True)),
        ]),
        ('scan', 'Digitalizar', w.scan_document, []),
        ('search', '', w.toggle_search, []),
    ]
    for symbol, label, callback, extra in commands:
        button = QToolButton()
        button.setObjectName('topAction')
        button.setText(label)
        button.setToolTip(label or 'Pesquisar no documento (Ctrl+F)')
        button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon if label else Qt.ToolButtonStyle.ToolButtonIconOnly
        )
        button.setIcon(icon(symbol, '#374151', 17))
        button.setIconSize(QSize(17, 17))
        button.clicked.connect(callback)
        if extra:
            menu = QMenu(button)
            for action_label, action_callback in extra:
                menu.addAction(action_label, action_callback)
            button.setMenu(menu)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        header.addWidget(button)
        w.actions.append(button)

    batch_button = QPushButton('Em lote')
    batch_button.setObjectName('headerGhost')
    batch_button.setToolTip('Assinar vários PDFs em lote')
    batch_button.setAccessibleName('Assinar em lote')
    batch_button.clicked.connect(w.open_batch)
    header.addWidget(batch_button)
    w.actions.append(batch_button)

    recent_btn = QPushButton()
    recent_btn.setObjectName('headerIcon')
    recent_btn.setIcon(icon('clock', '#374151', 16))
    recent_btn.setToolTip('Documentos recentes')
    recent_btn.clicked.connect(w.recent)
    header.addWidget(recent_btn)
    w.actions.append(recent_btn)

    prefs_btn = QPushButton()
    prefs_btn.setObjectName('headerIcon')
    prefs_btn.setIcon(icon('settings', '#374151', 16))
    prefs_btn.setToolTip('Configurações')
    prefs_btn.clicked.connect(w.preferences)
    header.addWidget(prefs_btn)
    w.actions.append(prefs_btn)

    w.launch = QPushButton('Assinar')
    w.launch.setObjectName('ctaTop')
    w.launch.setIcon(icon('pen', '#ffffff', 16))
    w.launch.clicked.connect(w.open_signing)
    header.addWidget(w.launch)
    w.signature_panel = w.launch
    outer.addWidget(topbar)

    # Search bar (hidden by default)
    w.search_bar = QFrame()
    w.search_bar.setObjectName('searchBar')
    search = QHBoxLayout(w.search_bar)
    search.setContentsMargins(14, 7, 14, 7)
    search.setSpacing(8)
    w.query = QLineEdit()
    w.query.setPlaceholderText('Pesquisar texto no documento…')
    w.query.returnPressed.connect(w.find_text)
    search.addWidget(w.query, 1)
    w.button(search, 'Localizar', w.find_text, 'primary')
    w.button(search, 'Fechar', w.search_bar.hide)
    w.search_bar.hide()
    outer.addWidget(w.search_bar)

    # 2. Main Workspace
    view = QHBoxLayout()
    view.setSpacing(0)
    view.setContentsMargins(0, 0, 0, 0)

    w.pages_panel = QFrame()
    w.pages_panel.setObjectName('pagesPanel')
    w.pages_panel.setFixedWidth(180)
    pages = QVBoxLayout(w.pages_panel)
    pages.setContentsMargins(10, 14, 10, 8)
    pages.setSpacing(8)
    title = QLabel('PÁGINAS')
    title.setObjectName('kicker')
    pages.addWidget(title)

    w.thumbs = QListWidget()
    w.thumbs.setIconSize(QSize(120, 156))
    w.thumbs.setViewMode(QListView.ViewMode.IconMode)
    w.thumbs.setFlow(QListView.Flow.TopToBottom)
    w.thumbs.setWrapping(False)
    w.thumbs.setResizeMode(QListView.ResizeMode.Adjust)
    w.thumbs.setMovement(QListView.Movement.Static)
    w.thumbs.setGridSize(QSize(148, 194))
    w.thumbs.currentRowChanged.connect(w.thumbnail_selected)
    pages.addWidget(w.thumbs)
    view.addWidget(w.pages_panel)

    w.scroll = QScrollArea()
    w.scroll.setWidgetResizable(True)
    w.image = DocumentPreview(w)
    w.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.image.setStyleSheet('background: #eef1f5; color: #6b7280; font-size: 15px;')
    w.scroll.setWidget(w.image)

    # Document stage with floating bottom navigation pill
    stage_container = QWidget()
    stage_grid = QGridLayout(stage_container)
    stage_grid.setContentsMargins(0, 0, 0, 0)
    stage_grid.addWidget(w.scroll, 0, 0)

    floating = QFrame()
    floating.setObjectName('floatingPill')
    pill_layout = QHBoxLayout(floating)
    pill_layout.setContentsMargins(12, 5, 12, 5)
    pill_layout.setSpacing(6)
    w.button(pill_layout, '‹', lambda: w.move(-1), 'icon')
    w.pagination = QLabel('0 / 0')
    w.pagination.setStyleSheet('font-weight: 600; color: #111827; padding: 0 4px;')
    pill_layout.addWidget(w.pagination)
    w.button(pill_layout, '›', lambda: w.move(1), 'icon')

    psep1 = QFrame()
    psep1.setFrameShape(QFrame.Shape.VLine)
    psep1.setFixedHeight(16)
    psep1.setStyleSheet('color: #e5e7eb;')
    pill_layout.addWidget(psep1)

    w.zoom = QComboBox()
    w.zoom.addItems(['Página inteira', 'Ajustar largura', '75%', '100%', '125%', '150%', '200%'])
    w.zoom.setStyleSheet('border: 0; background: transparent; padding: 3px 6px; font-weight: 500;')
    w.zoom.currentTextChanged.connect(w.change_zoom)
    pill_layout.addWidget(w.zoom)

    psep2 = QFrame()
    psep2.setFrameShape(QFrame.Shape.VLine)
    psep2.setFixedHeight(16)
    psep2.setStyleSheet('color: #e5e7eb;')
    pill_layout.addWidget(psep2)

    w.button(pill_layout, 'Girar', w.rotate, 'icon')
    w.button(pill_layout, 'Salvar', w.save_pdf, 'icon')
    w.button(pill_layout, 'Imprimir', w.print_pdf, 'icon')

    stage_grid.addWidget(
        floating, 0, 0,
        Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
    )
    floating.setContentsMargins(0, 0, 0, 14)

    w.workspace = QStackedWidget()
    welcome = QWidget()
    welcome.setObjectName('welcome')
    welcome.setStyleSheet(
        'QWidget#welcome { background: #eef1f5; } '
        'QFrame#welcomeCard { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 18px; } '
        'QFrame#dropZone { background: #f8fafc; border: 2px dashed #c7d2fe; border-radius: 12px; }'
    )
    center = QVBoxLayout(welcome)
    card = QFrame()
    card.setObjectName('welcomeCard')
    card.setFixedWidth(460)
    body = QVBoxLayout(card)
    body.setContentsMargins(32, 30, 32, 30)
    body.setSpacing(14)

    drop_zone = QFrame()
    drop_zone.setObjectName('dropZone')
    dz_layout = QVBoxLayout(drop_zone)
    dz_layout.setContentsMargins(20, 22, 20, 22)
    dz_layout.setSpacing(8)
    emblem = QLabel()
    emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
    emblem.setPixmap(icon('folder', '#4f46e5', 38).pixmap(38, 38))
    dz_layout.addWidget(emblem)
    wtitle = QLabel('Abrir ou arrastar documento')
    wtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
    wtitle.setStyleSheet('font-size: 20px; font-weight: 700; color: #111827;')
    dz_layout.addWidget(wtitle)
    wsub = QLabel('Solte aqui um PDF, imagem (PNG/JPEG) ou XML de NF-e modelo 55.')
    wsub.setWordWrap(True)
    wsub.setAlignment(Qt.AlignmentFlag.AlignCenter)
    wsub.setStyleSheet('color: #6b7280; font-size: 13px;')
    dz_layout.addWidget(wsub)
    body.addWidget(drop_zone)

    buttons = QHBoxLayout()
    buttons.setSpacing(8)
    w.button(buttons, 'Abrir arquivo', w.open_pdf, 'primary')
    w.button(buttons, 'Juntar PDFs', w.merge_pdfs, 'secondary')
    w.button(buttons, 'Recentes', w.recent)
    body.addLayout(buttons)
    center.addWidget(card, 0, Qt.AlignmentFlag.AlignCenter)

    w.workspace.addWidget(welcome)
    w.workspace.addWidget(stage_container)
    view.addWidget(w.workspace, 1)
    outer.addLayout(view, 1)

    # Method Picker Dialog
    w.method_picker = QDialog(w)
    w.method_picker.setWindowTitle('Assinar documento')
    pick_layout = QVBoxLayout(w.method_picker)
    pick_layout.setContentsMargins(24, 22, 24, 24)
    pick_layout.setSpacing(14)
    pick_title = QLabel('Como deseja assinar?')
    pick_title.setObjectName('heading')
    pick_layout.addWidget(pick_title)
    picker = QHBoxLayout()
    picker.setSpacing(12)
    pick_layout.addLayout(picker)
    for button, label in [(w.cert_choice, 'Certificado digital'), (w.cpf_choice, 'CPF')]:
        button.setText(label)
        button.setIcon(icon('cert' if button is w.cert_choice else 'user', '#4f46e5', 24))
        button.setIconSize(QSize(24, 24))
        button.setMinimumSize(180, 68)
        picker.addWidget(button)

    # Signer Dialog
    w.dialog = QDialog(w)
    w.dialog.setWindowTitle('Assinar documento')
    w.dialog.setModal(True)
    layout = QVBoxLayout(w.dialog)
    layout.setContentsMargins(24, 20, 24, 20)
    layout.setSpacing(10)
    w.cert_heading.setText('Certificados instalados no Windows')
    w.refresh.setText('Atualizar lista')
    w.certs.setWordWrap(True)
    w.certs.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    w.certs.setMinimumHeight(160)
    w.certs.setStyleSheet(
        'QListWidget { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 4px; } '
        'QListWidget::item { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 2px; color: #111827; } '
        'QListWidget::item:selected { background: #eef2ff; color: #1e1b4b; border: 1.5px solid #4f46e5; }'
    )
    w.signer_heading = QLabel()
    w.signer_heading.setObjectName('heading')
    heading_row = QHBoxLayout()
    credential = QLabel()
    credential.setPixmap(icon('cert', '#4f46e5', 32).pixmap(32, 32))
    heading_row.addWidget(credential)
    heading_row.addWidget(w.signer_heading, 1)
    layout.addLayout(heading_row)
    w.dialog.setMinimumWidth(440)
    w.form.layout().setContentsMargins(0, 6, 0, 6)
    layout.addWidget(w.form)

    actions = QHBoxLayout()
    w.sign_options = QToolButton()
    w.sign_options.setIcon(icon('settings', '#6b7280', 17))
    w.sign_options.setToolTip('Opções avançadas de assinatura')
    w.sign_options.setAccessibleName('Opções de assinatura')
    w.sign_options.setCheckable(True)
    w.sign_options.toggled.connect(lambda checked: w.update_mode())
    actions.addWidget(w.sign_options)
    actions.addStretch()
    w.sign.setText('Assinar')
    w.sign.setObjectName('primary')
    cancel = QPushButton('Cancelar')
    cancel.clicked.connect(w.dialog.reject)
    actions.addWidget(cancel)
    actions.addWidget(w.sign)
    layout.addLayout(actions)

    for dialog in (w.method_picker, w.dialog):
        dialog.setStyleSheet(
            'QDialog { background: #ffffff; } '
            'QLabel#heading { font-size: 20px; font-weight: 700; color: #111827; } '
            'QPushButton { border-radius: 8px; padding: 8px 14px; } '
            'QPushButton#primary { background: #4f46e5; color: #ffffff; border: 0; font-weight: 600; }'
        )

    # 3. Slim Footer
    footer = QFrame()
    footer.setObjectName('footerBar')
    footer.setFixedHeight(30)
    bottom = QHBoxLayout(footer)
    bottom.setContentsMargins(14, 2, 14, 2)
    bottom.setSpacing(10)
    w.label = QLabel('Processamento local')
    w.label.setObjectName('muted')
    bottom.addWidget(w.label, 1)

    w.sig_badge = QPushButton('Nenhum documento')
    w.sig_badge.setObjectName('sigBadge')
    w.sig_badge.setCursor(Qt.CursorShape.PointingHandCursor)
    w.sig_badge.clicked.connect(w.show_details)
    w.sig_badge.hide()
    bottom.addWidget(w.sig_badge)

    credit = QLabel('Avante Sistemas Ltda • CNPJ 54.713.453/0001-94')
    credit.setStyleSheet('font-size: 11px; font-weight: 500; color: #6b7280;')
    credit.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    bottom.addWidget(credit)
    outer.addWidget(footer)

    # Document Details Dialog
    w.details_dialog = QDialog(w)
    w.details_dialog.setWindowTitle('Detalhes do documento')
    w.details_dialog.resize(650, 480)
    d = QVBoxLayout(w.details_dialog)
    d.setContentsMargins(20, 18, 20, 18)
    d.setSpacing(10)
    w.audit_desc = QLabel('Abra um PDF ou XML de NF-e modelo 55.')
    w.audit_desc.setWordWrap(True)
    d.addWidget(w.audit_desc)
    w.status = QLabel('Assinatura: não verificada')
    w.status.setWordWrap(True)
    d.addWidget(w.status)
    w.detected = QLabel('Assinaturas')
    d.addWidget(w.detected)
    w.report = QTextEdit()
    w.report.setReadOnly(True)
    d.addWidget(w.report, 1)
    drow = QHBoxLayout()
    w.button(drow, 'Verificar assinaturas', w.verify, 'primary')
    w.button(drow, 'Conferir no VALIDAR ITI ↗', lambda: w.open_url('https://validar.iti.gov.br/'))
    d.addLayout(drow)

    w.inline_signing = True
    w.visible.toggled.connect(w.image.update)
    w.name.textChanged.connect(w.image.invalidate_seal)
    w.mode.currentIndexChanged.connect(w.image.invalidate_seal)
    w.update_mode()
    w.form.show()
    w.sign.show()
    w.signature_panel.setEnabled(False)
    old.deleteLater()
    return root
