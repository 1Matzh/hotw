# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Inspect and publish the explicitly authorized HOTW Hub release and catalog."""
from pathlib import Path
import argparse,base64,hashlib,json,subprocess,urllib.request,urllib.error,urllib.parse
from concurrent.futures import ThreadPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[2];REPO='1Matzh/hotw-hub';API='https://api.github.com/repos/'+REPO
def credential():
    result=subprocess.run(['git','-c','credential.interactive=false','credential','fill'],input='protocol=https\nhost=github.com\n\n',text=True,capture_output=True)
    values=dict(line.split('=',1)for line in result.stdout.splitlines()if'='in line)
    return values.get('password')
TOKEN=credential()
def request(path,method='GET',data=None,raw=False):
    headers={'User-Agent':'HOTW-release-tool','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
    if TOKEN:headers['Authorization']='Bearer '+TOKEN
    if data is not None:
        headers['Content-Type']='application/octet-stream'if raw else'application/json'
        if not raw:data=json.dumps(data).encode()
    url=path if path.startswith('https://')else API+path
    assert urllib.parse.urlparse(url).hostname in('api.github.com','uploads.github.com')
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers,method=method),timeout=90)as response:
            body=response.read();return json.loads(body)if body else None
    except urllib.error.HTTPError as error:
        # Never echo credentials, headers, or a release upload response body.
        raise RuntimeError(f'GitHub {method} {url.split("?")[0]} returned {error.code}')from None

