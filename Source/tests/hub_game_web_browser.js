// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),crypto=require('node:crypto'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const root=path.resolve('Dist/hotw-hub-site'),output=path.resolve('Source/experiments/hub-web');fs.mkdirSync(output,{recursive:true})
const sessionData=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),launch=new URL(sessionData.url),parameters=new URLSearchParams(launch.hash.slice(1))
const capability={port:parameters.get('port'),session:parameters.get('session')}
console.log('Launch capability:',JSON.stringify({port:capability.port,length:capability.session?.length,valid:/^[0-9a-f]{64}$/.test(capability.session||'')}))
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.woff2':'font/woff2'}
const png=fs.readFileSync('Source/mod/ui/ui-vue/mods/hotw/assets/characters/default.png')
const bulk=process.env.HOTW_HUB_BENCHMARK?Buffer.alloc(12*1024*1024,7):null
function fixture(version=1){
  const id='test_driver',name='Test Driver '+version,authors=['Zenkay','Neitancrost']
  const values={
    'character.json':JSON.stringify({id,name,authors}),
    'fullbody.json':JSON.stringify({meshes:{},skeletonProfile:'hotw-humanoid-v4',boneCount:74}),'feet.json':JSON.stringify({contacts:{}}),
    'materials.json':JSON.stringify({hotw_character_test_driver_skin:{class:'Material',name:'hotw_character_test_driver_skin',mapTo:'hotw_character_test_driver_skin',Stages:[{baseColorMap:'/hotw/characters/test_driver/textures/skin.png'}]}}),
    'colors.json':'[]','thumbnail.png':png,'textures/skin.png':png,
    'fullbody.xml':`<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema"><asset><contributor><author>${version}</author></contributor></asset></COLLADA>`
  }
  const assets=Object.fromEntries(Object.entries(values).map(([name,data])=>[name,Buffer.isBuffer(data)?data:Buffer.from(data)]))
  if(bulk)assets['textures/benchmark.dds']=bulk
  return {assets,entry:{id,name,authors,createdAt:'2026-01-01T12:00:00Z',updatedAt:'2026-11-01T12:00:00Z',files:Object.entries(assets).map(([name,data])=>({path:name,size:data.length,sha256:crypto.createHash('sha256').update(data).digest('hex')}))}}
}
;(async()=>{
 let browser,page,passed=false
 const timings={}
 const recordTiming=()=>{if(process.env.HOTW_HUB_BENCHMARK)fs.writeFileSync(path.join(output,process.env.HOTW_HUB_BENCHMARK+'-timings.json'),JSON.stringify(timings,null,2));console.log('Timing:',JSON.stringify(timings))}
 try{
  browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
  page=await browser.newPage({locale:'en-US',viewport:{width:1080,height:760}})
  const errors=[];page.on('pageerror',e=>errors.push(String(e)))
  const nativeRequest=(endpoint,options={})=>new Promise((resolve,reject)=>{
   const request=http.request(launch.origin+endpoint,{method:options.method||'GET',headers:{Origin:launch.origin,Authorization:`Bearer ${capability.session}`,...options.headers}},response=>{
    const chunks=[];response.on('data',data=>chunks.push(data));response.on('end',()=>resolve({status:response.statusCode,headers:response.headers,body:Buffer.concat(chunks).toString()}))
   });request.on('error',reject);request.end(options.body)
  })
  const preferences=await nativeRequest('/preferences')
  assert.equal(preferences.status,200);assert(JSON.parse(preferences.body).gameLanguage,'Game language missing')
  const chosen=JSON.stringify({language:'en-US'})
  assert.equal((await nativeRequest('/preferences',{method:'PUT',body:chosen,headers:{'Content-Length':Buffer.byteLength(chosen)}})).status,200)
  let pack=fixture(),bad=false,remoteRemoved=false
  await page.route('https://raw.githubusercontent.com/1Matzh/hotw-hub/characters/**',async route=>{
   const name=route.request().url().split('/characters/').slice(1).join('/characters/')
   if(name==='catalog.json')return route.fulfill({contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'},body:JSON.stringify({schema:1,characters:remoteRemoved?[]:[pack.entry]})})
   const local=name.replace('characters/test_driver/',''),data=pack.assets[local]
   return route.fulfill({status:data?200:404,headers:{'Access-Control-Allow-Origin':'*'},body:data?(bad&&local==='fullbody.xml'?Buffer.alloc(data.length,32):data):''})
  })
  await page.goto(launch.origin+'/hub/')
  await page.getByRole('heading',{name:'Open HOTW Hub from BeamNG.drive',exact:true}).waitFor()
  await page.waitForFunction(()=>document.querySelector('#choose-setup').hidden)
  assert(await page.locator('#main-view').isHidden(),'Outside access unlocked the catalog')
  assert.equal(await page.evaluate(()=>typeof window.showDirectoryPicker==='function'),true)
  await page.goto(sessionData.url)
  assert.equal(new URL(page.url()).origin,launch.origin)
  const staticResponse=await nativeRequest('/hub/index.html')
  assert.equal(staticResponse.status,200)
  assert(staticResponse.headers['content-security-policy'].includes("frame-ancestors 'none'"))
  assert.equal((await nativeRequest('/session',{headers:{Origin:'https://attacker.invalid'}})).status,403)
  assert.equal((await nativeRequest('/session',{headers:{Authorization:'Bearer invalid'}})).status,403)
  await page.getByRole('button',{name:'Download',exact:true}).waitFor({timeout:45000}).catch(async e=>{console.error(await page.locator('body').innerText(),errors);throw e})
  assert((await page.locator('.card-author').first().innerText()).includes('by Zenkay and Neitancrost'))
  assert.equal(await page.locator('.window-controls').count(),0)
  const read=async name=>page.evaluate(async({capability,name})=>{
   const {GameConnection}=await import('./game-files.js'),connection=new GameConnection(capability.port,capability.session)
   return(await connection.request('file','characters/test_driver/'+name)).text()
  },{capability,name})
  let started=Date.now()
  await page.getByRole('button',{name:'Download',exact:true}).click()
  await page.getByText('Installed',{exact:true}).waitFor({timeout:60000})
  timings.installMs=Date.now()-started
  recordTiming()
  assert.equal(JSON.parse(await read('character.json')).name,'Test Driver 1')
  assert.deepEqual(JSON.parse(await read('character.json')).authors,['Zenkay','Neitancrost'])
  pack=fixture(2);await page.reload();await page.getByRole('button',{name:'Update',exact:true}).waitFor({timeout:45000})
  started=Date.now()
  await page.getByRole('button',{name:'Update',exact:true}).click();await page.getByText('Installed',{exact:true}).waitFor({timeout:60000})
  timings.updateMs=Date.now()-started
  recordTiming()
  assert.equal(JSON.parse(await read('character.json')).name,'Test Driver 2')
  pack=fixture(3)
  const rolledBack=await page.evaluate(async capability=>{
   const {GameConnection}=await import('./game-files.js'),{Library}=await import('./web-library.js')
   const connection=new GameConnection(capability.port,capability.session),library=await new Library(await connection.connect()).connect()
   await library.refresh()
   const original=GameConnection.prototype.request;let failed=false,rejected=false
   GameConnection.prototype.request=async function(endpoint,path,method,...args){
    if(!failed&&endpoint==='file'&&path==='characters/test_driver/materials.json'&&method==='PUT'){failed=true;throw Error('Simulated interrupted upload')}
    return original.call(this,endpoint,path,method,...args)
   }
   try{await library.change('test_driver','update')}catch{rejected=true}finally{GameConnection.prototype.request=original}
   return failed&&rejected
  },capability)
  assert(rolledBack,'Interrupted update did not fail as expected')
  assert.equal(JSON.parse(await read('character.json')).name,'Test Driver 2','Rollback lost the installed character')
  pack=fixture(2)
  await page.locator('#settings').click();await page.locator('#language').selectOption('pt_BR')
  await page.getByRole('heading',{name:'Configurações',exact:true}).waitFor();await page.screenshot({path:path.join(output,'settings-game.png')})
  await page.reload();await page.locator('#settings').click();await page.getByRole('heading',{name:'Configurações',exact:true}).waitFor()
  await page.locator('#language').selectOption('en-US')
  assert.equal(await page.locator('#connection-port').textContent(),capability.port)
  assert((await page.locator('#connection-session').textContent()).includes(capability.session.slice(0,8)))
  started=Date.now();await page.locator('#installed-tab').click()
  const installedCard=page.getByRole('article').filter({has:page.getByRole('heading',{name:'Test Driver 2',exact:true})})
  await installedCard.getByRole('button',{name:'Remove',exact:true}).waitFor();await page.screenshot({path:path.join(output,'installed-game.png')})
  timings.installedTabMs=Date.now()-started
  recordTiming()
  assert(await installedCard.getByRole('button',{name:'Remove',exact:true}).isEnabled())
  remoteRemoved=true;await page.locator('#catalog-tab').click();await page.getByRole('heading',{name:'No characters available',exact:true}).waitFor()
  await page.locator('#installed-tab').click();await installedCard.getByRole('button',{name:'Remove',exact:true}).click()
  started=Date.now()
  await Promise.all([page.locator('#transfer').waitFor({state:'visible'}),page.getByRole('dialog').getByRole('button',{name:'Remove',exact:true}).click()])
  assert((await page.locator('#transfer-message').textContent()).startsWith('Removing'))
  await installedCard.waitFor({state:'hidden',timeout:60000})
  timings.removeMs=Date.now()-started
  recordTiming()
  remoteRemoved=false;bad=true;await page.locator('#catalog-tab').click();await page.getByRole('button',{name:'Download',exact:true}).click()
  await page.locator('#status').filter({hasText:'Character file verification failed.'}).waitFor()
  const denied=await page.evaluate(async capability=>{
   const {GameConnection}=await import('./game-files.js'),connection=new GameConnection(capability.port,capability.session)
   let rejected=0
   for(const p of ['../settings/settings.json','characters/test_driver/evil.lua','characters/test_driver/../default/character.json'])try{await connection.request('file',p,'PUT','bad')}catch{rejected++}
   return rejected
  },capability)
  assert.equal(denied,3,'Bridge allowed a file outside the character whitelist')
  for(const body of ['<not-collada/>','<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema"><instance_geometry url="https://example.invalid/unused"/></COLLADA>']){
   const response=await nativeRequest('/file?path=characters%2Ftest_driver%2Ffullbody.xml',{method:'PUT',body,headers:{'Content-Length':Buffer.byteLength(body)}})
   assert.equal(response.status,403,'Native bridge accepted an invalid model')
  }
  assert.equal((await nativeRequest('/hub/../settings/settings.json')).status,403)
  assert.deepEqual(errors,[])
  if(process.env.HOTW_HUB_CLOSE_GAME_TEST){
   const reportPath=path.join(path.dirname(process.argv[2]),'hotw_horn_validation.json'),sessionTime=fs.statSync(process.argv[2]).mtimeMs
   const deadline=Date.now()+240000
   while(!(fs.existsSync(reportPath)&&fs.statSync(reportPath).mtimeMs>sessionTime&&JSON.parse(fs.readFileSync(reportPath)).finished)){
    if(Date.now()>deadline)throw Error('Timed out waiting for native validation before shutdown test')
    await new Promise(resolve=>setTimeout(resolve,1000))
   }
   fs.writeFileSync(path.join(path.dirname(process.argv[2]),'hotw_hub_test_done.json'),JSON.stringify({success:true}))
   await page.getByRole('heading',{name:'Connection lost',exact:true}).waitFor({timeout:30000})
   assert(await page.locator('#main-view').isHidden())
   assert(!(await page.locator('body').innerText()).includes('Failed to fetch'))
   assert.equal(await page.evaluate(()=>sessionStorage.getItem('hotw-game-session')),null)
   await page.screenshot({path:path.join(output,'connection-lost.png')})
  }
  const result={success:true,outsideGameBlocked:true,automaticProfile:true,realGameFilesystem:true,installed:true,updated:true,rollback:true,unpublishedRemoval:true,hashRejection:true,scopedFiles:true,persistedSession:true,persistedLanguage:true,connectionLost:Boolean(process.env.HOTW_HUB_CLOSE_GAME_TEST),timings}
  fs.writeFileSync(path.join(output,'native-browser-result.json'),JSON.stringify(result,null,2))
  if(process.env.HOTW_HUB_BENCHMARK)fs.writeFileSync(path.join(output,process.env.HOTW_HUB_BENCHMARK+'-timings.json'),JSON.stringify(timings,null,2))
  console.log('Native Hub timings:',JSON.stringify(timings))
  console.log('PASS: locally served Hub to real BeamNG Lua bridge without browser permission overrides, install/update/removal, hash and native model verification, session/origin checks, language persistence and path boundaries.')
  passed=true
 }finally{
  if(page)try{await page.evaluate(async capability=>{
   const {GameConnection}=await import('./game-files.js'),{Library}=await import('./web-library.js')
   const connection=new GameConnection(capability.port,capability.session),library=await new Library(await connection.connect()).connect()
   if((await library.installed()).some(c=>c.id==='test_driver'&&!c.local))await library.change('test_driver','remove')
  },capability)}catch{}
  if(browser)await browser.close()
 }
 if(passed&&!process.env.HOTW_HUB_KEEP_GAME)fs.writeFileSync(path.join(path.dirname(process.argv[2]),'hotw_hub_test_done.json'),JSON.stringify({success:true}))
})().catch(error=>{console.error(String(error).replace(/[a-f0-9]{64}/g,'[session]'));process.exitCode=1})
