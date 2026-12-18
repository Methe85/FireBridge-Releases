"""Record public release metadata, never create a release or change installer assets."""
import base64,json,os,re,time,urllib.request,urllib.error
REPO='Methe85/FireBridge-Releases'
API='https://api.github.com/repos/'+REPO

def api(path,method='GET',data=None):
 request=urllib.request.Request(API+path,method=method,data=None if data is None else json.dumps(data).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'User-Agent':'FireBridge-ReleaseNotification','Accept':'application/vnd.github+json','Content-Type':'application/json'})
 with urllib.request.urlopen(request,timeout=25) as response:return json.load(response)

def main():
 event=json.load(open(os.environ['GITHUB_EVENT_PATH'],encoding='utf-8'))
 release=event.get('release') or api('/releases/latest')
 if release.get('draft') or release.get('prerelease'):return
 tag=release.get('tag_name','');version=tag.removeprefix('v')
 if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise ValueError('Invalid official release version')
 path='/contents/release-notification.json'
 current=api(path+'?ref=main');old=json.loads(base64.b64decode(current['content']))
 if tuple(map(int,version.split('.')))<tuple(map(int,old['version'].split('.'))):return
 value={'schema_version':1,'channel':'releases','version':version,'tag_name':tag,'release_id':release['id']}
 result=api(path,'PUT',{'message':'Record published FireBridge release '+version,'branch':'main','sha':current['sha'],'content':base64.b64encode((json.dumps(value,indent=2)+'\n').encode()).decode()})
 commit=result['commit']['sha']
 if not re.fullmatch('[0-9a-f]{40}',commit):raise ValueError('Invalid publication commit')
 url='https://firebridge-info.funkraum.workers.dev/api/updates/refresh-release?commit='+commit+'&expected='+version
 for attempt in range(5):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,method='POST',data=b''),timeout=25) as response:
    if response.status==200:print('Notified official version '+version);return
  except (urllib.error.URLError,TimeoutError):
   if attempt==4:raise
   time.sleep(15)
if __name__=='__main__':main()
