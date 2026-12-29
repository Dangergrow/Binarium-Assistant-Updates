"""Publish a full install alongside an existing client update. Never clobber assets."""
import hashlib,json,os,re,sys,shutil,subprocess,tempfile,time,urllib.request,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
cfg=json.loads(Path('.github/portable.json').read_bytes())
v=cfg['version']
repo='Dangergrow/Binarium-Assistant-Updates'
tag='v'+v
out=Path('out')
full=out/f'BinariumAssistant-{tag}-Full-Windows-x64.zip'
hashes=full.with_suffix('.zip.sha256')
def check(ok,why):
    if not ok:raise RuntimeError(why)
def sha(f):
    with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
check(re.fullmatch(r'\d+\.\d+\.\d+',v),'version')
def assemble(base,destination):
    # All static resources come from the previously published clean package.
    # No local profile, external input or private repository is consulted.
    meta=json.loads(Path('payload/update.json').read_bytes())
    check(meta['version']==v and meta['asset']==f'BinariumAssistant-v{v}-app.zip','update version')
    small=Path('payload')/meta['asset']
    check(sha(small)==meta['sha256'],'delta')
    allowed={'account_shapes.npz','context.json','demo_labels.npy','entry.wav','fixtures18.npz',
             'fonts/Inter_400Regular.ttf','fonts/Inter_700Bold.ttf','glyphs18.npz','memory17.json',
             'shapes.npz','tessdata/eng.traineddata'}
    check(set(meta['reuse'])==allowed,'unexpected resources')
    digest=lambda b:hashlib.sha256(b).hexdigest()
    with zipfile.ZipFile(small) as z:
        check(sorted(z.namelist())==sorted(set(meta['files'])-allowed),'delta members')
        code={n:z.read(n) for n in z.namelist() if n!='managed.json'}
        check(all(digest(b)==meta['files'][n] for n,b in code.items()),'file integrity')
    with zipfile.ZipFile(base) as z:
        for n in allowed:
            data=z.read(n)
            if n=='memory17.json':check(data==b'[]','nonempty memory')
            elif n=='fixtures18.npz':check(digest(data)=='50283e12c57a26b4fbea8eb459795376b4940d9a548b6660f0d4c839619b45ac','public fixtures')
            else:check(digest(data)==meta['files'][n],n)
            code[n]=data
    code['README.txt']=('Binarium Assistant '+v+' · Windows x64\n\n'
        'Распакуй папку BinariumAssistant целиком и запусти Start.cmd. Отдельная установка Python не нужна.\n'
        'Обновления проверяются при запуске и каждый час. Установка через «Обновления» в боковом меню.\n'
        'Перед установкой останови наблюдение и проверь отсутствие открытых сделок.\n'
        'Профиль и журнал находятся в %LOCALAPPDATA%\\BinariumAssistant. Личные сделки в архив не входят.\n'
        'Для автономной проверки используй Check.cmd и VisionCheck.cmd.\n'
        'Торговля связана с риском потерь.\n').encode('utf-8-sig')
    code['managed.json']=json.dumps({n:digest(b) for n,b in code.items()},sort_keys=True,indent=2).encode()
    check(digest(code['managed.json'])==cfg['inventory'],'portable file inventory')
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(code.items()):z.writestr(n,b)
    print('Public resources and update inventory OK',v)
