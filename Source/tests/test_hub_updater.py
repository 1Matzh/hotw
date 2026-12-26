# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Exercise native updater transactions, trust boundary and rollback on disk."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_DEFLATED
from io import BytesIO
import hashlib,json,os,sys,subprocess,time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
SCRIPT=(ROOT/'Source/addons/hotw-hub/mod/lua/common/hotw/hubUpdater.lua').read_bytes()
TARGET='/mods/hotw-hub-addon-1.0.0.zip'
def payload(version='1.1.0',extra=None,with_icon=True,legacy_version=None):
    output=BytesIO()
    with ZipFile(output,'w',ZIP_DEFLATED)as z:
        metadata={'id':'hotw-hub','schema':1,'protocol':1,'skeleton':'hotw-humanoid-v4','version':version}
        if legacy_version is not None:metadata['minimumHotwVersion']=legacy_version
        z.writestr('hotw/hub/addon.json',json.dumps(metadata))
        z.writestr('mod_info/hotwhub/info.json',json.dumps({'version':version,'icon':'icon.jpg'}))
        if with_icon:z.writestr('mod_info/hotwhub/icon.jpg',b'test icon')
        for path in('lua/common/hotw/hubAddon.lua','lua/common/hotw/hubBridge.lua','hotw/hub/index.html'):z.writestr(path,'test')
        if extra:z.writestr(extra,'untrusted')
    return output.getvalue()
def release(data,version='1.1.0',change=None):
    manifest={'schema':1,'repository':'1Matzh/hotw-hub','version':version,'name':'hotw-hub-addon-'+version+'.zip','size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'url':'https://raw.githubusercontent.com/1Matzh/hotw-hub/main/addon-updates/hotw-hub-addon-'+version+'.zip'}
    if change:manifest.update(change)
    message=json.dumps(manifest,separators=(',',':'))
    signature=subprocess.check_output(['node','-e',"const fs=require('fs'),c=require('crypto');const m=fs.readFileSync(0);process.stdout.write(c.sign('sha256',m,{key:fs.readFileSync('Source/private/hub-update-signing.pem'),padding:c.constants.RSA_PKCS1_PADDING}).toString('hex'))"],input=message.encode(),cwd=ROOT).decode()
    return {'manifest':message,'signature':signature}
class Runtime:
    def __init__(self,folder,rename_failure=False,mount_failure=False,current='1.0.0'):
        self.folder=Path(folder);self.lua=LuaRuntime(encoding=None,unpack_returned_tuples=True);self.renamed=False;self.rename_failure=rename_failure;self.mount_failure=mount_failure;self.z=None;self.uuid=0
        self.path(TARGET).parent.mkdir(parents=True,exist_ok=True);self.path(TARGET).write_bytes(b'old-addon')
        def read(path):
            if path==b'/hotw/hub/addon.json':return self.table({'schema':1,'version':current})
            if path==b'/hotw/hub/update-key.json':return self.table(json.loads((ROOT/'Source/tools/hub/update-key.json').read_text()))
            assert not path.startswith(b'/mod_info/'),'Updater consulted another mod’s metadata'
            p=self.path(path);return self.table(json.loads(p.read_text()))if p.exists()else None
        def write(path,value,*_):
            p=self.path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(self.python(value)));return True
        def rename(a,b):
            if self.rename_failure and b==TARGET.encode()and b'/temp/'in a:self.rename_failure=False;return -1
            try:self.path(a).rename(self.path(b));return 0
            except OSError:return -1
        def remove(path):self.path(path).unlink(missing_ok=True);return 0
        def mkdir(path):self.path(path).mkdir(parents=True,exist_ok=True);return True
        def mount():
            if self.mount_failure:self.mount_failure=False;return False
            return True
        def zip_open(path):
            try:self.z=ZipFile(self.path(path));return True
            except Exception:return False
        def uuid():self.uuid+=1;return ('uuid'+str(self.uuid)).encode()
        g=self.lua.globals()
        for name,value in {'jsonDecode':lambda value:self.table(json.loads(value)),'jsonReadFile':read,'jsonWriteFile':write,'py_path':lambda p:str(self.path(p)).encode(),'py_exists':lambda p:self.path(p).exists(),'py_mkdir':mkdir,'py_rename':rename,'py_remove':remove,'py_mount':mount,'py_zip_open':zip_open,'py_zip_list':lambda:self.table(["/"+name for name in self.z.namelist()]),'py_zip_read':lambda i:self.z.read(self.z.namelist()[int(i)-1]),'py_zip_close':lambda:self.z.close(),'py_uuid':uuid,'hashStringSHA256':lambda value:hashlib.sha256(value).hexdigest().encode()}.items():g[name.encode()]=value
        self.lua.execute(b'''
          local original=io.open;io.open=function(path,mode)return original(py_path(path),mode)end
          log=function()end;Engine={generateUUID=py_uuid};mounted=true;jobs={}
          core_modmanager={getModForFilename=function()return 'hub',{fullpath='/mods/hotw-hub-addon-1.0.0.zip'}end}
          FS={fileExists=function(_,p)return py_exists(p)end,directoryCreate=function(_,p)return py_mkdir(p)end,
           removeFile=function(_,p)return py_remove(p)end,renameFile=function(_,a,b)return py_rename(a,b)end,
           isMounted=function()return mounted end,unmount=function()mounted=false end,
           mountList=function()local ok=py_mount();mounted=ok;return ok end}
          core_online={download=function(url,callback,_,outfile,_,progress)jobs[#jobs+1]={url=url,callback=callback,outfile=outfile,progress=progress}end}
          ZipArchive=function()return {openArchiveName=function(_,p)return py_zip_open(p)end,getFileList=function()return py_zip_list()end,
           readFileEntryByIdx=function(_,i)return py_zip_read(i)end,close=function()py_zip_close()end}end
        ''')
        self.lua.execute(b'package.preload["hotw/hubSignature"]=function() '+(ROOT/'Source/addons/hotw-hub/mod/lua/common/hotw/hubSignature.lua').read_bytes()+b' end')
        self.updater=self.lua.execute(SCRIPT)
    def path(self,p):return self.folder/(p.decode()if isinstance(p,bytes)else p).lstrip('/')
    def table(self,value):
        if isinstance(value,dict):return self.lua.table_from({k.encode():self.table(v)for k,v in value.items()})
        if isinstance(value,list):return self.lua.table_from([self.table(v)for v in value])
        return value.encode()if isinstance(value,str)else value
    def python(self,value):
        if isinstance(value,bytes):return value.decode()
        if hasattr(value,'items'):return {self.python(k):self.python(v)for k,v in value.items()}
        return value
    def state(self):return self.updater[b'status']()[b'state']
    def metadata(self,data):return self.updater[b'acceptManifest'](json.dumps(data).encode(),self.updater[b'status']()[b'operation'])
    def complete(self,data):
        op=self.updater[b'status']()[b'operation'];target=self.updater[b'uploadPath'](len(data),op)
        self.path(target).write_bytes(data);self.updater[b'completePayload'](target,op)
