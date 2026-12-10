"""GitHub release-event policy: keep five stable official versions."""
import argparse,json,os,re
from urllib.request import Request,urlopen
from urllib.error import HTTPError

API='https://api.github.com/repos/Methe85/FireBridge-Releases'

def retired_releases(items):
    stable=[item for item in items if not item.get('draft') and not item.get('prerelease')
            and re.fullmatch(r'v?[0-9]+\.[0-9]+\.[0-9]+',item.get('tag_name',''))]
    number=lambda item:tuple(map(int,item['tag_name'].removeprefix('v').split('.')))
    keep=set(sorted({number(item) for item in stable},reverse=True)[:5])
    return [item for item in stable if number(item) not in keep]

def run(apply=False):
    token=os.environ.get('GITHUB_TOKEN','')
    def request(path,method='GET'):
        headers={'Accept':'application/vnd.github+json','User-Agent':'FireBridge-Version-Retention'}
        if token:headers['Authorization']='Bearer '+token
        try:
            with urlopen(Request(API+path,headers=headers,method=method),timeout=30) as response:
                data=response.read();return json.loads(data) if data else None
        except HTTPError as exc:
            if method=='DELETE' and exc.code==404:return None
            raise
    items=[]
    for page in range(1,21):
        batch=request('/releases?per_page=100&page='+str(page));items+=batch
        if len(batch)<100:break
    else:raise RuntimeError('Incomplete release inventory')
    old=retired_releases(items)
    if apply and old and not token:raise RuntimeError('GitHub token required')
    for item in old:
        if apply:
            request('/releases/'+str(item['id']),'DELETE')
            request('/git/refs/tags/'+item['tag_name'],'DELETE')
    return {'applied':apply,'retired_tags':[item['tag_name'] for item in old],'keep':5}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    print(json.dumps(run(parser.parse_args().apply),indent=2))