def git_hash(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def commit_files(branch,files,message,managed=()):
    ref=request('/git/ref/heads/'+branch);head=ref['object']['sha'];parent=request('/git/commits/'+head)
    tree=request('/git/trees/'+parent['tree']['sha']+'?recursive=1');assert not tree.get('truncated')
    existing={n['path']:n['sha']for n in tree['tree']if n['type']=='blob'};known=set(existing.values())
    cache_path=ROOT/'temp/release-1.0/uploaded-blobs.json';cache=json.loads(cache_path.read_text())if cache_path.exists()else{}
    blobs={};entries=[]
    for path,data in files.items():
        sha=git_hash(data)
        if existing.get(path)==sha:continue
        entries.append({'path':path,'mode':'100644','type':'blob','sha':sha})
        if sha not in known and sha not in cache:blobs[sha]=data
    for path in existing:
        if any(path.startswith(prefix)for prefix in managed)and path not in files:entries.append({'path':path,'mode':'100644','type':'blob','sha':None})
    if not entries:print('UNCHANGED',branch,head,flush=True);return head
    def upload(item):
        sha,data=item;result=request('/git/blobs','POST',{'content':base64.b64encode(data).decode(),'encoding':'base64'})
        assert result['sha']==sha;return sha
    with ThreadPoolExecutor(max_workers=3)as pool:
        futures=[pool.submit(upload,item)for item in blobs.items()]
        for index,future in enumerate(as_completed(futures),1):
            sha=future.result();cache[sha]=True;cache_path.write_text(json.dumps(cache))
            if index%5==0 or index==len(futures):print('UPLOADED',branch,index,'/',len(futures),flush=True)
    newtree=request('/git/trees','POST',{'base_tree':parent['tree']['sha'],'tree':entries})
    commit=request('/git/commits','POST',{'message':message,'tree':newtree['sha'],'parents':[head]})
    # Fast-forward only. A concurrent contribution must never be overwritten.
    request('/git/refs/heads/'+branch,'PATCH',{'sha':commit['sha'],'force':False})
    print('COMMITTED',branch,commit['sha'],len(entries),'files',flush=True)
    return commit['sha']

def publish(replace_assets=False,addon_only=False,characters_only=False,release_notes=None):
    assert not(addon_only and characters_only)
    assert TOKEN,'No existing GitHub credential is available'
    assert request('')['permissions']['push'],'GitHub credential cannot update this repository'
    work=ROOT/'temp/release-1.0';work.mkdir(parents=True,exist_ok=True);destination=ROOT/'Dist/hotw-character-catalog'
    remote=json.loads(base64.b64decode(request('/contents/catalog.json?ref=characters')['content']))
    catalog=remote
    if not addon_only:
        catalog=json.loads((destination/'catalog.json').read_text())
        assert {c['id']for c in catalog['characters']}=={c['id']for c in remote['characters']},'A public character is missing from the migration'
        character_files={p.relative_to(destination).as_posix():p.read_bytes()for p in destination.rglob('*')if p.is_file()}
        for entry in catalog['characters']:
            info=json.loads(character_files['characters/'+entry['id']+'/fullbody.json']);assert info['skeletonProfile']=='hotw-humanoid-v4'and info['boneCount']==74
            for item in entry['files']:
                data=character_files['characters/'+entry['id']+'/'+item['path']]
                assert len(data)==item['size']and hashlib.sha256(data).hexdigest()==item['sha256']
    if not addon_only and not characters_only:
        character_files['README.md']=(work/'character-readme.md').read_bytes()
        character_files['rig/hotw-humanoid-v4.json']=(ROOT/'Source/mod/hotw/humanoid/rig.json').read_bytes()
    message='Fix close-camera visibility for shared-rig characters'if characters_only else'Migrate all nine catalog characters to the shared HOTW humanoid'
    characters_commit=request('/git/ref/heads/characters')['object']['sha']if addon_only else commit_files('characters',character_files,message,tuple('characters/'+c['id']+'/'for c in catalog['characters']))
    if characters_only:
        evidence=ROOT/'Source/experiments/character-culling';evidence.mkdir(exist_ok=True)
        result={'published':True,'charactersCommit':characters_commit,'characterIds':[c['id']for c in catalog['characters']]}
        (evidence/'publication.json').write_text(json.dumps(result,indent=2)+'\n')
        publication=ROOT/'Source/experiments/release-1.0/github-publication.json'
        if publication.exists():
            report=json.loads(publication.read_text());report['charactersCommit']=characters_commit;publication.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(result,indent=2),flush=True);return
    version=json.loads((ROOT/'Source/tools/hub/addon-version.json').read_text())['version'];tag='v'+version
    archive=ROOT/('Dist/hotw-hub-addon-'+version+'.zip');assert archive.exists()
    from zipfile import ZipFile
    with ZipFile(archive)as zip:
        assert zip.read('hotw/hub/update-key.json')==(ROOT/'Source/tools/hub/update-key.json').read_bytes(),'Packaged update key is stale'
    signed=ROOT/'Dist/hotw-hub-signed-update'
    subprocess.run(['node',str(ROOT/'Source/tools/sign_hub_update.js'),'sign',str(archive),str(signed),version],check=True)
    from hub.build_site import ASSETS
    main_files={'hub/'+name:(ROOT/'Source/tools/hub'/name).read_bytes()for name in ASSETS}
    for name in ('latest.json',archive.name):main_files['addon-updates/'+name]=(signed/name).read_bytes()
    main_files['README.md']=(ROOT/'Source/tools/hub/README.md').read_bytes()
    main_files['hotw_character_catalog.py']=(ROOT/'Source/tools/hotw_character_catalog.py').read_bytes()
    main_commit=commit_files('main',main_files,'Publish HOTW Hub '+version)
    digest=hashlib.sha256(archive.read_bytes()).hexdigest();checksum=archive.with_suffix('.zip.sha256');checksum.write_text(digest+'  '+archive.name+'\n')
    body=('The first release of HOTW Hub, the optional character catalog for Hands on the Wheel in BeamNG.drive.\n\n'
          '## What’s included\n\n'
          '- Browse nine community drivers with portraits and creator credits. Sort the catalog by new or updated entries.\n'
          '- Download, update, and remove catalog characters in the Hub. The Installed view shows your library, and the Hub checks download integrity before installation.\n'
          '- Add your own game-ready characters to your local library. The Hub recognizes them and preserves their source files.\n'
          '- All nine catalog drivers use the shared HOTW skeleton. Revised materials retain authored roughness and metallic finishes where supported, including the T-800’s chrome. RoboCop has black gloves and forearms that match the lower helmet.\n'
          '- The multilingual interface follows the game’s language when connected, or the browser’s language in Automatic mode. You can also choose a language in Hub settings.\n'
          '- The addon includes its own HOTW Hub icon for the BeamNG mod manager.\n'
          '- Creators can submit drivers through the [character contribution guide](https://github.com/1Matzh/hotw-hub/blob/characters/README.md), which covers the rig, textures, and materials.\n\n'
          '## Installation\n\n'
          'Install `'+archive.name+'` alongside the current Hands on the Wheel 1.0.0 ZIP in your BeamNG mods folder. Restart the game, open **Characters → Download more characters**, and keep BeamNG.drive open while using the Hub.')
    if release_notes is not None:body=release_notes.read_text(encoding='utf-8-sig').strip()
    try:release=request('/releases/tags/'+tag)
    except RuntimeError as error:
        if 'returned 404'not in str(error):raise
        release=next((entry for entry in request('/releases?per_page=100')if entry['draft']and entry['tag_name']==tag),None)
        if release is None:release=request('/releases','POST',{'tag_name':tag,'target_commitish':main_commit,'name':'HOTW Hub Addon '+version,'draft':True,'prerelease':False,'body':body})
    changes={}
    if release.get('body')!=body:changes['body']=body
    if release['draft']and release['target_commitish']!=main_commit:changes['target_commitish']=main_commit
    if changes:release=request('/releases/'+str(release['id']),'PATCH',changes)
    assets={a['name']:a for a in release['assets']}
    for path in(archive,checksum):
        data=path.read_bytes();sha='sha256:'+hashlib.sha256(data).hexdigest()
        if path.name in assets and assets[path.name].get('digest')!=sha:
            assert replace_assets,'An existing release asset differs from the reviewed build'
            request('/releases/assets/'+str(assets[path.name]['id']),'DELETE');assets.pop(path.name)
        if path.name not in assets:
            url=release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name)
            result=request(url,'POST',data,raw=True);assert result.get('digest')==sha,'Uploaded release hash mismatch'
    if release['draft'] or request('/releases/latest')['tag_name']!=tag:
        release=request('/releases/'+str(release['id']),'PATCH',{'tag_name':tag,'draft':False,'make_latest':'true'})
    latest=request('/releases/latest');assert latest['tag_name']==tag
    asset=next(a for a in latest['assets']if a['name']==archive.name);assert asset['digest']=='sha256:'+digest
    assert request('/git/ref/heads/characters')['object']['sha']==characters_commit
    report={'release':latest['html_url'],'addonDownload':asset['browser_download_url'],'addonSha256':digest,'mainCommit':main_commit,'charactersCommit':characters_commit,'characterIds':[c['id']for c in catalog['characters']],'published':True}
    evidence=ROOT/'Source/experiments/release-1.0';evidence.mkdir(exist_ok=True)
    (evidence/'github-publication.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['inspect','publish']);parser.add_argument('--replace-release-assets',action='store_true');parser.add_argument('--addon-only',action='store_true');parser.add_argument('--characters-only',action='store_true');parser.add_argument('--release-notes',type=Path);args=parser.parse_args()
    if args.action=='publish':publish(args.replace_release_assets,args.addon_only,args.characters_only,args.release_notes);raise SystemExit(0)
    repo=request('');branches=request('/branches');releases=request('/releases?per_page=5')
    tree=request('/git/trees/'+repo['default_branch']+'?recursive=1')
    work=ROOT/'temp/release-1.0';work.mkdir(parents=True,exist_ok=True)
    catalog=json.loads(base64.b64decode(request('/contents/catalog.json?ref=characters')['content']))
    (work/'remote-catalog.json').write_text(json.dumps(catalog,indent=2)+'\n')
    readme=base64.b64decode(request('/contents/README.md?ref=characters')['content']).decode('utf-8')
    (work/'remote-character-readme.md').write_text(readme,encoding='utf-8')
    print(json.dumps({'authenticated':bool(TOKEN),'defaultBranch':repo['default_branch'],'canPush':repo.get('permissions',{}).get('push'),'branches':[b['name']for b in branches],'releases':[{k:r[k]for k in('tag_name','draft','html_url')}for r in releases],'mainFiles':[n['path']for n in tree['tree']if n['type']=='blob'],'characters':[{'id':c['id'],'name':c['name'],'files':len(c['files'])}for c in catalog['characters']]},indent=2))