with TemporaryDirectory()as directory:
    def instance(name,**kwargs):return Runtime(Path(directory)/name,**kwargs)
    data=payload();envelope=release(data);r=instance('success');started=r.updater[b'start']();assert r.state()==b'checking'
    assert r.updater[b'start']()[b'operation']==started[b'operation']
    begin=time.monotonic();r.metadata(envelope);elapsed=time.monotonic()-begin
    assert r.state()==b'downloading';r.complete(data)
    assert r.state()==b'restart'and r.path(TARGET).read_bytes()==data
    backups=list(r.path('/hotw/hub-update-backups').glob('*.zip'));assert len(backups)==1 and backups[0].read_bytes()==b'old-addon'
    assert r.updater[b'start']()[b'state']==b'restart'
    legacy=payload(legacy_version='99.0.0')
    r=instance('legacy-addon-metadata');r.updater[b'start']();r.metadata(release(legacy));r.complete(legacy)
    assert r.state()==b'restart'and r.path(TARGET).read_bytes()==legacy
    for mode,kwargs in [('rename',{'rename_failure':True}),('mount',{'mount_failure':True})]:
        r=instance(mode,**kwargs);r.updater[b'start']();r.metadata(envelope);r.complete(data)
        assert r.state()==b'error'and r.path(TARGET).read_bytes()==b'old-addon'and r.lua.globals().mounted
    r=instance('tamper');r.updater[b'start']();r.metadata(envelope);r.complete(data[:-1]+b'x')
    assert r.state()==b'error'and r.path(TARGET).read_bytes()==b'old-addon'
    for name,extra in [('core-file','lua/ge/extensions/hotw.lua'),('traversal','hotw/hub/../../evil.lua')]:
        bad=payload(extra=extra);r=instance(name);r.updater[b'start']();r.metadata(release(bad));r.complete(bad)
        assert r.state()==b'error'and r.path(TARGET).read_bytes()==b'old-addon'
    bad=payload(with_icon=False);r=instance('missing-icon');r.updater[b'start']();r.metadata(release(bad));r.complete(bad)
    assert r.state()==b'error'and r.path(TARGET).read_bytes()==b'old-addon'
    invalid=[('url',release(data,change={'url':'https://example.invalid/update.zip'})),('hash',release(data,change={'sha256':'x'})),('signature',{**envelope,'signature':'0'*512}),('message',{**envelope,'manifest':envelope['manifest'].replace('1.1.0','2.0.0')})]
    for name,bad in invalid:
        r=instance(name);r.updater[b'start']()
        try:r.metadata(bad);raise AssertionError('Invalid signed update accepted')
        except Exception as error:assert 'Invalid signed update accepted'not in str(error)
        assert r.state()==b'error'and r.path(TARGET).read_bytes()==b'old-addon'
    r=instance('same');r.updater[b'start']();r.metadata(release(payload('1.0.0'),'1.0.0'));assert r.state()==b'current'
    r=instance('cancel');op=r.updater[b'start']()[b'operation'];r.updater[b'abortUpload'](op);assert r.state()==b'error'
    r=instance('wrong-operation');r.updater[b'start']()
    try:r.updater[b'acceptManifest'](json.dumps(envelope).encode(),b'wrong');raise AssertionError('Wrong operation accepted')
    except Exception as error:assert 'Wrong operation accepted'not in str(error)
    assert r.state()==b'checking'
print(f'PASS: publisher RSA signature ({elapsed:.3f}s), verified update, rollback, tamper/path/core-file rejection, single-flight, cancellation and current-version handling.')
