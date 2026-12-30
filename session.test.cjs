const test=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),os=require('os'),crypto=require('crypto');
process.env.WB_PROFILE_ROOT=fs.mkdtempSync(path.join(os.tmpdir(),'wb-t-'));
const {handle}=require('./server.cjs'),{register,folder}=require('./session.cjs');
test('concurrent chats and queue snapshots',async()=>{
 const a=crypto.randomUUID(),b=crypto.randomUUID();register(a,'A');register(b,'B');
 const set=(id,k,v)=>fs.writeFileSync(path.join(folder(id),'.wb-'+k+'.json'),JSON.stringify(v));
 set(a,'choice',{model:'qwen4-max'});set(b,'choice',{model:'hy4std'});set(b,'review',{review:'gpt'});
 let release;const wait=new Promise(r=>release=r);
 async function call(name,args){const r=await handle({id:1,method:'tools/call',params:{name,arguments:args}},async(q,s,m)=>{await wait;return m});return JSON.parse(r.result.content[0].text)}
 const jobs=[];for(const session of [a,b,a,b])jobs.push((await call('submit_codebuddy',{session,text:'dummy'})).job);
 set(b,'choice',{model:'minimax-m4'});set(b,'review',{review:'off'});release();
 const results=await Promise.all(jobs.map(job=>call('read_codebuddy',{job})));
 assert.deepEqual(results.map(x=>x.text),['qwen4-max','[待 GPT 主会话审查]\nhy4std','qwen4-max','[待 GPT 主会话审查]\nhy4std']);
});
