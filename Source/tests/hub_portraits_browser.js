// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Check the real local Hub layout with the staged high-resolution character images.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const site=path.resolve('Dist/hotw-hub-site'),portraits=path.resolve('Dist/hotw-hub-portrait-updates')
const catalog=JSON.parse(fs.readFileSync(path.join(portraits,'catalog.json'))).characters.map(c=>({...c,sizeBytes:c.files.reduce((n,f)=>n+f.size,0)}))
const stub=`const catalog=${JSON.stringify(catalog)};export class Hub{
 constructor(){this.library={};this.connection={}}
 snapshot(){return {profile:'Local review',language:'en-US',locale:'en-US',connection:{port:12345,session:'review'},catalog,installed:[]}}
 async initialize(){return this.snapshot()} async refresh(){return this.snapshot()}
 async portrait(id){return new URL('portraits/'+id+'.png',location.href).href}
 async check_connection(){} }`
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage({viewport:{width:1260,height:850}}),errors=[]
  page.on('pageerror',e=>errors.push(String(e)))
  await page.route('http://127.0.0.1:27860/**',route=>{
   const name=new URL(route.request().url()).pathname.slice(1)||'index.html'
   if(name==='web-library.js')return route.fulfill({contentType:'text/javascript',body:stub})
   const image=name.match(/^portraits\/([a-z0-9_-]+)\.png$/)
   const file=image?path.join(portraits,'characters',image[1],'thumbnail.png'):path.join(site,name)
   const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.woff2':'font/woff2'}
   return route.fulfill({contentType:mime[path.extname(file)]||'application/octet-stream',body:fs.readFileSync(file)})
  })
  await page.goto('http://127.0.0.1:27860/')
  await page.getByRole('heading',{name:'Character catalog',exact:true}).waitFor()
  await page.waitForFunction(()=>[...document.querySelectorAll('.portrait img')].filter(e=>e.getBoundingClientRect().top<innerHeight).every(e=>e.complete&&e.naturalWidth===1024))
  const support=page.getByRole('link',{name:'Buy me a coffee',exact:true})
  assert.equal(await support.getAttribute('href'),'https://buymeacoffee.com/1matzh')
  assert((await support.boundingBox()).y<(await page.locator('#source').boundingBox()).y)
  assert.equal(await page.locator('.portrait img').first().evaluate(e=>getComputedStyle(e).objectFit),'cover')
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:'Dist/hotw-hub-portrait-updates/hub-preview.png'})
  assert.deepEqual(errors,[])
  console.log('PASS: 1024px character images fill the cards; support button precedes GitHub; no page errors.')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
