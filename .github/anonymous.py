"""Read back the stable version and every uploaded byte without a GitHub token."""
import json,urllib.request,time,hashlib
from pathlib import Path
url='https://api.github.com/repos/Dangergrow/Binarium-Assistant-Updates/releases'
def read(suffix):
    req=urllib.request.Request(url+suffix,headers={'Accept':'application/vnd.github+json' if suffix=='/latest' else 'application/octet-stream','User-Agent':'BinariumAssistant/19.0.0'})
    with urllib.request.urlopen(req,timeout=120) as r:return r.read()
for delay in [2,5,10,20,40]:
    try:
        version=json.loads(Path('.github/release.json').read_bytes())['version']
        data=json.loads(read('/latest'))
        assert data['tag_name']=='v'+version and not data['draft'] and not data['prerelease'] and data['body']
        for f in (Path('payload/update.json'),Path(f'payload/BinariumAssistant-v{version}-app.zip'),*Path('out').glob('*.zip')):
            asset=next(a for a in data['assets'] if a['name']==f.name)
            content=read('/assets/'+str(asset['id']))
            assert content==f.read_bytes() and asset['digest']=='sha256:'+hashlib.sha256(content).hexdigest()
            print(f.name,len(content),'anonymous OK')
        break
    except Exception as exc:
        print(type(exc).__name__,getattr(exc,'code',''))
        time.sleep(delay)
else:raise RuntimeError('Anonymous verification failed')
