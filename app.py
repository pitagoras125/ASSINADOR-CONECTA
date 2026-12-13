"""Conecta PDF 1.5 — leitor PDF, NF-e 55 e assinador digital."""
import sys, tempfile
from pathlib import Path
from PySide6.QtCore import Qt, QSettings, QSize, QUrl, QTimer, QPoint
from PySide6.QtGui import QIcon, QImage, QPixmap, QPainter, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QFrame, QListWidget, QListWidgetItem, QFileDialog, QMessageBox, QDialog,
    QGraphicsBlurEffect,
)
from legacy_ui import Window as SigningWindow
import pypdfium2 as pdfium


class Window(SigningWindow):
    def __init__(self):
        args = sys.argv[:]
        sys.argv = sys.argv[:1]
        self.ready = False
        super().__init__()
        sys.argv = args
        self.setWindowTitle('Conecta PDF')
        self.resize(1450, 900)
        self.setMinimumSize(1120, 700)
        self.settings = QSettings('Conecta', 'Assinador')
        self.temp = tempfile.TemporaryDirectory(prefix='conecta-')
        self.documents = []
        self.active = -1
        self.zoom_factor = None
        self.rotation = 0
        self.search_cursor = (-1, -1)
        self._thumb_queue = []
        self._thumb_token = 0
        self.setAcceptDrops(True)

        from ui_shell import build_shell
        self.fit_page = True
        root = build_shell(self)
        self.blur = QGraphicsBlurEffect()
        self.blur.setEnabled(False)
        self.blur.setBlurRadius(3)
        root.setGraphicsEffect(self.blur)
        self.dialog.setFixedWidth(462)
        self.ready = True
        self.home()
        self.birth.setInputMask('00/00/0000;_')

        from update_ui import Updates
        self.updates = Updates(self)

        shortcuts = [
            ('Ctrl+O', self.open_pdf),
            ('Ctrl+S', self.save_pdf),
            ('Ctrl+P', self.print_pdf),
            ('Ctrl+F', self.toggle_search),
            ('Ctrl+M', self.merge_pdfs),
            ('Ctrl+W', lambda: self.close_tab(self.tabs.currentIndex()) if self.active >= 0 else None),
            ('Ctrl++', lambda: self.step_zoom(1)),
            ('Ctrl+=', lambda: self.step_zoom(1)),
            ('Ctrl+-', lambda: self.step_zoom(-1)),
            ('Escape', lambda: self.search_bar.hide() if self.search_bar.isVisible() else None),
        ]
        for seq, fn in shortcuts:
            QShortcut(QKeySequence(seq), self, activated=fn)

        for path in args[1:]:
            if not path.startswith('-'):
                self.load(path)

    def step_zoom(self, delta):
        if not self.pdf:
            return
        idx = self.zoom.currentIndex()
        nxt = max(0, min(self.zoom.count() - 1, idx + delta))
        if nxt != idx:
            self.zoom.setCurrentIndex(nxt)

    def toggle_search(self):
        self.search_bar.show()
        self.query.setFocus()
        self.query.selectAll()

    def show_details(self):
        if not self.report.toPlainText() and self.active >= 0:
            doc = self.documents[self.active]
            text = 'Arquivo: ' + doc['source']
            if doc['meta']:
                text += '\n\nNF-e modelo 55. XML original preservado.\nAssinatura do XML e situação atual na SEFAZ não verificadas.'
            else:
                text += '\n\nClique em Verificar assinaturas para conferir a integridade criptográfica.'
            self.report.setPlainText(text)
        self.details_dialog.show()
        self.details_dialog.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if getattr(self, 'ready', False) and self.pdf:
            QTimer.singleShot(80, lambda: self.render() if self.pdf else None)

    def button(self, layout, text, callback, style=None):
        b = QPushButton(text)
        b.clicked.connect(callback)
        if style:
            b.setObjectName(style)
        layout.addWidget(b)
        self.actions.append(b)
        return b

    def busy(self):
        return bool(self.job and self.job.isRunning())

    def open_url(self, url):
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))

    def home(self):
        if self.pdf:
            return
        self.workspace.setCurrentIndex(0)
        self.image.setText(
            'Seus documentos, em um só lugar\n\n'
            'Arraste um PDF, imagem ou XML de NF-e modelo 55\nou clique em Abrir para começar.'
        )

    def preferences(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Configurações')
        dialog.setMinimumWidth(460)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        title = QLabel('Configurações do Conecta PDF')
        title.setObjectName('heading')
        layout.addWidget(title)

        info = QLabel(
            'Conecta PDF 1.5\n'
            'Avante Sistemas Ltda • CNPJ 54.713.453/0001-94\n\n'
            'Todos os documentos são processados localmente no seu computador. '
            'O modo CPF gera registro declaratório com selo técnico local.'
        )
        info.setWordWrap(True)
        info.setStyleSheet('color: #4b5563; line-height: 1.45;')
        layout.addWidget(info)

        card = QFrame()
        card.setStyleSheet('QFrame { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 10px; }')
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 14, 14, 14)
        cl.setSpacing(8)

        auto = self.settings.value('automatic_updates', True, type=bool)
        btn_updates = QPushButton('Verificar atualizações agora')
        btn_updates.setObjectName('primary')
        btn_updates.clicked.connect(lambda: (dialog.accept(), self.updates.check(manual=True)))
        cl.addWidget(btn_updates)

        btn_toggle = QPushButton('Desativar atualizações automáticas' if auto else 'Ativar atualizações automáticas')
        btn_toggle.clicked.connect(lambda: (
            self.settings.setValue('automatic_updates', not auto),
            dialog.accept(),
        ))
        cl.addWidget(btn_toggle)

        btn_clear = QPushButton('Limpar histórico de documentos recentes')
        btn_clear.clicked.connect(lambda: (self.settings.remove('recent'), dialog.accept()))
        cl.addWidget(btn_clear)

        btn_default = QPushButton('Definir como leitor padrão no Windows')
        btn_default.setEnabled(sys.platform == 'win32')
        btn_default.clicked.connect(lambda: self.open_url('ms-settings:defaultapps'))
        cl.addWidget(btn_default)
        layout.addWidget(card)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton('Fechar')
        close_btn.clicked.connect(dialog.reject)
        close_row.addWidget(close_btn)
        layout.addLayout(close_row)
        dialog.exec()

    def recent(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Documentos recentes')
        dialog.resize(640, 380)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        hint = QLabel('Dê um duplo clique em um arquivo para abrir:')
        hint.setStyleSheet('color: #4b5563;')
        layout.addWidget(hint)
        lst = QListWidget()
        layout.addWidget(lst)
        for p in self.settings.value('recent', [], type=list):
            lst.addItem(p)
        lst.itemDoubleClicked.connect(lambda item: (dialog.accept(), self.load(item.text())))
        dialog.exec()

    def open_batch(self):
        from ui_features import BatchFilesDialog
        dialog = BatchFilesDialog(self, self.batch_paths, self.placements)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.paths:
            self.load(dialog.paths[0])
            self.batch_paths = dialog.paths
            self.placements = dialog.placements
            self.label.setText(f'{len(self.batch_paths)} PDFs no lote')
            self.audit_desc.setText(
                'Lote preparado. Escolha o método de assinatura. '
                'PDFs já assinados recebem comprovantes separados no modo CPF.'
            )

    def merge_pdfs(self):
        from desktop_tools_ui import organize
        organize(self, 'merge')

    def split_pdf(self):
        from desktop_tools_ui import organize
        organize(self, 'split')

    def convert_images(self):
        from desktop_tools_ui import organize
        organize(self, 'images')

    def scan_document(self):
        from desktop_tools_ui import open_scanner
        open_scanner(self)

    def open_pdf(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, 'Abrir documentos', '',
            'Documentos (*.pdf *.xml *.png *.jpg *.jpeg)'
        )
        self.batch_paths = []
        for p in paths:
            self.load(p)

    def load(self, p):
        if not getattr(self, 'ready', False):
            return
        if self.busy():
            return
        source = Path(p).resolve()
        for i, doc in enumerate(self.documents):
            if doc['source'] == str(source):
                self.tabs.setCurrentIndex(i)
                self.activate(i)
                return
        try:
            if source.suffix.lower() not in ('.pdf', '.xml', '.png', '.jpg', '.jpeg'):
                raise ValueError('Escolha um PDF, imagem PNG/JPEG ou XML modelo 55.')
            meta = None
            path = str(source)
            if source.suffix.lower() == '.xml':
                from nfe import render_nfe
                import uuid
                path = str(Path(self.temp.name) / (uuid.uuid4().hex + '.pdf'))
                meta = render_nfe(source, path)
            elif source.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                from PIL import Image
                from reportlab.pdfgen.canvas import Canvas
                from uuid import uuid4
                with Image.open(source) as image:
                    dpi = image.info.get('dpi') or (96, 96)
                    size = tuple(pixels * 72 / max(1, resolution) for pixels, resolution in zip(image.size, dpi))
                path = str(Path(self.temp.name) / (uuid4().hex + '.pdf'))
                preview = Canvas(path, pagesize=size)
                preview.drawImage(str(source), 0, 0, *size)
                preview.showPage()
                preview.save()
            candidate = pdfium.PdfDocument(path)
            if not len(candidate):
                candidate.close()
                raise ValueError('PDF sem páginas.')
            candidate.close()
            self.documents.append(dict(source=str(source), path=path, meta=meta, page=0))
            self.tabs.blockSignals(True)
            index = self.tabs.addTab((source.stem[:17] + '…' + source.suffix) if len(source.name) > 26 else source.name)
            self.tabs.setTabToolTip(index, str(source))
            self.tabs.blockSignals(False)
            self.tabs.setCurrentIndex(index)
            self.activate(index)
            if not str(source).startswith(self.temp.name):
                rec = [str(source)] + [x for x in self.settings.value('recent', [], type=list) if x != str(source)]
                self.settings.setValue('recent', rec[:15])
        except Exception as exc:
            QMessageBox.warning(self, 'Não foi possível abrir', str(exc))

    def switch_tab(self, index):
        if self.busy():
            self.tabs.blockSignals(True)
            self.tabs.setCurrentIndex(self.active)
            self.tabs.blockSignals(False)
            return
        self.activate(index)

    def _update_sig_badge(self, path, meta):
        if not hasattr(self, 'sig_badge'):
            return
        if meta:
            self.sig_badge.setText('NF-e XML')
            self.sig_badge.setStyleSheet('background: #eff6ff; color: #1d4ed8; border-radius: 10px; padding: 2px 9px; font-size: 11px; font-weight: 600;')
            self.sig_badge.show()
            return
        try:
            from pdf_tools import read_pdf, signed
            is_signed = signed(read_pdf(path))
            if is_signed:
                self.sig_badge.setText('✓ Assinado')
                self.sig_badge.setStyleSheet('background: #ecfdf5; color: #059669; border-radius: 10px; padding: 2px 9px; font-size: 11px; font-weight: 600;')
            else:
                self.sig_badge.setText('Sem assinatura')
                self.sig_badge.setStyleSheet('background: #f3f4f6; color: #4b5563; border-radius: 10px; padding: 2px 9px; font-size: 11px; font-weight: 600;')
            self.sig_badge.show()
        except Exception:
            self.sig_badge.hide()

    def _pump_thumbs(self, token):
        if token != self._thumb_token or not self.pdf:
            return
        for _ in range(8):
            if not self._thumb_queue:
                return
            i = self._thumb_queue.pop(0)
            if i >= len(self.pdf) or i >= self.thumbs.count():
                continue
            page = self.pdf[i]
            bitmap = page.render(scale=112 / page.get_width())
            pil = bitmap.to_pil().convert('RGB')
            im = QImage(pil.tobytes(), pil.width, pil.height, pil.width * 3, QImage.Format.Format_RGB888).copy()
            self.thumbs.item(i).setIcon(QIcon(QPixmap.fromImage(im)))
            bitmap.close()
            page.close()
        if self._thumb_queue:
            QTimer.singleShot(15, lambda t=token: self._pump_thumbs(t))

    def activate(self, index):
        if index < 0 or index >= len(self.documents):
            return
        if 0 <= self.active < len(self.documents):
            self.documents[self.active]['page'] = self.page
        if self.pdf:
            self.pdf.close()
        self.active = index
        doc = self.documents[index]
        self.path = doc['path']
        self.pdf = pdfium.PdfDocument(self.path)
        self.pdf.init_forms()
        self.page = min(doc['page'], len(self.pdf) - 1)
        self.rotation = 0
        self.search_cursor = (-1, -1)
        self.status.setStyleSheet('')
        self.status.setText('Assinatura: não verificada')
        self.detected.setText('Assinaturas')
        self.report.clear()
        self.batch_paths = []
        if doc['meta']:
            self.audit_desc.setText('NF-e • Modelo 55\nXML original preservado')
            self.label.setText('DANFE gerado a partir do XML — ' + Path(doc['source']).name)
        else:
            self.audit_desc.setText('Documento PDF\nArquivo original preservado')
        self._update_sig_badge(self.path, doc['meta'])

        self._thumb_token += 1
        token = self._thumb_token
        self._thumb_queue = []
        self.thumbs.blockSignals(True)
        self.thumbs.clear()
        limit = min(len(self.pdf), 150)
        for i in range(len(self.pdf)):
            item = QListWidgetItem(str(i + 1))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.thumbs.addItem(item)
            if i < limit:
                self._thumb_queue.append(i)
        self.thumbs.setCurrentRow(self.page)
        self.thumbs.blockSignals(False)
        self.render()
        if self._thumb_queue:
            self._pump_thumbs(token)

    def close_tab(self, index):
        if self.busy():
            return
        if self.pdf:
            self.pdf.close()
            self.pdf = None
        self._thumb_token += 1
        self._thumb_queue = []
        self.documents.pop(index)
        self.active = -1
        self.tabs.blockSignals(True)
        self.tabs.removeTab(index)
        self.tabs.blockSignals(False)
        if self.documents:
            self.activate(self.tabs.currentIndex())
        else:
            self.path = None
            self.signature_panel.setEnabled(False)
            self.image.cache_key = None
            self.thumbs.clear()
            self.pagination.setText('0 / 0')
            self.image.clear()
            self.report.clear()
            self.audit_desc.setText('Abra um PDF ou XML.')
            self.status.setText('Nenhum documento aberto')
            if hasattr(self, 'sig_badge'):
                self.sig_badge.hide()
            self.home()

    def thumbnail_selected(self, row):
        if self.pdf and row >= 0:
            self.page = row
            self.render()

    def change_zoom(self, text):
        self.fit_page = text == 'Página inteira'
        self.zoom_factor = None if text in ('Ajustar largura', 'Página inteira') else int(text.rstrip('%')) / 100
        if self.pdf:
            self.render()

    def rotate(self):
        self.rotation = (self.rotation + 90) % 360
        if self.pdf:
            self.render()

    def render(self):
        if not self.pdf:
            return
        self.workspace.setCurrentIndex(1)
        page = self.pdf[self.page]
        width = page.get_height() if self.rotation % 180 else page.get_width()
        height = page.get_width() if self.rotation % 180 else page.get_height()
        fit_width = (self.scroll.viewport().width() - 34) / width
        scale = self.zoom_factor or max(
            .15, min(2.0, fit_width, (self.scroll.viewport().height() - 30) / height if self.fit_page else 2.0)
        )
        bitmap = page.render(scale=scale, rotation=self.rotation, draw_annots=True)
        pil = bitmap.to_pil().convert('RGB')
        im = QImage(pil.tobytes(), pil.width, pil.height, pil.width * 3, QImage.Format.Format_RGB888).copy()
        self.image.setPixmap(QPixmap.fromImage(im))
        bitmap.close()
        page.close()
        self.image.sync()
        self.pagination.setText(f'{self.page + 1} / {len(self.pdf)}')
        self.thumbs.blockSignals(True)
        self.thumbs.setCurrentRow(self.page)
        self.thumbs.blockSignals(False)
        name = Path(self.documents[self.active]['source']).name if self.active >= 0 else Path(self.path).name
        self.label.setText(name + '  •  ' + str(len(self.pdf)) + ' página(s)  •  Processamento local')

    def find_text(self):
        if not self.pdf or not self.query.text().strip():
            return
        needle = self.query.text().casefold()
        start = self.search_cursor[0] + 1 if self.search_cursor[1] == needle else self.page
        for offset in range(len(self.pdf)):
            i = (start + offset) % len(self.pdf)
            page = self.pdf[i]
            text = page.get_textpage()
            content = text.get_text_range()
            text.close()
            page.close()
            if needle in content.casefold():
                self.page = i
                self.search_cursor = (i, needle)
                self.render()
                self.label.setText(f'Texto encontrado na página {i + 1}.')
                return
        QMessageBox.information(self, 'Pesquisa', 'Texto não encontrado. PDFs digitalizados podem precisar de OCR.')

    def output_source(self):
        return self.documents[self.active]['source'] if self.active >= 0 else self.path

    def save_pdf(self):
        if not self.path:
            return
        doc = self.documents[self.active]
        suggestion = Path(doc['source']).stem + '.pdf'
        out, _ = QFileDialog.getSaveFileName(self, 'Salvar cópia PDF', str(Path(doc['source']).parent / suggestion), 'PDF (*.pdf)')
        if not out:
            return
        if not out.lower().endswith('.pdf'):
            out += '.pdf'
        try:
            if Path(out).exists():
                raise ValueError('Escolha um nome novo. Os arquivos existentes são preservados.')
            with open(out, 'xb') as f:
                f.write(Path(self.path).read_bytes())
            self.label.setText('Cópia salva: ' + out)
        except Exception as exc:
            QMessageBox.warning(self, 'Salvar PDF', str(exc))

    def print_pdf(self):
        if not self.pdf:
            return
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        painter = QPainter()
        if not painter.begin(printer):
            QMessageBox.warning(self, 'Impressão', 'Não foi possível iniciar a impressora.')
            return
        try:
            first = max(0, printer.fromPage() - 1)
            last = min(len(self.pdf), printer.toPage() or len(self.pdf))
            for i in range(first, last):
                if i > first:
                    printer.newPage()
                page = self.pdf[i]
                bitmap = page.render(scale=2.5, draw_annots=True)
                pil = bitmap.to_pil().convert('RGB')
                im = QImage(pil.tobytes(), pil.width, pil.height, pil.width * 3, QImage.Format.Format_RGB888).copy()
                rect = printer.pageRect(QPrinter.Unit.DevicePixel).toRect()
                size = im.size().scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
                rect.setSize(size)
                painter.drawImage(rect, im)
                bitmap.close()
                page.close()
        finally:
            painter.end()

    def update_mode(self):
        super().update_mode()
        if not getattr(self, 'inline_signing', False):
            return
        self.options.hide()
        self.source.setVisible(self.signing_mode() != 2)
        self.visible.show()
        self.position.hide()
        self.coords.hide()
        self.mouse_button.setText('Posição e repetição em outras páginas')
        self.info.setStyleSheet('font-size: 11px; color: #4b5563; background: transparent; padding: 3px;')
        self.form.show()
        self.sign.show()
        if hasattr(self, 'sign_options'):
            advanced = self.sign_options.isChecked()
            self.source.setVisible(advanced and self.signing_mode() != 2)
            self.visible.setVisible(advanced)
            self.refresh.setVisible(advanced and self.signing_mode() == 0)
            self.mouse_button.setVisible(advanced)
            self.info.setVisible(advanced or self.signing_mode() == 2)

    def open_signing(self):
        if self.busy():
            return
        if not self.path:
            QMessageBox.information(self, 'Abrir documento', 'Abra um PDF ou XML antes de assinar.')
            return
        self.method_picker.open()

    def select_method(self, index):
        if not getattr(self, 'inline_signing', False):
            return super().select_method(index)
        if not self.path or self.busy():
            return
        self.method_picker.accept()
        self.mode.setCurrentIndex(index)
        self.cert_choice.setChecked(index == 0)
        self.cpf_choice.setChecked(index == 1)
        self.update_mode()
        self.rotation = 0
        self.render()
        if self.batch_paths:
            self.show_signer()
            return
        self.image.begin_selection()
        self.statusBar().showMessage('Arraste na página para marcar a área da assinatura. Esc para cancelar.')

    def open_method(self, method):
        self.select_method(method)

    def show_signer(self):
        self.statusBar().clearMessage()
        self.dialog.setWindowTitle('Selecionar certificado' if self.mode.currentIndex() == 0 else 'Assinar com CPF')
        self.signer_heading.setText('Escolher certificado' if self.mode.currentIndex() == 0 else 'Identificação do assinante')
        self.sign_options.setChecked(False)
        self.update_mode()
        self.position.hide()
        self.dialog.adjustSize()
        self.dialog.open()
        self.dialog.move(self.mapToGlobal(QPoint(
            max(0, self.width() - self.dialog.width() - 28),
            max(0, (self.height() - self.dialog.height()) // 2),
        )))
        if self.signing_mode() == 0 and sys.platform == 'win32' and not self.busy():
            self.refresh_certs()

    def sign_document(self):
        if self.busy():
            return
        if self.signing_mode() == 2 and self.path and not self.batch_paths:
            from engine import inspect_pdf
            try:
                is_signed = bool(inspect_pdf(self.path))
            except Exception as exc:
                QMessageBox.warning(self, 'Documento', str(exc))
                return
            if is_signed:
                out, _ = QFileDialog.getSaveFileName(
                    self, 'Salvar comprovante separado',
                    str(Path(self.documents[self.active]['source']).with_suffix('')) + '_comprovante_cpf.pdf',
                    'PDF (*.pdf)'
                )
                if not out:
                    return
                if not out.lower().endswith('.pdf'):
                    out += '.pdf'
                from cpf_protected import make_protected_declaration
                source = self.path
                name = self.name.text()
                cpf = self.cpf.text()
                birth = self.birth.text()
                self.dialog.hide()

                def complete(_results):
                    self.name.clear()
                    self.cpf.clear()
                    self.birth.clear()
                    self.report.setPlainText(
                        'Comprovante salvo em:\n' + out +
                        '\n\nOriginal preservado byte a byte.\nSHA-256: ' +
                        __import__('hashlib').sha256(Path(source).read_bytes()).hexdigest() +
                        '\n\nIdentidade não autenticada. Comprovante protegido por selo técnico local autoassinado.'
                    )
                    self.status.setText('Comprovante por CPF criado')

                self.run_job(lambda: make_protected_declaration(source, out, name, cpf, birth), complete)
                return
        super().sign_document()

    def show_report(self, results):
        super().show_report(results)
        self.show_details()
        if any('SELO LOCAL' in r.get('signer', '') for r in results):
            self.audit_desc.setText(
                'Há selo técnico local de integridade. Ele não autentica o CPF nem representa certificado ICP-Brasil. '
                'A integridade matemática é verificada separadamente da identidade.'
            )

    def run_job(self, operation, callback):
        def complete(result):
            self.job.wait()
            callback(result)
        self.signature_panel.setEnabled(False)
        self.tabs.setEnabled(False)
        for btn in getattr(self, 'actions', []):
            btn.setEnabled(False)
        super().run_job(operation, complete)

    def finished(self):
        super().finished()
        self.tabs.setEnabled(True)
        for btn in getattr(self, 'actions', []):
            btn.setEnabled(True)
        self.signature_panel.setEnabled(bool(self.path))

    def dragEnterEvent(self, event):
        if (not self.busy() and event.mimeData().hasUrls()
                and all(u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in ('.pdf', '.xml', '.png', '.jpg', '.jpeg')
                        for u in event.mimeData().urls())):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if not self.busy():
            for u in event.mimeData().urls():
                self.load(u.toLocalFile())
            event.acceptProposedAction()

    def closeEvent(self, event):
        if self.busy():
            event.ignore()
            return
        if hasattr(self, 'updates') and self.updates.worker and self.updates.worker.isRunning():
            self.updates.close_requested = True
            self.statusBar().showMessage('Concluindo a verificação de atualização antes de fechar…')
            event.ignore()
            return
        if hasattr(self, 'updates') and not self.updates.install_on_exit():
            event.ignore()
            return
        if self.pdf:
            self.pdf.close()
            self.pdf = None
        self.temp.cleanup()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Conecta.AssinadorConecta')
    window = Window()
    if len(sys.argv) == 3 and sys.argv[1] == '--print':
        if window.pdf:
            window.print_pdf()
        window.close()
    else:
        window.show()
        sys.exit(app.exec())
