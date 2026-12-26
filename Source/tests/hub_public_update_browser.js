// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true})
 try{
  const page=await browser.newPage()
  await page.route('http://127.0.0.1:27861/',route=>route.fulfill({contentType:'text/html',body:'<!doctype html><title>HOTW published update verification</title>'}))
  await page.goto('http://127.0.0.1:27861/')
  const key=JSON.parse(fs.readFileSync('Source/tools/hub/update-key.json'))
  const report=await page.evaluate(async key=>{
   const fetchJSON=async url=>{const response=await fetch(url,{cache:'no-store'});if(!response.ok)throw Error('HTTP '+response.status);return response.json()}
   const root='https://raw.githubusercontent.com/1Matzh/hotw-hub/main/addon-updates/'
   const envelope=await fetchJSON(root+'latest.json'),manifest=JSON.parse(envelope.manifest)
   const fromHex=hex=>Uint8Array.from(hex.match(/../g),part=>parseInt(part,16))
   const modulus=btoa(String.fromCharCode(...fromHex(key.modulus))).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'')
   const publicKey=await crypto.subtle.importKey('jwk',{kty:'RSA',n:modulus,e:'AQAB',alg:'RS256',ext:true},{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify'])
   if(!await crypto.subtle.verify('RSASSA-PKCS1-v1_5',publicKey,fromHex(envelope.signature),new TextEncoder().encode(envelope.manifest)))throw Error('Invalid publisher signature')
   if(manifest.url!==root+manifest.name)throw Error('Unexpected payload URL')
   const response=await fetch(manifest.url,{cache:'no-store'});if(!response.ok)throw Error('Payload HTTP '+response.status)
   const bytes=await response.arrayBuffer(),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n=>n.toString(16).padStart(2,'0')).join('')
   if(bytes.byteLength!==manifest.size||hash!==manifest.sha256)throw Error('Published payload differs from signed manifest')
   const release=await fetchJSON('https://api.github.com/repos/1Matzh/hotw-hub/releases/latest')
   if(!release.assets.some(a=>a.name===manifest.name&&a.digest==='sha256:'+hash))throw Error('Release ZIP differs from update mirror')
   return {success:true,browserCors:true,publisherSignature:true,releaseMatchesMirror:true,version:manifest.version,sha256:hash,size:bytes.byteLength}
  },key)
  const expected=JSON.parse(fs.readFileSync('Source/experiments/release-1.0/github-publication.json'))
  assert.equal(report.sha256,expected.addonSha256)
  fs.writeFileSync('Source/experiments/release-1.0/addon-update-public.json',JSON.stringify(report,null,2)+'\n')
  console.log('PASS: public browser HTTPS/CORS, publisher signature, payload SHA-256 and GitHub release/mirror equality.')
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
