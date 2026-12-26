// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const root=path.resolve(__dirname,'../..'),privateFile=path.join(root,'Source/private/hub-update-signing.pem'),publicFile=path.join(__dirname,'hub/update-key.json')
if(!fs.existsSync(privateFile)){
 if(fs.existsSync(publicFile))throw Error('Restore the existing private update signing key before building another update.')
 fs.mkdirSync(path.dirname(privateFile),{recursive:true})
 const keys=crypto.generateKeyPairSync('rsa',{modulusLength:2048,publicExponent:65537})
 fs.writeFileSync(privateFile,keys.privateKey.export({type:'pkcs8',format:'pem'}),{mode:0o600,flag:'wx'})
}
const key=crypto.createPrivateKey(fs.readFileSync(privateFile)),publicKey=crypto.createPublicKey(key),jwk=publicKey.export({format:'jwk'})
fs.writeFileSync(publicFile,JSON.stringify({algorithm:'RS256',modulus:Buffer.from(jwk.n,'base64url').toString('hex'),exponent:65537},null,2)+'\n')
if(process.argv[2]==='sign'){
 const version=process.argv[5]||JSON.parse(fs.readFileSync(path.join(__dirname,'hub/addon-version.json'))).version
 const input=path.resolve(process.argv[3]||path.join(root,'Dist','hotw-hub-addon-'+version+'.zip')),output=path.resolve(process.argv[4]||path.join(root,'Dist/hotw-hub-signed-update'))
 const bytes=fs.readFileSync(input),name='hotw-hub-addon-'+version+'.zip'
 const manifest=JSON.stringify({schema:1,repository:'1Matzh/hotw-hub',version,name,size:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),url:'https://raw.githubusercontent.com/1Matzh/hotw-hub/main/addon-updates/'+name})
 const signature=crypto.sign('sha256',Buffer.from(manifest),{key,padding:crypto.constants.RSA_PKCS1_PADDING}).toString('hex')
 if(!crypto.verify('sha256',Buffer.from(manifest),publicKey,Buffer.from(signature,'hex')))throw Error('Update signature verification failed')
 fs.mkdirSync(output,{recursive:true});fs.writeFileSync(path.join(output,name),bytes);fs.writeFileSync(path.join(output,'latest.json'),JSON.stringify({manifest,signature})+'\n')
 console.log('Signed addon update:',name)
}else console.log('Public update verification key prepared')
