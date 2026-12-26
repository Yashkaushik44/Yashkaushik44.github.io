"""Refresh 52 weeks of public default-branch commit activity. Never publish credentials."""
import datetime as dt
import json, os, pathlib, tempfile, urllib.request, urllib.parse
OWNER='Yashkaushik44'
UTC=dt.timezone.utc

def api(path, params):
    headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Yash-portfolio-activity'}
    if os.environ.get('GH_TOKEN'): headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    url='https://api.github.com'+path+'?'+urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as response:
        return json.load(response)

def paginate(path, params, fetch=api):
    for page in range(1,101):
        batch=fetch(path,{**params,'page':page,'per_page':100})
        if not isinstance(batch,list): raise ValueError('Unexpected API result')
        yield from batch
        if len(batch)<100: return
    raise ValueError('Pagination exceeded safe limit')

def collect(now, fetch=api):
    # 52 UTC calendar weeks including the current week; counts author-filtered
    # unique commits on the default branch of currently public owned repos.
    monday=now.date()-dt.timedelta(days=now.weekday())
    start=dt.datetime.combine(monday-dt.timedelta(weeks=51),dt.time(),UTC)
    repos=[r for r in paginate('/users/'+OWNER+'/repos',{'type':'owner','sort':'full_name'},fetch) if not r.get('private') and not r.get('fork')]
    values=[0]*52; seen=set()
    for repo in repos:
        if repo.get('size')==0: continue
        path='/repos/'+repo['full_name']+'/commits'
        for c in paginate(path,{'author':OWNER,'since':start.isoformat(),'until':now.isoformat(),'sha':repo['default_branch']},fetch):
            sha=c['sha']
            if sha in seen: continue
            when=dt.datetime.fromisoformat(c['commit']['author']['date'].replace('Z','+00:00'))
            index=(when.date()-start.date()).days//7
            if 0<=index<52:
                values[index]+=1;seen.add(sha)
    return {'date':now.strftime('%d %b %Y'),'values':values,'total':sum(values),'repos':len(repos),'metric':'Public default-branch commits'}

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=pathlib.Path(args.output)
    data=collect(dt.datetime.now(UTC))
    with tempfile.NamedTemporaryFile('w',dir=out.parent,delete=False) as f:
        json.dump(data,f,separators=(',',':'));f.write('\n');temp=f.name
    os.replace(temp,out)
    print('Refreshed',data['total'],'commits across',data['repos'],'public repos')

if __name__=='__main__': main()