def build():
    check(os.name=='nt','Windows required')
    source=Path('portable/application.zip')
    check(sha(source)==cfg['application'],'application hash')
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td).resolve()
        package=folder/'clean.zip'
        assemble(source,package)
        source=package
        runtime=folder/'runtime.zip'
        with runtime.open('wb') as f:
            for part in sorted(Path('dependencies/runtime-parts').glob('*.part')):
                with part.open('rb') as r:shutil.copyfileobj(r,f)
        check(sha(runtime)==cfg['runtime'],'runtime hash')
        with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for arc in (runtime,source):
                with zipfile.ZipFile(arc) as src:
                    for n in src.namelist():
                        check(not n.startswith('/') and '..' not in n and ':' not in n and chr(92) not in n,'unsafe path')
                        check(n.startswith('runtime/')==(arc==runtime),'misplaced runtime')
                        zi=zipfile.ZipInfo('BinariumAssistant/'+n,(2026,1,1,0,0,0))
                        zi.create_system=3
                        zi.external_attr=0o100644<<16
                        zi.compress_type=zipfile.ZIP_DEFLATED
                        with src.open(n) as i,z.open(zi,'w') as o:shutil.copyfileobj(i,o)
        with zipfile.ZipFile(full) as z:
            check(len(set(z.namelist()))==len(z.namelist()),'duplicate entries')
            z.extractall(folder)
        app=folder/'BinariumAssistant'
        inventory=json.loads((app/'managed.json').read_bytes())
        check((app/'memory17.json').read_bytes()==b'[]','history')
        check((app/'release.txt').read_text().strip()==v,'wrong version')
        check((app/'Start.cmd').is_file() and (app/'runtime/pythonw.exe').is_file(),'launcher')
        for n,h in inventory.items():check(sha(app/n)==h,n)
        profile=folder/'profile'
        env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',LOCALAPPDATA=str(profile),
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',TCL_LIBRARY=str(app/'runtime/tcl/tcl8.6'),
            TK_LIBRARY=str(app/'runtime/tcl/tk8.6'))
        def run(*cmd):
            subprocess.run([str(app/'runtime/python.exe'),*cmd],cwd=app,env=env,check=True,timeout=420)
        run('-c',"""import tkinter as tk, desktop, update_client as c, update_worker as w
w.current(w.ROOT)
root=tk.Tk()
ui=desktop.App(root)
import results24
ui.v.update(tab=9,report24=results24.report(w.DATA/'trades.sqlite','demo',7))
ui.paint()
root.update_idletasks()
ui.v['tab']=8
ui.paint()
root.update_idletasks()
ui.v['tab']=0
ui.updates.handle('upd-open')
ui.paint()
root.update_idletasks()
assert ui.v['update_page'] and not ui.v['running'] and ui.updates.v['auto']
assert not ui.v['real'] and not ui.v['demo']
ui.close()
print('Clean UI and update page OK',c.VERSION)""")
        run('-c',"""import update_client as c
assert c.latest() is None
print('Anonymous check OK',c.REPO,c.VERSION)""")
        for script in ('test_update.pyc','selftest.pyc','quality18.pyc'):run(script)
        if v=='24.0.0':
            old=folder/'Version 23'
            original=Path('payload/BinariumAssistant-v23.1.0-app.zip')
            check(sha(original)=='cfe6e781b833164514d48228fa1e51708c4cad93e5bcd3a2a1f03ab5c27878d5','old payload')
            with zipfile.ZipFile(original) as archive:
                archive.extractall(old)
            registry=json.loads((old/'managed.json').read_bytes())
            for name in registry:
                if not (old/name).exists():
                    (old/name).parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(app/name,old/name)
                    registry[name]=sha(old/name)
            (old/'managed.json').write_bytes(json.dumps(registry,sort_keys=True,indent=2).encode())
            (app/'runtime').rename(old/'runtime')
            app=old
            env.update(LOCALAPPDATA=str(folder/'clean23'),TCL_LIBRARY=str(old/'runtime/tcl/tcl8.6'),
                       TK_LIBRARY=str(old/'runtime/tcl/tk8.6'))
            run('-c',"""import update_worker as w,json,sys
from journal import Journal
from pathlib import Path
assert w.VERSION=='23.1.0'
w.DATA.mkdir(parents=True,exist_ok=True)
j=Journal(w.DATA)
with j.db:
    j.db.execute("INSERT INTO anchor20 VALUES (1,2,'backup',42,'[]')")
j.db.close()
initial=w.current(w.ROOT)
folder=Path(sys.argv[1])
m=json.loads((folder/'update.json').read_bytes())
b=(folder/m['asset']).read_bytes()
new=w.unpack(w.ROOT,b,m)
settings=w.DATA/'settings.json'
settings.write_bytes(b'{"rotation":10}')
w.transaction(w.ROOT,w.STORE,w.DATA,new)
assert w.current(w.ROOT)['release.txt'].strip()==b'24.0.0'
assert settings.read_bytes()==b'{"rotation":10}'
assert w.load_copy(w.ROOT,w.STORE/'previous/app')==initial
j=Journal(w.DATA)
assert j.db.execute("SELECT cut FROM anchor20 WHERE kind='backup'").fetchone()[0]==42
assert j.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
j.db.close()
print('Windows verified upgrade 23.1.0 -> 24.0.0 OK')""",str(root/'payload'))
            run('-c',"""import desktop, tkinter as tk, update_worker as w
assert w.VERSION=='24.0.0'
root=tk.Tk()
ui=desktop.App(root)
import results24
ui.v.update(tab=9,report24=results24.report(w.DATA/'trades.sqlite','demo',7))
ui.paint()
root.update_idletasks()
ui.v['tab']=8
ui.paint()
root.update_idletasks()
ui.v['tab']=0
ui.updates.handle('upd-open')
ui.updates.handle('upd-show')
ui.paint()
root.update_idletasks()
assert ui.updates.v['dialog'] and not ui.v['running'] and not ui.v['real'] and not ui.v['demo']
assert ui.updates.v['rollback']
ui.close()
print('Updated UI and backup OK')""")
        # Exercise the separate repair archive in an isolated installation, before publishing.
        repair=out/f'BinariumAssistant-{tag}-FixUpdate.zip'
        if v=='20.0.1' and repair.exists():
            old=folder/'Version 19'
            with zipfile.ZipFile('payload/BinariumAssistant-v19.0.0-app.zip') as archive:
                archive.extractall(old)
            registry=json.loads((old/'managed.json').read_bytes())
            for name in registry:
                if not (old/name).exists():
                    (old/name).parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(app/name,old/name)
                    registry[name]=sha(old/name)
            (old/'managed.json').write_text(json.dumps(registry,sort_keys=True,indent=2),encoding='utf-8')
            with zipfile.ZipFile(repair) as z:z.extractall(old)
            (app/'runtime').rename(old/'runtime')
            app=old
            env.update(LOCALAPPDATA=str(folder/'clean19'),TCL_LIBRARY=str(old/'runtime/tcl/tcl8.6'),
                       TK_LIBRARY=str(old/'runtime/tcl/tk8.6'))
            run('-c',"""import update_worker as w, runpy
from journal import Journal
w.DATA.mkdir(parents=True,exist_ok=True)
j=Journal(w.DATA)
p=w.DATA/'open.json'
p.write_bytes(b'["EUR/USD"]')
try:w.ensure_safe(j.db,w.DATA)
except ValueError as exc:assert 'блокировка открытой сделки' in str(exc)
else:raise AssertionError('Expected v19 lock')
j.db.close()
initial=w.current(w.ROOT)
install=runpy.run_path(str(w.ROOT/'Fix2001/install.py'))['install']
assert not install(w,lambda msg:False)
assert w.current(w.ROOT)==initial
assert install(w,lambda msg:'EUR/USD' in msg)
assert w.current(w.ROOT)['release.txt'].strip()==b'20.0.1'
assert w.load_copy(w.ROOT,w.STORE/'previous/app')==initial
assert p.read_bytes()==b'["EUR/USD"]'
print('Windows FixUpdate 19.0.0 -> 20.0.1 OK')""")
    hashes.write_bytes((sha(full)+'  '+full.name+chr(10)).encode())
    print(hashes.read_text(),flush=True)
