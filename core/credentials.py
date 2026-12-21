"""Windows Credential Manager storage; secrets never travel through HTTP or SQLite."""
import os

PROVIDERS = {'Gemini API key': 'GEMINI_API_KEY', 'Google API key': 'GOOGLE_API_KEY', 'GitHub token': 'GITHUB_TOKEN'}


def backend():
    from keyring.backends.Windows import WinVaultKeyring
    return WinVaultKeyring()


def load_credentials():
    import logging
    try:
        vault = backend()
        for name in PROVIDERS.values():
            value = vault.get_password('ITACHI', name)
            if value:
                os.environ[name] = value
    except Exception:
        logging.warning('Windows Credential Manager unavailable; saved credentials were not loaded.')


def credentials_dialog(parent):
    from PySide6.QtWidgets import QDialog, QFormLayout, QLabel, QLineEdit, QDialogButtonBox, QMessageBox, QComboBox, QPushButton
    dialog = QDialog(parent)
    dialog.setWindowTitle('ITACHI — Credentials')
    layout = QFormLayout(dialog)
    note = QLabel('Store your own credentials in Windows Credential Manager.\nCloud integrations remain previews; saving a key does not enable live AI.\nLeave the key empty to keep its current value.')
    layout.addRow(note)
    provider = QComboBox()
    provider.addItems(PROVIDERS)
    field = QLineEdit()
    field.setEchoMode(QLineEdit.Password)
    layout.addRow('Provider', provider)
    layout.addRow('Key / token', field)
    buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    remove = QPushButton('Remove saved credential')
    layout.addRow(remove)
    layout.addRow(buttons)
    def save():
        name = PROVIDERS[provider.currentText()]
        try:
            if field.text().strip():
                backend().set_password('ITACHI', name, field.text().strip())
                os.environ[name] = field.text().strip()
            dialog.accept()
        except Exception:
            QMessageBox.warning(dialog, 'Credential storage', 'Windows Credential Manager could not save this credential.')
    def delete():
        name = PROVIDERS[provider.currentText()]
        try:
            vault = backend()
            if vault.get_password('ITACHI', name) is not None:
                vault.delete_password('ITACHI', name)
            os.environ.pop(name, None)
            field.clear()
            QMessageBox.information(dialog, 'Credential removed', 'The saved credential was removed.')
        except Exception:
            QMessageBox.warning(dialog, 'Credential storage', 'Windows Credential Manager could not remove this credential.')
    remove.clicked.connect(delete)
    buttons.accepted.connect(save)
    buttons.rejected.connect(dialog.reject)
    dialog.exec()
