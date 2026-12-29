"""Remove only superseded production releases. No tag or git object deletion."""
import hashlib, json, os, re, subprocess
from pathlib import Path

REPO='Dangergrow/Binarium-Assistant-Updates'

def require(ok):
    if not ok:raise RuntimeError('Release identity or integrity changed, stopping cleanup')

def older(row,tag):
    name=row.get('tag_name','')
    return (re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',name) is not None
            and row.get('draft') is False and row.get('prerelease') is False
            and tuple(map(int,name[1:].split('.')))<tuple(map(int,tag[1:].split('.'))))

def request(path,delete=False):
    args=['gh','api']
    if delete:args+=['--method','DELETE']
    if '?' in path:args+=['--paginate','--slurp']
    raw=subprocess.check_output([*args,'repos/'+REPO+'/'+path])
    if not delete:return json.loads(raw)

def cleanup(sha,tag,digests,api=request):
    def verify():
        require(api('commits/main')['sha']==sha)
        r=api('releases/latest')
        require(r['tag_name']==tag and r['target_commitish']==sha and not r['draft'] and not r['prerelease'])
        assets={a['name']:a for a in r['assets'] if a['state']=='uploaded' and a['size']>0}
        for name,digest in digests.items():
            require(assets[name]['digest']=='sha256:'+digest)
        full=f'BinariumAssistant-{tag}-Full-Windows-x64.zip'
        require(re.fullmatch('sha256:[0-9a-f]{64}',assets[full]['digest']) and full+'.sha256' in assets and 'SHA256SUMS.txt' in assets)
        return r['id']
    def targets():
        pages=api('releases?per_page=100')
        return [r for page in pages for r in page if older(r,tag)]
    latest=verify()
    for old in targets():
        rid=old['id']
        require(type(rid) is int and rid>0 and rid!=latest)
        path=f'releases/{rid}'
        item=api(path)
        require(older(item,tag) and item['tag_name']==old['tag_name'] and item['id']==rid)
        require(verify()==latest)
        api(path,True)
        print('Pruned',old['tag_name'],rid)
    require(not targets() and verify()==latest)
    print('Retained',tag)

if __name__=='__main__':
    require(os.environ['GITHUB_REPOSITORY']==REPO and os.environ['GITHUB_REF']=='refs/heads/main')
    cfg=json.loads(Path('.github/release.json').read_bytes())
    raw=Path('payload/update.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==cfg['manifest'])
    m=json.loads(raw)
    require(cfg['version']==m['version'] and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',m['version']))
    cleanup(os.environ['GITHUB_SHA'],'v'+m['version'],{'update.json':cfg['manifest'],m['asset']:m['sha256']})
