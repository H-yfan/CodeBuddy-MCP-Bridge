const test=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),os=require('os'),crypto=require('crypto');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'two-projects-'));
process.env.WB_PROFILE_ROOT=path.join(root,'AI','bridge');
const {handle}=require('./server.cjs'),{folder}=require('./session.cjs');
test('independent project profiles and audit',async()=>{
 async function project(name,thread){
 const r=await handle({id:1,method:'tools/call',params:{name:'wb_project',arguments:{project:name,thread}}});
 return JSON.parse(r.result.content[0].text).session;
 }
 for(const x of ['Project-A','Project-B'])fs.mkdirSync(path.join(root,x));
 const ta=crypto.randomUUID(),tb=crypto.randomUUID();
 const a=await project('Project-A',ta),b=await project('Project-B',tb);
 assert.notEqual(a,b);
 const set=(id,k,v)=>fs.writeFileSync(path.join(folder(id),'.wb-'+k+'.json'),JSON.stringify(v));
 set(a,'choice',{model:'qwen4-max'});set(b,'choice',{model:'hy4std'});set(b,'review',{review:'gpt'});
 const ask=async session=>(await handle({id:1,method:'tools/call',params:{name:'ask_codebuddy',arguments:{session,text:'do-not-log'}}},async(q,s,m)=>m)).result.content[0].text;
 assert.deepEqual(await Promise.all([ask(a),ask(b)]),['qwen4-max','[待 GPT 主会话审查]\nhy4std']);
 assert.equal(await project('Project-A',ta),a);
 const log=fs.readFileSync(path.join(process.env.WB_PROFILE_ROOT,'.wb-audit.jsonl'),'utf8');
 assert.equal(log.trim().split('\n').length,4);assert(!log.includes('do-not-log'));
});
