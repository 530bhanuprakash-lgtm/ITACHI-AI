"""Generate version resources and reuse the existing optical-core artwork as the icon."""
from pathlib import Path
import re
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PIL import Image
root = Path(__file__).resolve().parent.parent
source = (root / 'desktop/src/OpticalCore.tsx').read_text(encoding='utf-8')
# Reuse the existing standard-mode geometry and gradient, without redesigning it.
defs = source[source.index('<defs>'):source.index('</defs>') + 7]
defs = defs.replace('stopColor=', 'stop-color=')
svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">' + defs
svg += '<circle cx="100" cy="100" r="92" fill="url(#irisGrad)" stroke="#0A0A0D" stroke-width="7"/><circle cx="100" cy="100" r="54" fill="none" stroke="#0A0A0D" stroke-width="3.5"/><circle cx="100" cy="100" r="20" fill="#0A0A0D"/>'
for angle in (0,120,240):
    svg += f'<g transform="rotate({angle} 100 100)"><circle cx="100" cy="46" r="10.5" fill="#0A0A0D"/><path d="M 105 37 C 118 42, 122 54, 113 62 C 116 53, 111 46, 102 45 Z" fill="#0A0A0D"/></g>'
svg += '</svg>'
canvas = QImage(256,256,QImage.Format_ARGB32)
canvas.fill(0)
painter = QPainter(canvas)
QSvgRenderer(QByteArray(svg.encode())).render(painter)
painter.end()
canvas.save(str(root/'packaging/itachi.png'))
Image.open(root/'packaging/itachi.png').save(root/'packaging/itachi.ico', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
version = re.search(r'__version__ = "([^"]+)"', (root/'core/__init__.py').read_text(encoding='utf-8')).group(1)
parts = tuple(map(int, version.split('-')[0].split('.'))) + (0,)
(root/'packaging/version_info.txt').write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={parts!r},prodvers={parts!r},mask=0x3f,flags=0x0,OS=0x40004,fileType=0x1,subtype=0x0,date=(0,0)),kids=[StringFileInfo([StringTable('040904B0',[StringStruct('CompanyName','ITACHI'),StringStruct('FileDescription','ITACHI Desktop'),StringStruct('FileVersion','{version}'),StringStruct('ProductName','ITACHI'),StringStruct('ProductVersion','{version}'),StringStruct('OriginalFilename','ITACHI.exe')])]),VarFileInfo([VarStruct('Translation',[1033,1200])])])""", encoding='utf-8')
print(version)
