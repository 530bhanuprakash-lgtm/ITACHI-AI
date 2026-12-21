from pathlib import Path
import os, sys, subprocess, hashlib, shutil, zipfile, datetime
from importlib import metadata

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from core import __version__
out = root/'EXE'
app = out/'Portable'
setup = out/'Setup/ITACHI-Setup.exe'
archive = out/'ITACHI-Portable.zip'
licenses = app/'Licenses'
licenses.mkdir(exist_ok=True)
for dist in metadata.distributions():
    for item in dist.files or []:
        if item.name.lower().startswith(('license','copying','notice')) and item.suffix.lower() in ('','.txt','.md','.html'):
            source = Path(dist.locate_file(item))
            if source.is_file():
                shutil.copyfile(source,licenses/(dist.name+'-'+item.name))
for name in ['react','react-dom','scheduler']:
    shutil.copyfile(root/'desktop/node_modules'/name/'LICENSE',licenses/(name+'.txt'))
shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt', licenses/'Python.txt')
for file in app.rglob('*'):
    if file.name.startswith(('.env','.itachi_token')) or file.suffix in ('.db','.pem','.key','.pdb','.py','.map'):
        raise ValueError(file)
def sign(file):
    if cert := os.getenv('ITACHI_SIGN_CERT_SHA1'):
        subprocess.run(['signtool.exe','sign','/sha1',cert,'/fd','SHA256','/tr','http://timestamp.digicert.com','/td','SHA256',file],check=True)
sign(app/'ITACHI.exe')
compiler = next(path for path in [root/'.build-tools/InnoSetup/ISCC.exe',*[Path(os.environ[k])/'Inno Setup 6/ISCC.exe' for k in ('ProgramFiles(x86)','ProgramFiles') if k in os.environ],Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe'] if path.exists())
numeric = __version__.split('-')[0]+'.0'
subprocess.run([compiler,'/Q','/DAppVersion='+__version__,'/DNumericVersion='+numeric,root/'packaging/installer.iss'],check=True)
sign(setup)
(out/'Version.txt').write_text(f'ITACHI {__version__} Windows x64\nBuilt {datetime.datetime.now(datetime.timezone.utc)}\n')
shutil.copyfile(root/'packaging/README.txt',out/'README.txt')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for file in app.rglob('*'):
        if file.is_file():
            z.write(file,file.relative_to(app))
    for name in ('Version.txt','README.txt'):
        z.write(out/name,name)
with (out/'SHA256SUMS.txt').open('w') as sums:
    for file in (setup,archive):
        with file.open('rb') as stream:
            print(hashlib.file_digest(stream,'sha256').hexdigest(),file.name,file=sums)
