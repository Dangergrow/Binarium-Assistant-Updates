"""One-time, side-by-side installation from the previous portable directory."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def check(ok,why):
    if not ok:raise RuntimeError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def install(old,files,expected,verify=True):
    old=old.resolve(strict=True)
    files=files.resolve(strict=True)
    raw=(files/'update.json').read_bytes()
    check(digest(raw)==expected,'Manifest damaged')
    m=json.loads(raw)
    check(m['version']=='18.1.1','Wrong version')
    target=old.parent/'BinariumAssistant-18.1.1'
    check(not target.exists(),'Folder already exists: '+str(target))
    check((old/'Start.cmd').is_file() and (old/'runtime/python312.dll').is_file(),'Extract next to your old Start.cmd')
    check((old/'version.py').read_text('utf-8-sig').strip() in ('VERSION = "18.0.1"','VERSION = "18.1.0"'),'Requires 18.0.1 or 18.1.0')
    source=files/m['asset']
    check(digest(source.read_bytes())==m['sha256'],'Damaged archive')
    with tempfile.TemporaryDirectory(dir=old.parent,prefix='BA-stage-') as td:
        tmp=Path(td).resolve(strict=True)/'app'
        tmp.mkdir()
        with zipfile.ZipFile(source) as z:
            check(sorted(z.namelist())==sorted(set(m['files'])-set(m['reuse'])),'Files mismatch')
            for n,h in m['files'].items():
                dst=tmp/n
                check(dst.resolve().is_relative_to(tmp.resolve(strict=True)),'Invalid path')
                b=(old/n).read_bytes() if n in m['reuse'] else z.read(n)
                check(digest(b)==h,'File mismatch: '+n)
                dst.parent.mkdir(exist_ok=True,parents=True)
                dst.write_bytes(b)
        print('Copying portable runtime...',flush=True)
        shutil.copytree(old/'runtime',tmp/'runtime')
        if verify:
            env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',LOCALAPPDATA=str(Path(td)/'test-profile'),
                     OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',TCL_LIBRARY=str(tmp/'runtime/tcl/tcl8.6'),
                     TK_LIBRARY=str(tmp/'runtime/tcl/tk8.6'))
            for name in ('test_update.pyc','selftest.pyc','quality18.pyc'):
                print('Checking '+name,flush=True)
                subprocess.run([str(tmp/'runtime/python.exe'),name],env=env,cwd=tmp,timeout=360,check=True)
        check(not target.exists(),'Target in use')
        tmp.rename(target)
    return target
if __name__=='__main__':
    dest=install(HERE.parent,HERE,'MANIFEST_DIGEST')
    print('Ready. Run Start.cmd in',dest)
    if os.name=='nt':os.startfile(str(dest))
