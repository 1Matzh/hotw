// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
export async function catalogRequest(lua,operation,id){
  const started=await lua('startCharacterCatalogRequest',operation,...(id?[id]:[]))
  if(!started?.success)throw Error(started?.message||'The character catalog is unavailable.')
  for(;;){
    const result=await lua('pollCharacterCatalogRequest',started.job)
    if(!result?.pending){
      if(!result?.success)throw Error(result?.message||'The character catalog is unavailable.')
      return result.value
    }
    await new Promise(resolve=>setTimeout(resolve,120))
  }
}
