"""One-time offline upgrade using the installed client's verifier and the new transaction code."""
from pathlib import Path
import ctypes, hashlib, importlib.util, json, os, sqlite3, sys, tempfile
from contextlib import closing
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
EXPECTED='MANIFEST_DIGEST'

def check(ok,msg):
    if not ok:raise ValueError(msg)

def install(old,ask):
    check(old.ROOT==ROOT and old.VERSION in ('19.0.0','20.0.0'),'Эта правка предназначена для 19.0.0 и 20.0.0.')
    check(not (old.STORE/'pending').exists(),'Сначала запустите Start.cmd для завершения предыдущей установки.')
    old.current(ROOT)
    raw=(HERE/'update.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()==EXPECTED,'Повреждён файл обновления.')
    m=json.loads(raw)
    check(m['version']=='20.0.1','Неверная версия.')
    files=old.unpack(ROOT,(HERE/m['asset']).read_bytes(),m)
    # Load only the updater from the verified release, without changing any installed file first.
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'worker2001.pyc'
        path.write_bytes(files['update_worker.pyc'])
        spec=importlib.util.spec_from_file_location('worker2001',path)
        updater=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(updater)
        db=(old.DATA/'trades.sqlite').as_uri()+'?mode=ro'
        with closing(sqlite3.connect(db,uri=True)) as conn:
            token,note=updater.review(conn,old.DATA)
        if not ask(note+'Подтвердите, что на площадке нет открытых сделок.\nОбновить программу до 20.0.1 с резервной копией?'):return False
        print('Установка и самопроверка. Не закрывайте окно…',flush=True)
        updater.transaction(ROOT,old.STORE,old.DATA,files,confirmed=token)
    return True

def main():
    from ctypes import wintypes
    sys.path.insert(0,str(ROOT))
    import update_worker as old
    def ask(text):
        return ctypes.windll.user32.MessageBoxW(None,text,'Binarium Assistant 20.0.1',0x124)==6
    mutex=old.acquire()
    try:installed=install(old,ask)
    finally:ctypes.windll.kernel32.CloseHandle(wintypes.HANDLE(mutex))
    if installed:
        print('Готово. Запускаю Binarium Assistant 20.0.1',flush=True)
        os.startfile(str(ROOT/'Start.cmd'))

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('Проверьте установку. '+str(exc),flush=True)
        sys.exit(1)
