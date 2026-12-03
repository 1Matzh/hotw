// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage({locale:'en-US',viewport:{width:1080,height:760}})
  if(process.env.HOTW_HUB_CATALOG_DIR){
   const catalogRoot=path.resolve(process.env.HOTW_HUB_CATALOG_DIR)
   await page.route('https://raw.githubusercontent.com/1Matzh/hotw-hub/characters/**',async route=>{
    const relative=new URL(route.request().url()).pathname.slice('/1Matzh/hotw-hub/characters/'.length),file=path.resolve(catalogRoot,relative)
    if(!file.startsWith(catalogRoot+path.sep))return route.fulfill({status:403,body:''})
    return route.fulfill({headers:{'access-control-allow-origin':'*'},body:fs.readFileSync(file)})
   })
  }
  if(process.env.HOTW_HUB_SITE_DIR){
   const root=path.resolve(process.env.HOTW_HUB_SITE_DIR),types={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.png':'image/png','.woff2':'font/woff2'}
   await page.route('https://1matzh.github.io/hotw-hub/**',async route=>{
    const relative=new URL(route.request().url()).pathname.slice('/hotw-hub/'.length)||'index.html',file=path.resolve(root,relative)
    if(!file.startsWith(root+path.sep))return route.fulfill({status:403,body:''})
    return route.fulfill({contentType:types[path.extname(file)]||'application/octet-stream',body:fs.readFileSync(file)})
   })
  }
  await page.goto('https://1matzh.github.io/hotw-hub/')
  await page.getByRole('heading',{name:'Open HOTW Hub from BeamNG.drive',exact:true}).waitFor()
  await page.waitForFunction(()=>document.querySelector('#choose-setup').hidden)
  assert.equal(await page.locator('#support svg').getAttribute('data-icon'),'heart')
  assert(await page.locator('#main-view').isHidden())
  const verified=await page.evaluate(async()=>{
   const {Library}=await import('./web-library.js')
   const storage=await navigator.storage.getDirectory()
   const name='hub-catalog-test-'+crypto.randomUUID()
   const root=await storage.getDirectoryHandle(name,{create:true})
   try{
    await root.getDirectoryHandle('settings',{create:true})
    await root.getDirectoryHandle('mods',{create:true})
    const library=await new Library(root).connect()
    await library.refresh()
    if(!library.catalog.size)throw Error('The public catalog is empty')
    for(const id of library.catalog.keys())await library.change(id,'download')
    const installed=await library.installed()
    if(installed.length!==library.catalog.size||installed.some(entry=>entry.local||entry.updateAvailable)){
     throw Error('Downloaded characters were not registered as current catalog installs.')
    }
    return{catalogCharacters:library.catalog.size,verifiedCharacters:installed.map(entry=>entry.id)}
   }finally{
    await storage.removeEntry(name,{recursive:true})
   }
  })
  const output=path.resolve('Source/experiments/hub-web');fs.mkdirSync(output,{recursive:true})
  await page.screenshot({path:path.join(output,'outside-game.png')})
  fs.writeFileSync(path.join(output,'public-browser-result.json'),JSON.stringify({success:true,outsideGameBlocked:true,...verified},null,2))
  // Keep the browser in English and save Portuguese to reproduce the startup
  // race independently from automatic system-language detection.
  await page.evaluate(async()=>{
   const {Hub}=await import('./web-library.js'),languages=await fetch('./languages.json').then(r=>r.json())
   await new Hub(languages.languages).set_language('pt_BR')
  })
  await page.route('**/languages.json',async route=>{await new Promise(resolve=>setTimeout(resolve,1000));await route.fallback()})
  await page.addInitScript(()=>{
   window.startupPaints=[]
   const visible=node=>node&&node.getClientRects().length&&getComputedStyle(node).visibility!=='hidden'
   function sample(){
    const title=document.getElementById('setup-title'),connect=document.getElementById('choose-setup')
    if(visible(title)||visible(connect))startupPaints.push({title:visible(title)?title.textContent:null,connect:Boolean(visible(connect))})
    if(!window.stopStartupCapture)requestAnimationFrame(sample)
   }
   requestAnimationFrame(sample)
  })
  await page.reload()
  await page.getByRole('heading',{name:'Abra o HOTW Hub pelo BeamNG.drive',exact:true}).waitFor()
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>{window.stopStartupCapture=true;resolve()})))
  const paints=await page.evaluate(()=>startupPaints)
  assert(paints.length>0,'No translated startup frame was captured')
  assert(paints.every(frame=>!frame.connect&&frame.title==='Abra o HOTW Hub pelo BeamNG.drive'),'Startup displayed untranslated text or an obsolete connection button')
  console.log('PASS: saved Portuguese is applied before the first startup screen, including with a delayed language download.')
  console.log('PASS: website blocks direct access; all catalog characters downloaded, verified and installed in an isolated browser library.',verified)
 }finally{await browser.close()}
})().catch(error=>{console.error(String(error));process.exitCode=1})
