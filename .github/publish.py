"""Public update builder. No remote dependencies at build time."""
from pathlib import Path
import hashlib,json,os,re,sys,shutil,subprocess,tempfile,zipfile

root=Path(__file__).resolve().parents[1]
os.chdir(root)
def check(test,msg):
    if not test:raise RuntimeError(msg)
def sha(f):
    with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
cfg=json.loads(Path('.github/release.json').read_bytes())
meta=Path('payload/update.json')
check(sha(meta)==cfg['manifest'],'manifest')
m=json.loads(meta.read_bytes());v=m['version'];tag='v'+v
check(v==cfg['version'] and re.fullmatch(r'\d+\.\d+\.\d+',v),'version')
appfile=f'BinariumAssistant-{tag}-app.zip'
small=meta.parent/appfile
check(m['asset']==appfile and m['size']==small.stat().st_size and sha(small)==m['sha256'],'app package')
repo='Dangergrow/Binarium-Assistant-Updates'
out=Path('out')
full=out/f'BinariumAssistant-{tag}-Upgrade.zip'
hashes=out/'SHA256SUMS.txt'
repair=out/f'BinariumAssistant-{tag}-FixUpdate.zip'
assets=([full] if v=="18.1.1" else [repair] if v=="20.0.1" else [])+[small,meta,hashes]

def build():
    if out.exists():shutil.rmtree(out)
    out.mkdir()
    with zipfile.ZipFile(small) as z:
        check(sorted(z.namelist())==sorted(set(m['files'])-set(m['reuse'])),'file list')
        for n in z.namelist():
            check(re.fullmatch(r'[A-Za-z0-9_-]+\.(?:pyc|cmd)',n) or n in ('release.txt','managed.json','README.txt','whatsnew.txt','fonts/OFL.txt','tessdata/COPYRIGHT.txt'),'unsafe file')
            check(hashlib.sha256(z.read(n)).hexdigest()==m['files'][n],n)
        check(z.read('release.txt').decode().strip()==v,'release')
    if v=='20.0.1':
        with zipfile.ZipFile(repair,'w',zipfile.ZIP_DEFLATED) as z:
            z.write('installer/FixUpdate.cmd','FixUpdate.cmd')
            z.writestr('Fix2001/install.py',Path('installer/fix2001.py').read_bytes().replace(b'MANIFEST_DIGEST',cfg['manifest'].encode()))
            for f in (small,meta):z.write(f,'Fix2001/'+f.name)
    if v=='18.1.1':
        with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED) as z:
            z.write('installer/Upgrade.cmd','Upgrade.cmd')
            z.writestr('Upgrade1811/migrate.py',Path('installer/migrate.py').read_bytes().replace(b'MANIFEST_DIGEST',cfg['manifest'].encode()))
            for f in (small,meta):z.write(f,'Upgrade1811/'+f.name)
    hashes.write_bytes(''.join(f'{sha(f)}  {f.name}\n' for f in assets[:-1]).encode())
    print(hashes.read_text(),flush=True)

def gh(*args):
    return subprocess.check_output(['gh',*args],encoding='utf-8').strip()
def publish():
    portable=out/f'BinariumAssistant-{tag}-Full-Windows-x64.zip'
    checksum=portable.with_suffix('.zip.sha256')
    check(checksum.read_text().strip()==sha(portable)+'  '+portable.name,'portable digest')
    assets.extend([portable,checksum])
    hashes.write_bytes(''.join(f'{sha(f)}  {f.name}\n' for f in assets if f!=hashes).encode())
    check(os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/main','wrong repository')
    check(gh('repo','view',repo,'--json','visibility','--jq','.visibility')=='PUBLIC','not public')
    ref=os.environ['GITHUB_SHA']
    check(gh('api',f'repos/{repo}/commits/main','--jq','.sha')==ref,'obsolete workflow')
    tags=json.loads(gh('release','list','--limit','100','--json','tagName,isDraft','--repo',repo))
    found=next((x for x in tags if x['tagName']==tag),None)
    if found:
        check(found['isDraft'],'already published')
        check(gh('release','view',tag,'--repo',repo,'--json','targetCommitish','--jq','.targetCommitish')==ref,'foreign draft')
        gh('release','upload',tag,*map(str,assets),'--repo',repo,'--clobber')
    else:
        gh('release','create',tag,*map(str,assets),'--repo',repo,'--target',ref,'--draft',
           '--title','Binarium Assistant '+v,'--notes-file','NOTES.md')
    with tempfile.TemporaryDirectory() as td:
        gh('release','download',tag,'--repo',repo,'--dir',td)
        for f in assets:check(sha(f)==sha(Path(td)/f.name),f.name)
    print(gh('release','edit',tag,'--repo',repo,'--draft=false','--latest'))
    check(gh('api',f'repos/{repo}/releases/latest','--jq','.tag_name')==tag,'unexpected latest version')

if __name__=='__main__':{'build':build,'publish':publish}[sys.argv[1]]()
