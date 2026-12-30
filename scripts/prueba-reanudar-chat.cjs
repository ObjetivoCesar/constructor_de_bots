// Ensayar el mismo código de reintento del widget sin navegador, audio ni red.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const source=fs.readFileSync("apps/widget/publico/chat.js","utf8");
const code=source.slice(source.indexOf("async function cerrarTurno"),source.indexOf("retomar.onclick = avanzar;"));
async function test(alreadySaved){
  const log=[], pending={request_id:"new",text:"prueba"};
  const ctx={pending,cid:"hilo",busy:false,retomar:{dataset:{}},campo:{disabled:true},aviso:{},
    storageKey:()=>"test",sessionStorage:{removeItem(){throw Error("sin cuota")}},
    controls(){},ajustarCampo(){},escribir(){},async render(){},
    async post(path,body){
      log.push(path);
      if(log.length===1)throw Error("409");
      if(path==="open")return {last:{request_id:alreadySaved?"new":"old",id:"a",state:"processing"}};
      if(path==="hilo/send"){assert.equal(body.request_id,"new");return {last:{id:"b",state:"processing"}}}
      return {last:{state:"closed"}}
    }};
  vm.runInNewContext(code,ctx);
  await ctx.avanzar();assert.equal(ctx.pending,pending);
  await ctx.avanzar();assert.equal(ctx.pending,null);
  assert.deepEqual(log,["hilo/send","open","hilo/a/advance",...(alreadySaved?[]:["hilo/send","hilo/b/advance"])]);
}
Promise.all([test(false),test(true)]).then(()=>console.log("OK turno anterior y envío ya recibido sin duplicar"));
