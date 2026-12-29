"""Verify the shipped Python client with an older installed version in a temporary directory."""
import tempfile,sys,json,zipfile,hashlib
from pathlib import Path
assert sys.version_info[:2]==(3,12)
meta=json.loads(Path('payload/update.json').read_bytes())
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    with zipfile.ZipFile(Path('payload')/meta['asset']) as z:
        for name in ('version.pyc','update_client.pyc'):
            b=z.read(name)
            assert hashlib.sha256(b).hexdigest()==meta['files'][name]
            (root/name).write_bytes(b)
    sys.path.insert(0,td)
    import update_client as client
    assert client.VERSION==meta['version']
    assert client.latest() is None
    original=Path('payload/BinariumAssistant-v23.1.0-app.zip')
    assert hashlib.sha256(original.read_bytes()).hexdigest()=='cfe6e781b833164514d48228fa1e51708c4cad93e5bcd3a2a1f03ab5c27878d5'
    with zipfile.ZipFile(original) as old:
        for name in ('version.pyc','update_client.pyc'):
            (root/name).write_bytes(old.read(name))
    for module in ('version','update_client'):sys.modules.pop(module)
    import update_client as client
    assert client.VERSION=='23.1.0'
    info=client.latest()
    assert info[0]==meta and info[2]
    progress=[]
    client.cache(root,info,lambda n,total:progress.append(n))
    assert (root/'payload.zip').read_bytes()==(Path('payload')/meta['asset']).read_bytes()
    assert progress==sorted(progress) and progress[-1]==meta['size']
    print('Shipped client OK',meta['version'],progress)
