import hashlib, os, shutil, subprocess, tempfile, zipfile, re
from pathlib import Path
from xml.etree import ElementTree
root = Path(__file__).resolve().parents[1]
os.chdir(root)
src = root/'native'
out = root/'EXE'
out.mkdir(exist_ok=True)
stage = Path(tempfile.mkdtemp(dir=root/'build'))
app = stage/'app'
version = ElementTree.parse(src/'Directory.Build.props').findtext('.//Version')
def run(*args):
    subprocess.run(args, check=True)
for name in ['Service','Cli','Spatial','Control']:
    run('dotnet','publish',src/'src'/('Itachi.'+name),'-c','Release','-r','win-x64','--self-contained','true','-p:DebugType=none','-o',app)
for folder in ('assets','cloud','extension'):
    shutil.copytree(src/folder,stage/folder,ignore=shutil.ignore_patterns('node_modules','.wrangler','.env*','*.key','*.pem','.dev.vars*'))
for name in ('LICENSE','NOTICE.md','docs/SECURITY.md','docs/INTEGRATIONS.md','docs/THIRD_PARTY_LICENSES.md'):
    (stage/name).parent.mkdir(exist_ok=True)
    shutil.copyfile(src/name,stage/name)
audio = Path('models/audio')
kws = audio/'sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01'
speech = (src/'src/Itachi.Service/Voice/Speech.cs').read_text(encoding='utf8')
(stage/kws).mkdir(parents=True)
for path in [audio/'silero_vad.onnx',audio/'gtcrn_simple.onnx',*[kws/f for f in set(re.findall(r'Where\.Kws\("([^"]+)"\)',speech))]]:
    shutil.copyfile(src/path,stage/path)
run(Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe','/target:winexe','/platform:x64','/win32icon:'+str(src/'assets/itachi.ico'),'/out:'+str(stage/'ITACHI.exe'),root/'packaging/Start.cs')
def sign(file):
    if cert := os.getenv('ITACHI_SIGN_CERT_SHA1'):
        run('signtool.exe','sign','/sha1',cert,'/fd','SHA256','/tr','http://timestamp.digicert.com','/td','SHA256',file)
run(Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe','/target:winexe','/platform:x64','/win32icon:'+str(src/'assets/itachi.ico'),'/out:'+str(stage/'OpenSettings.exe'),root/'packaging/OpenSettings.cs')
for exe in [stage/'ITACHI.exe',stage/'OpenSettings.exe',*app.glob('*.exe')]:
    sign(exe)
helper = root/'build/CloseItachi.exe'
run(Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe',
    '/target:winexe','/platform:x64','/out:'+str(helper),root/'packaging/CloseItachi.cs')
sign(helper)
portable = out/'Portable'
if portable.exists():
    portable.rename(stage.with_name(stage.name+'-previous'))
stage.rename(portable)
compiler = next(p for p in [root/'.build-tools/InnoSetup/ISCC.exe',Path(os.environ['ProgramFiles(x86)'])/'Inno Setup 6/ISCC.exe',Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe'] if p.exists())
setup = out/'Setup/ITACHI-Setup.exe'
run(compiler,'/Q','/DAppVersion='+version,'/DNumericVersion='+version+'.0','packaging/installer.iss')
sign(setup)
(out/'Version.txt').write_text(f'ITACHI {version} Windows x64\nA. Bhanu Prakash\n')
shutil.copyfile('packaging/native-readme.txt',out/'README.txt')
archive = out/'ITACHI-Portable.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for f in portable.rglob('*'):
        if f.is_file():
            z.write(f,f.relative_to(portable))
    for name in ('README.txt','Version.txt'):
        z.write(out/name,name)
with (out/'SHA256SUMS.txt').open('w') as sums:
    for f in (setup,archive):
        with f.open('rb') as data:
            print(hashlib.file_digest(data,'sha256').hexdigest(),f.name,file=sums)
