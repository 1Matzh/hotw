// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),crypto=require('node:crypto'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const user=process.argv[2],root=path.resolve('.'),reportPath=path.join(root,'temp/addon-updater/native-http.json')
const session=JSON.parse(fs.readFileSync(path.join(user,'settings/hotw_auto_update_session.json'))),url=new URL(session.url),token=new URLSearchParams(url.hash.slice(1)).get('session')
const hash=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const addon=path.join(user,'mods/hotw-hub-addon-1.0.0.zip'),base=path.join(user,'mods/hotw-100.zip')
const before={addon:hash(addon),base:hash(base)}
function request(method,body){return new Promise((resolve,reject)=>{
 const bytes=body===undefined?'':JSON.stringify(body),req=http.request(url.origin+'/addon-update',{method,headers:{Origin:url.origin,Authorization:'Bearer '+token,'Content-Length':Buffer.byteLength(bytes)}},response=>{
  let result='';response.on('data',part=>result+=part);response.on('end',()=>resolve({code:response.statusCode,value:JSON.parse(result)}))
 });req.on('error',reject);req.setTimeout(20000,()=>req.destroy(Error('Bridge timeout')));req.end(bytes)
})}
;(async()=>{
 assert.equal((await request('POST',{url:'https://example.invalid/update.zip'})).code,403)
 assert.equal((await request('GET')).value.state,'idle')
 const stage=path.join(root,'Dist/hotw-hub-signed-update'),envelope=JSON.parse(fs.readFileSync(path.join(stage,'latest.json'))),manifest=JSON.parse(envelope.manifest)
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage({viewport:{width:1260,height:850}})
  await page.addInitScript(()=>{window.opened=[];window.open=(...args)=>{window.opened.push(args);return null}})
  await page.route('https://raw.githubusercontent.com/1Matzh/hotw-hub/main/addon-updates/**',route=>{
   const name=new URL(route.request().url()).pathname.split('/').at(-1)
   assert(['latest.json',manifest.name].includes(name));return route.fulfill({contentType:name.endsWith('.json')?'application/json':'application/zip',body:fs.readFileSync(path.join(stage,name))})
  })
  const releaseRoot='https://github.com/1Matzh/hotw-hub/releases'
  const tag='v'+manifest.version
  await page.route('https://api.github.com/repos/1Matzh/hotw-hub/releases/latest',route=>route.fulfill({contentType:'application/json',body:JSON.stringify({tag_name:tag,html_url:releaseRoot+'/tag/'+tag,assets:[{name:manifest.name,state:'uploaded',size:manifest.size,browser_download_url:releaseRoot+'/download/'+tag+'/'+manifest.name}]})}))
  await page.route('https://raw.githubusercontent.com/1Matzh/hotw-hub/characters/**',route=>{
   const name=new URL(route.request().url()).pathname.split('/characters/').slice(1).join('/characters/')
   const file=path.join(root,'Dist/hotw-character-catalog',name)
   return route.fulfill({contentType:name.endsWith('.json')?'application/json':'image/png',body:fs.readFileSync(file)})
  })
  await page.goto(session.url);await page.locator('#addon-update').waitFor({state:'visible'})
  await page.locator('#addon-update').click()
  await page.waitForFunction(()=>document.querySelector('#status-message').textContent.includes('previous addon')||document.querySelector('#addon-update').disabled&&/Restart required|Reinicialização necessária|Reinicie/.test(document.querySelector('#addon-update').getAttribute('aria-label')||'')||/Addon atualizado|Addon updated/.test(document.querySelector('#status-message').textContent),{timeout:30000})
  assert.equal((await page.evaluate(()=>window.opened)).length,0)
  await page.screenshot({path:path.join(root,'temp/addon-updater/native-ui.png')})
 }finally{await browser.close()}
 const stages=[],deadline=Date.now()+30000;let result
 while(Date.now()<deadline){
  result=(await request('GET')).value
  if(stages.at(-1)!==result.state){stages.push(result.state);console.log('Updater stage:',result.state)}
  if(result.state==='restart'||result.state==='error'||result.state==='current')break
  await new Promise(resolve=>setTimeout(resolve,500))
 }
 assert.equal(result.state,'restart',result.diagnostic||result.error||JSON.stringify(result));assert(result.restartRequired)
 const pending=JSON.parse(fs.readFileSync(path.join(user,'hotw/hub-addon-update.json')))
 assert.equal(hash(addon),pending.sha256);assert.notEqual(hash(addon),before.addon)
 assert.equal(hash(path.join(user,pending.backup.replace(/^\//,''))),before.addon)
 assert.equal(hash(base),before.base,'Main mod was modified')
 assert.equal(hash(addon),manifest.sha256,'Installed ZIP differs from signed payload')
 const report={success:true,stages,restartRequired:true,oldArchiveReplaced:true,backupVerified:true,mainModUnchanged:true,publisherSignature:true,browserTransfer:true,noExternalWindow:true,installedSha256:hash(addon)}
 fs.writeFileSync(reportPath,JSON.stringify(report,null,2));fs.writeFileSync(path.join(user,'settings/hotw_auto_update_done.json'),JSON.stringify({success:true}))
 console.log('PASS: browser transfer, publisher signature, SHA-256, ZIP replacement, rollback copy and restart reminder; main mod unchanged.')
})().catch(error=>{fs.writeFileSync(reportPath,JSON.stringify({success:false,error:String(error)},null,2));console.error(String(error));process.exitCode=1})
