// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const root=path.resolve('Dist/hotw-hub-site')
const stub=`
const characters=Array.from({length:60},(_,i)=>({id:'test-'+i,name:'Character '+(i+1),authors:['Zenkay','Neitancrost'],sizeBytes:1024}))
export class Hub{
 constructor(){this.library={};this.connection={};this.language='en-US'}
 locale(){return 'en-US'}
 snapshot(){return {profile:'Test game',language:'en-US',locale:'en-US',connection:{port:12345,session:'test'},catalog:characters,installed:[]}}
 async initialize(){return this.snapshot()}
 async refresh(){globalThis.catalogReads=(globalThis.catalogReads||0)+1;return this.snapshot()}
 async portrait(){return ''}
 async check_connection(){}
}
`
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage({viewport:{width:1200,height:650}}),errors=[]
  page.on('pageerror',error=>errors.push(String(error)))
  await page.route('https://1matzh.github.io/hotw-hub/**',route=>{
   const name=new URL(route.request().url()).pathname.slice('/hotw-hub/'.length)||'index.html',file=path.resolve(root,name)
   if(!file.startsWith(root+path.sep))return route.fulfill({status:403,body:''})
   if(process.env.HOTW_HUB_LIVE&&name!=='web-library.js')return route.continue()
   const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.woff2':'font/woff2'}
   return route.fulfill({contentType:mime[path.extname(file)]||'application/octet-stream',body:name==='web-library.js'?stub:fs.readFileSync(file)})
  })
  await page.goto('https://1matzh.github.io/hotw-hub/')
  await page.getByRole('heading',{name:'Character catalog',exact:true}).waitFor()
  const credit=page.locator('.card-author').first()
  assert.equal(await credit.innerText(),'by Zenkay and Neitancrost')
  assert.equal(await credit.locator('.author-separator').innerText(),' and ')
  const colors=await credit.evaluate(e=>({by:getComputedStyle(e).color,and:getComputedStyle(e.querySelector('.author-separator')).color,name:getComputedStyle(e.querySelector('.author-name')).color}))
  assert.equal(colors.and,colors.by);assert.notEqual(colors.name,colors.by)
  await page.evaluate(()=>document.fonts.ready)
  const results=[]
  for(const viewport of [{width:1200,height:650},{width:1450,height:1100},{width:850,height:1100},{width:1200,height:1100}]){
   await page.setViewportSize(viewport)
   await page.waitForFunction(()=>{
    const cards=document.getElementById('cards'),first=cards.firstElementChild
    if(!first)return false
    const gap=parseFloat(getComputedStyle(cards).columnGap)||0
    const columns=Math.max(1,Math.floor((cards.clientWidth+gap)/(first.getBoundingClientRect().width+gap)))
    const count=cards.children.length,viewport=document.querySelector('.workspace').getBoundingClientRect()
    return count>0&&(count===60||count%columns===0&&cards.getBoundingClientRect().bottom>=viewport.bottom)
   },null,{timeout:5000})
   const layout=await page.evaluate(()=>{
    const cards=document.getElementById('cards'),first=cards.firstElementChild,gap=parseFloat(getComputedStyle(cards).columnGap)||0
    return{columns:Math.floor((cards.clientWidth+gap)/(first.getBoundingClientRect().width+gap)),count:cards.children.length,scrollTop:document.querySelector('.workspace').scrollTop}
   })
   assert.equal(layout.scrollTop,0,'Resizing required a scroll before loading more characters')
   assert(layout.count<60,'Viewport filling eagerly loaded the entire catalog')
   results.push({...viewport,...layout})
  }
  const before=await page.locator('.card').count(),reads=await page.evaluate(()=>catalogReads)
  await page.locator('.workspace').evaluate(node=>{node.scrollTop=node.scrollHeight})
  await page.waitForFunction(count=>document.querySelectorAll('.card').length>count,before,{timeout:5000})
  assert.equal(await page.evaluate(()=>catalogReads),reads,'Resizing or scrolling fetched the catalog again')
  assert.deepEqual(errors,[])
  console.log('PASS: complete rows and available viewport space fill automatically on first load and resize; scrolling stays incremental.',results)
 }finally{await browser.close()}
})().catch(error=>{console.error(String(error));process.exitCode=1})