def gh(*args):
    return subprocess.check_output(['gh',*args],encoding='utf-8').strip()
def publish():
    check(os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/main','wrong repository')
    check(gh('api',f'repos/{repo}/commits/main','--jq','.sha')==os.environ['GITHUB_SHA'],'outdated build')
    r=json.loads(gh('api',f'repos/{repo}/releases/latest'))
    check(r['tag_name']==tag and not r['draft'] and not r['prerelease'],'wrong release')
    old={a['name']:a['digest'] for a in r['assets']}
    for f in (full,hashes):
        if f.name in old:check('sha256:'+sha(f)==old[f.name],'asset already published with a different digest')
        else:gh('release','upload',tag,str(f),'--repo',repo)
    gh('release','edit',tag,'--repo',repo,'--notes-file','NOTES.md')
def verify():
    for delay in (3,10,20,40):
        try:
            url=f'https://api.github.com/repos/{repo}/releases/latest'
            with urllib.request.urlopen(url,timeout=60) as f:r=json.load(f)
            check(r['tag_name']==tag and full.name in r['body'],'missing release')
            for item in (full,hashes):
                a=next(x for x in r['assets'] if x['name']==item.name)
                check(a['size']==item.stat().st_size and a['digest']=='sha256:'+sha(item),'asset hash')
                with urllib.request.urlopen(a['browser_download_url'],timeout=120) as f:
                    h=hashlib.sha256()
                    while block:=f.read(1024*1024):h.update(block)
                check(h.hexdigest()==sha(item),'download failed')
                print('Anonymous download OK',item.name,a['size'],h.hexdigest())
            return
        except Exception as exc:
            print(type(exc).__name__,getattr(exc,'code',''))
            time.sleep(delay)
    raise RuntimeError('Anonymous verification failed')
if __name__=='__main__':{'build':build,'publish':publish,'verify':verify}[sys.argv[1]]()
