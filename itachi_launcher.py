"""Native desktop host: bundled Chromium, local backend, deterministic shutdown."""
from __future__ import annotations
import argparse
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import socket
import sys
import threading
import time
import urllib.request

os.environ['ITACHI_DESKTOP'] = '1'


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--smoke-test', metavar='REPORT', help='Run isolated UI diagnostics and exit')
    args = parser.parse_args()
    from core.config import ROOT_DIR, DB_PATH, BUNDLE_DIR
    ROOT_DIR.mkdir(parents=True, exist_ok=True)
    logs = ROOT_DIR / 'logs'
    logs.mkdir(exist_ok=True)
    handler = RotatingFileHandler(logs / 'desktop.log', maxBytes=2_000_000, backupCount=3, encoding='utf-8')
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    from PySide6.QtCore import QUrl, QTimer, QLockFile
    from PySide6.QtGui import QIcon, QDesktopServices
    from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QFileDialog
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineScript
    from core import __version__
    from core.credentials import credentials_dialog, load_credentials
    app = QApplication(sys.argv[:1])
    app.setApplicationName('ITACHI')
    app.setOrganizationName('ITACHI')
    app.setApplicationVersion(__version__)
    icon = QIcon(str(BUNDLE_DIR / 'packaging' / 'itachi.ico'))
    app.setWindowIcon(icon)
    lock = QLockFile(str(ROOT_DIR / 'desktop.lock'))
    if not lock.tryLock(100):
        QMessageBox.information(None, 'ITACHI', 'ITACHI is already running for this user. Switch to its existing window.')
        return 0
    load_credentials()
    from core.server import create_app
    import uvicorn
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(('127.0.0.1', args.port))
    port = listener.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    server = uvicorn.Server(uvicorn.Config(create_app(DB_PATH), log_config=None, log_level='warning', timeout_graceful_shutdown=5))
    worker = threading.Thread(target=server.run, kwargs={'sockets': [listener]}, daemon=True)
    worker.start()
    deadline = time.monotonic() + 20
    while not server.started and worker.is_alive() and time.monotonic() < deadline:
        time.sleep(0.05)
    if not server.started:
        server.should_exit = True
        worker.join(6)
        listener.close()
        raise RuntimeError('The local service could not start. See desktop.log in the application data folder.')

    class LocalPage(QWebEnginePage):
        def acceptNavigationRequest(self, target, navigation_type, is_main_frame):
            if target.host() == '127.0.0.1' and target.port() == port:
                return True
            if target.scheme() in ('https', 'http'):
                QDesktopServices.openUrl(target)
            return False

    window = QMainWindow()
    window.setWindowTitle('ITACHI — Autonomous Personal Intelligence')
    window.setWindowIcon(icon)
    window.resize(1100, 800)
    window.setMinimumSize(740, 520)
    view = QWebEngineView(window)
    page = LocalPage(view)
    from core.config import get_or_create_ipc_token
    auth = QWebEngineScript()
    auth.setInjectionPoint(QWebEngineScript.DocumentCreation)
    auth.setWorldId(QWebEngineScript.MainWorld)
    auth.setSourceCode(f"if(location.origin === '{url}') window.__ITACHI_TOKEN__ = {json.dumps(get_or_create_ipc_token())};")
    page.scripts().insert(auth)
    view.setPage(page)
    window.setCentralWidget(view)
    menu = window.menuBar().addMenu('Application')
    menu.addAction('Credentials…', lambda: credentials_dialog(window))
    menu.addAction('Open data folder', lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(ROOT_DIR))))
    menu.addAction('About ITACHI', lambda: QMessageBox.about(window, 'ITACHI', f'ITACHI {__version__}\nLocal desktop application\nCloud providers and OAuth connectors retain their existing preview status.'))
    menu.addSeparator()
    menu.addAction('Exit', window.close)

    def download(item):
        path, _ = QFileDialog.getSaveFileName(window, 'Save file', item.downloadFileName())
        if path:
            item.setDownloadDirectory(str(Path(path).parent))
            item.setDownloadFileName(Path(path).name)
            item.accept()
        else:
            item.cancel()
    page.profile().downloadRequested.connect(download)
    report = {'version': __version__, 'port': port, 'data_home': str(ROOT_DIR)}
    outcome = [0]
    if args.smoke_test:
        outcome[0] = 1
        def finish():
            def checked(value):
                report['ui'] = json.loads(value) if value else {}
                outcome[0] = 0 if report['ui'].get('connected') and report['ui'].get('root_children', 0) else 1
                view.grab().save(str(Path(args.smoke_test).with_suffix('.png')))
                window.close()
            page.runJavaScript("JSON.stringify({title:document.title,root_children:document.getElementById('root')?.children.length,connected:document.body.innerText.includes('CORE CONNECTED'),body:document.body.innerText.slice(0,1600)})", checked)
        def loaded(ok):
            report['page_loaded'] = ok
            QTimer.singleShot(3500, finish)
        view.loadFinished.connect(loaded)
        QTimer.singleShot(30000, window.close)
    view.setUrl(QUrl(url))
    window.show()
    try:
        app.exec()
    finally:
        server.should_exit = True
        worker.join(10)
        listener.close()
        report['backend_stopped'] = not worker.is_alive()
        lock.unlock()
        if args.smoke_test:
            Path(args.smoke_test).write_text(json.dumps(report, indent=2), encoding='utf-8')
    return outcome[0] if not worker.is_alive() else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        logging.exception('Desktop startup failed')
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, 'ITACHI could not start. See %LOCALAPPDATA%\\ITACHI\\logs\\desktop.log for details.', 'ITACHI', 0x10)
        raise SystemExit(1)

