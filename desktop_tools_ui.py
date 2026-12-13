from pathlib import Path
import pypdfium2 as pdfium
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QIcon, QPixmap, QImage
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QAbstractItemView, QFileDialog,
    QMessageBox, QInputDialog,
)
from pdf_tools import merge_pdfs, extract_pages, images_to_pdf, read_pdf, signed


class OrderedFiles(QDialog):
    def __init__(self, parent, title, paths, is_pdf=True, open_tabs=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(720, 520)
        self.setAcceptDrops(True)
        self.is_pdf = is_pdf
        self.open_tabs = list(open_tabs or [])
        self.queue = []
        self._known = set()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        header = QLabel('Marque os arquivos que deseja incluir e arraste (ou use Subir/Descer) para definir a ordem.')
        header.setWordWrap(True)
        header.setStyleSheet('color: #4b5563; font-size: 13px;')
        layout.addWidget(header)

        top_bar = QHBoxLayout()
        top_bar.setSpacing(6)
        add_btn = QPushButton('+ Adicionar arquivos')
        add_btn.clicked.connect(self.add_more)
        top_bar.addWidget(add_btn)

        if self.is_pdf and self.open_tabs:
            tabs_btn = QPushButton('Incluir abas abertas')
            tabs_btn.clicked.connect(self.add_open_tabs)
            top_bar.addWidget(tabs_btn)

        top_bar.addStretch()
        check_all = QPushButton('Marcar todos')
        check_all.clicked.connect(lambda: self.set_all_checked(True))
        top_bar.addWidget(check_all)

        uncheck_all = QPushButton('Desmarcar todos')
        uncheck_all.clicked.connect(lambda: self.set_all_checked(False))
        top_bar.addWidget(uncheck_all)
        layout.addLayout(top_bar)

        self.files = QListWidget()
        self.files.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.files.setIconSize(QSize(72, 90))
        self.files.setDragDropOverwriteMode(False)
        self.files.setSpacing(4)
        self.files.itemChanged.connect(lambda _item: self.update_summary())
        layout.addWidget(self.files, 1)

        self.summary = QLabel('')
        self.summary.setStyleSheet('color: #4f46e5; font-weight: 600; font-size: 12.5px;')
        layout.addWidget(self.summary)

        self.preview_timer = QTimer(self)
        self.preview_timer.timeout.connect(self.preview_next)

        self.append_paths(paths)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        up_btn = QPushButton('Subir')
        up_btn.clicked.connect(lambda: self.move_selected(-1))
        bar.addWidget(up_btn)

        down_btn = QPushButton('Descer')
        down_btn.clicked.connect(lambda: self.move_selected(1))
        bar.addWidget(down_btn)

        remove_btn = QPushButton('Remover marcados')
        remove_btn.clicked.connect(self.remove_checked)
        bar.addWidget(remove_btn)

        bar.addStretch()
        cancel_btn = QPushButton('Cancelar')
        cancel_btn.clicked.connect(self.reject)
        bar.addWidget(cancel_btn)

        self.go = QPushButton('Continuar')
        self.go.setObjectName('primary')
        self.go.clicked.connect(self.confirm)
        bar.addWidget(self.go)
        layout.addLayout(bar)
        self.update_summary()

    def append_paths(self, paths):
        added = False
        for path in paths:
            resolved = str(Path(path).resolve())
            if resolved in self._known:
                continue
            self._known.add(resolved)
            item = QListWidgetItem(Path(path).name, self.files)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsDragEnabled)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setData(Qt.ItemDataRole.UserRole + 1, 0)
            item.setData(Qt.ItemDataRole.UserRole + 2, False)
            item.setToolTip(str(path))
            self.queue.append(item)
            added = True
        if added and not self.preview_timer.isActive():
            self.preview_timer.start(10)
        self.update_summary()

    def add_more(self):
        flt = 'PDF (*.pdf)' if self.is_pdf else 'Imagens (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)'
        more, _ = QFileDialog.getOpenFileNames(self, 'Adicionar arquivos', '', flt)
        if more:
            self.append_paths(more)

    def add_open_tabs(self):
        pdf_paths = [p for p in self.open_tabs if Path(p).suffix.lower() == '.pdf']
        if pdf_paths:
            self.append_paths(pdf_paths)

    def set_all_checked(self, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        self.files.blockSignals(True)
        for i in range(self.files.count()):
            self.files.item(i).setCheckState(state)
        self.files.blockSignals(False)
        self.update_summary()

    def move_selected(self, delta):
        row = self.files.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= self.files.count():
            return
        item = self.files.takeItem(row)
        self.files.insertItem(target, item)
        self.files.setCurrentRow(target)

    def remove_checked(self):
        removed = False
        for i in range(self.files.count() - 1, -1, -1):
            item = self.files.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                path = str(Path(item.data(Qt.ItemDataRole.UserRole)).resolve())
                self._known.discard(path)
                self.files.takeItem(i)
                removed = True
        if not removed and self.files.currentRow() >= 0:
            item = self.files.takeItem(self.files.currentRow())
            self._known.discard(str(Path(item.data(Qt.ItemDataRole.UserRole)).resolve()))
        self.update_summary()

    def update_summary(self):
        total = self.files.count()
        checked_items = [
            self.files.item(i) for i in range(total)
            if self.files.item(i).checkState() == Qt.CheckState.Checked
        ]
        pages = sum(item.data(Qt.ItemDataRole.UserRole + 1) or 0 for item in checked_items)
        has_signed = any(bool(item.data(Qt.ItemDataRole.UserRole + 2)) for item in checked_items)
        if self.is_pdf:
            extra = f' · {pages} página(s)' if pages else ''
            warn = ' · Atenção: há PDF assinado marcado' if has_signed else ''
            self.summary.setText(f'{len(checked_items)} de {total} PDF(s) marcado(s){extra}{warn}')
        else:
            self.summary.setText(f'{len(checked_items)} de {total} imagem(ns) marcada(s)')
        minimum = 2 if self.is_pdf else 1
        self.go.setEnabled(len(checked_items) >= minimum)

    def confirm(self):
        if self.is_pdf and len(self.paths) < 2:
            QMessageBox.information(self, 'Juntar PDFs', 'Marque pelo menos 2 PDFs para juntar.')
            return
        if not self.is_pdf and not self.paths:
            QMessageBox.information(self, 'Imagens para PDF', 'Marque pelo menos 1 imagem.')
            return
        self.accept()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            exts = ('.pdf',) if self.is_pdf else ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff')
            if any(u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in exts for u in event.mimeData().urls()):
                event.acceptProposedAction()

    def dropEvent(self, event):
        exts = ('.pdf',) if self.is_pdf else ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff')
        dropped = [u.toLocalFile() for u in event.mimeData().urls()
                   if u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in exts]
        if dropped:
            self.append_paths(dropped)
            event.acceptProposedAction()

    def preview_next(self):
        if not self.queue:
            self.preview_timer.stop()
            return
        item = self.queue.pop(0)
        path = item.data(Qt.ItemDataRole.UserRole)
        try:
            if Path(path).suffix.lower() == '.pdf':
                doc = pdfium.PdfDocument(path)
                try:
                    page = doc[0]
                    width, height = page.get_size()
                    bitmap = page.render(scale=min(144 / width, 180 / height))
                    image = bitmap.to_pil().convert('RGB')
                    pix = QPixmap.fromImage(
                        QImage(image.tobytes(), image.width, image.height, image.width * 3, QImage.Format.Format_RGB888).copy()
                    )
                    page_count = len(doc)
                finally:
                    doc.close()
                is_signed = False
                try:
                    is_signed = signed(read_pdf(path))
                except Exception:
                    pass
                item.setData(Qt.ItemDataRole.UserRole + 1, page_count)
                item.setData(Qt.ItemDataRole.UserRole + 2, is_signed)
                tag = ' · Assinado (use original sem assinatura)' if is_signed else ''
                item.setText(f'{Path(path).name}  ·  {page_count} pág.{tag}')
            else:
                pix = QPixmap(path).scaled(
                    144, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                item.setData(Qt.ItemDataRole.UserRole + 1, 1)
            item.setIcon(QIcon(pix))
        except Exception:
            item.setText(f'{Path(path).name}  ·  Prévia indisponível')
        self.update_summary()

    @property
    def paths(self):
        return [
            self.files.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.files.count())
            if self.files.item(i).checkState() == Qt.CheckState.Checked
        ]


def save_path(parent, title):
    out, _ = QFileDialog.getSaveFileName(parent, title, '', 'PDF (*.pdf)')
    if out and not out.lower().endswith('.pdf'):
        out += '.pdf'
    return out


def organize(window, mode):
    if window.busy():
        return
    try:
        if mode == 'split':
            if not window.path:
                raise ValueError('Abra o PDF que deseja separar.')
            count = len(read_pdf(window.path).pages)
            pages, ok = QInputDialog.getText(window, 'Separar PDF', f'Páginas desejadas (1 a {count}), por exemplo 1-3,5:')
            if not ok:
                return
            out = save_path(window, 'Salvar páginas em um novo PDF')
            if out:
                window.run_job(lambda: extract_pages(window.path, out, pages), window.load)
            return
        is_pdf = mode == 'merge'
        title = 'Juntar PDFs' if is_pdf else 'Imagens para PDF'
        flt = 'PDF (*.pdf)' if is_pdf else 'Imagens (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)'
        open_tabs = [doc['source'] for doc in getattr(window, 'documents', [])]
        paths, _ = QFileDialog.getOpenFileNames(window, title, '', flt)
        if not paths and not (is_pdf and open_tabs):
            return
        d = OrderedFiles(window, title, paths or open_tabs, is_pdf=is_pdf, open_tabs=open_tabs)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        selected = d.paths
        out = save_path(window, 'Salvar novo PDF')
        if out:
            window.run_job(lambda: (merge_pdfs if is_pdf else images_to_pdf)(selected, out), window.load)
    except Exception as exc:
        QMessageBox.warning(window, 'Documento', str(exc))


def open_scanner(window):
    if not window.busy():
        from windows_scan_ui import ScannerDialog
        dialog = ScannerDialog(window)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            for path in dialog.saved:
                window.load(str(path))
