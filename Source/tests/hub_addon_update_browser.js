// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const site=path.resolve('Dist/hotw-hub-site'),assets=path.resolve('Dist/hotw-character-catalog'),output=path.resolve('Source/experiments/release-1.0')
fs.mkdirSync(output,{recursive:true})
const catalog=JSON.parse(fs.readFileSync(path.join(assets,'catalog.json'))).characters.map(c=>({...c,sizeBytes:c.files.reduce((n,f)=>n+f.size,0)}))
const stub=`const catalog=${JSON.stringify(catalog)};export class Hub{
 constructor(){this.library={};this.connection={capabilities:{addonUpdate:true}};this.updateStep=-1}
 snapshot(){return {profile:'BeamNG.drive',language:'pt_BR',locale:'pt_BR',connection:{port:12345,session:'preview'},catalog,installed:[]}}
 async initialize(){return this.snapshot()} async refresh(){return this.snapshot()}
 async portrait(id){return new URL('portraits/'+id+'.png',location.href).href} async check_connection(){}
 async update_addon(){globalThis.addonStarts=(globalThis.addonStarts||0)+1;this.updateStep=0;return {state:'checking'}}
 async addon_update_status(){if(this.updateStep<0)return {state:'idle'};return [{state:'downloading',downloaded:250000,total:500000},{state:'verifying'},{state:'restart',restartRequired:true,version:'1.1.0'}][Math.min(this.updateStep++,2)]} }`
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage({viewport:{width:1260,height:850}}),errors=[]
  page.on('pageerror',e=>errors.push(String(e)))
  await page.addInitScript(()=>{window.opened=[];window.open=(...args)=>{window.opened.push(args);return null}})
  let available=false
  await page.route('https://api.github.com/repos/1Matzh/hotw-hub/releases/latest',route=>route.fulfill({contentType:'application/json',body:JSON.stringify({tag_name:available?'v1.1.0':'v1.0.0',html_url:`https://github.com/1Matzh/hotw-hub/releases/tag/v${available?'1.1.0':'1.0.0'}`,assets:[{name:`hotw-hub-addon-${available?'1.1.0':'1.0.0'}.zip`,state:'uploaded',size:500000,browser_download_url:`https://github.com/1Matzh/hotw-hub/releases/download/v${available?'1.1.0':'1.0.0'}/hotw-hub-addon-${available?'1.1.0':'1.0.0'}.zip`}]})}))
  await page.route('http://127.0.0.1:27860/**',route=>{
   const name=new URL(route.request().url()).pathname.slice(1)||'index.html'
   if(name==='web-library.js')return route.fulfill({contentType:'text/javascript',body:stub})
   const image=name.match(/^portraits\/([a-z0-9_-]+)\.png$/)
   const file=image?path.join(assets,'characters',image[1],'thumbnail.png'):path.join(site,name)
   const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.woff2':'font/woff2'}
   return route.fulfill({contentType:mime[path.extname(file)]||'application/octet-stream',body:fs.readFileSync(file)})
  })
  await page.goto('http://127.0.0.1:27860/')
  await page.waitForLoadState('networkidle');assert(await page.locator('#addon-update').isHidden())
  available=true;await page.reload();await page.locator('#addon-update').waitFor({state:'visible'})
  const update=await page.locator('#addon-update').boundingBox(),support=await page.locator('#support').boundingBox()
  assert(update.y+update.height<support.y,'Update button is not above the heart')
  await page.waitForFunction(()=>[...document.querySelectorAll('.portrait img')].filter(e=>e.getBoundingClientRect().top<innerHeight).every(e=>e.complete&&e.naturalWidth>0))
  await page.evaluate(()=>document.fonts.ready);await page.locator('#addon-update').hover()
  await page.locator('#addon-update-label').waitFor({state:'visible'})
  await page.screenshot({path:path.join(output,'hub-update-available.png')})
  await page.locator('#addon-update').click()
  await page.locator('#status-message').filter({hasText:'Addon atualizado. Reinicie o BeamNG.drive para concluir.'}).waitFor()
  assert(await page.locator('#addon-update').isDisabled())
  const opened=await page.evaluate(()=>window.opened)
  assert.equal(opened.length,0);assert.equal(await page.evaluate(()=>addonStarts),1)
  await page.screenshot({path:path.join(output,'hub-update-restart-required.png')})
  assert.deepEqual(errors,[])
  fs.writeFileSync(path.join(output,'addon-update-browser.json'),JSON.stringify({success:true,previewCurrentVersion:'1.0.0',previewAvailableVersion:'1.1.0',sameVersionHidden:true,buttonAboveHeart:true,automaticUpdate:true,noExternalWindow:true,restartRequired:true},null,2))
  console.log('PASS: update hidden at current version; native update starts once without opening a browser; progress and persistent restart reminder.')
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
