// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const fs=require('node:fs'),assert=require('node:assert/strict')
;(async()=>{
 const source=fs.readFileSync('Source/tools/hub/addon-update.js','utf8')
 const {newer,parseUpdate,checkForUpdate}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'))
 assert(newer('v1.1.0','1.0.0'));assert(newer('1.0.1','1.0.0'));assert(newer('2.0.0','1.9.9'))
 for(const v of ['1.0.0','0.9.9','v1.0.0-beta','1.0','v01.1.0','1.0.0/path','999999999.1.0'])assert(!newer(v,'1.0.0'),v)
 const release={tag_name:'v1.1.0',draft:false,prerelease:false,html_url:'https://github.com/1Matzh/hotw-hub/releases/tag/v1.1.0',assets:[{name:'hotw-hub-addon-1.1.0.zip',state:'uploaded',size:500000,browser_download_url:'https://github.com/1Matzh/hotw-hub/releases/download/v1.1.0/hotw-hub-addon-1.1.0.zip'}]}
 assert.equal(parseUpdate(release,'1.0.0').version,'1.1.0')
 assert.equal(parseUpdate(release,'1.1.0'),null)
 assert.equal(parseUpdate({...release,prerelease:true},'1.0.0'),null)
 assert.equal(parseUpdate({...release,draft:true},'1.0.0'),null)
 for(const asset of [{...release.assets[0],browser_download_url:'https://example.invalid/update.zip'},{...release.assets[0],name:'other.zip'},{...release.assets[0],size:20000000}])assert.equal(parseUpdate({...release,assets:[asset]},'1.0.0'),null)
 global.fetch=async()=>{throw Error('offline')};assert.equal(await checkForUpdate('1.0.0'),null)
 global.fetch=async()=>({ok:false});assert.equal(await checkForUpdate('1.0.0'),null)
 console.log('PASS: semantic versions; no downgrade/draft/prerelease; trusted repository and asset; offline/rate-limit fallback.')
})().catch(error=>{console.error(error);process.exitCode=1})
