process.env.WB_PROFILE_ROOT = require('node:fs').mkdtempSync(require('node:path').join(require('node:os').tmpdir(),'wb-offline-'));
const test = require('node:test');
const assert = require('node:assert/strict');
const { handle, parseReply } = require('./server.cjs');
test('free mode pins both tools and blocks conflicting overrides', async () => {
  const seen = [];
  const run = (q,s,m) => { seen.push(m); return 'ok'; };
  for (const name of ['ask_codebuddy','submit_codebuddy']) {
    const args = {text:'test', task:'free'};
    assert.equal((await call(name,{...args,model:'minimax-m4'},run)).error.code,-32602);
    const r = await call(name,args,run);
    if (name === 'submit_codebuddy')
      await call('read_codebuddy',{job:JSON.parse(r.result.content[0].text).job},run);
  }
  assert.deepEqual(seen,['hy4.1-flash','hy4.1-flash']);
});
const call = (name, args, run) => handle({ id: 1, method: 'tools/call', params: { name, arguments: args } }, run);

test('handles arrays, single results and noisy JSON lines', () => {
  const row = { type: 'result', result: 'OK' };
  for (const text of [JSON.stringify([row], null, 2), JSON.stringify(row), 'header\n' + JSON.stringify(row)]) {
    assert.equal(parseReply(text, '', null), 'OK');
  }
  assert.throws(() => parseReply('[{"result":"OK"},{"type":"result","is_error":true}]', '', null));
});
test('sanitizes diagnostics', () => {
  assert.throws(() => parseReply('', '502 EACCES token=private', {}), { message: '502 EACCES' });
});
test('advertises five tools and ignores notifications', async () => {
  assert.equal((await handle({ id: 0, method: 'tools/list' })).result.tools.length, 5);
  assert.equal(await handle({ method: 'notifications/initialized' }), undefined);
});
test('rejects invalid inputs', async () => {
  for (const args of [{ text: '' }, { text: 'x', more: true }, { text: 'x'.repeat(30001) }, { text: '\0' }]) {
    assert.equal((await call('ask_codebuddy', args)).error.code, -32602);
  }
});
test('local check makes no model call', async () => {
  const r = await call('check_codebuddy', { model: false }, () => assert.fail());
  assert.match(r.result.content[0].text, /LOCAL_OK MODEL_NOT_RUN$/);
});
test('only an exact match verifies a model reply', async () => {
  const good = await call('check_codebuddy', { model: true }, q => q.split(' ').at(-1));
  assert.match(good.result.content[0].text, /MODEL_VERIFIED$/);
  const bad = await call('check_codebuddy', { model: true }, () => 'OK');
  assert.equal(bad.result.isError, true);
});
test('passes text through unchanged', async () => {
  const text = '中文\n"quotes" & $var';
  assert.equal((await call('ask_codebuddy', { text }, q => q)).result.content[0].text, text);
});
const submit = async (args,run) => JSON.parse((await call('submit_codebuddy',args,run)).result.content[0].text).job;
const read = async (job,offset=0) => JSON.parse((await call('read_codebuddy',{job,offset})).result.content[0].text);
test('30000 units, correct paging and no broken surrogate pairs',async()=>{
  const answer='a'.repeat(5999)+'😀'+'中'.repeat(43999);
  const id=await submit({text:'测'.repeat(30000)},(q,search)=>{
    assert.equal(search,false); assert.equal(q.length,30000); return answer;
  });
  let all='', offset=0;
  do {
    const p=await read(id,offset);
    assert.equal(p.state,'done');
    assert(!/[\uD800-\uDBFF]$/.test(p.text));
    all+=p.text; offset=p.nextOffset;
  } while(offset!==null);
  assert.equal(all,answer);
});
test('queue runs three concurrently, recovers from failure and bounds backlog', async()=>{
  const order=[]; let release;
  const gate=new Promise(r=>{release=r});
  const run=async q=>{order.push(q);await gate;if(q==='1')throw Error('timeout');return q};
  const ids=[];
  for(let i=0;i<9;i++) ids.push(await submit({text:String(i)},run));
  assert.deepEqual(order,['0','1','2']);
  assert.equal((await call('submit_codebuddy',{text:'overflow'},run)).result.isError,true);
  release();
  assert.equal((await read(ids[1])).state,'failed');
  assert.equal((await read(ids[8])).text,'8');
  assert.deepEqual(order,ids.map((_,i)=>String(i)));
});
test('search requires boolean opt-in and structured evidence',async()=>{
  assert.equal((await call('submit_codebuddy',{text:'test',search:'true'})).error.code,-32602);
  const id=await submit({text:'public query',search:true},(q,search)=>String(search));
  assert.equal((await read(id)).text,'true');
  const row={type:'result',result:'WebSearch https://example.com'};
  assert.match(parseReply(JSON.stringify(row),'',null,true),/SEARCH_UNVERIFIED/);
  assert.match(parseReply(JSON.stringify([{type:'function_call',name:'WebSearch'},row]),'',null,true),/WEBSEARCH_CALLED/);
});
test('reject unknown jobs and invalid offsets',async()=>{
  assert.equal((await call('read_codebuddy',{job:'missing'})).result.isError,true);
  assert.equal((await call('read_codebuddy',{job:'missing',offset:-1})).error.code,-32602);
});
test('large results are visibly truncated and errors are categorized',()=>{
  const text='中'.repeat(50001);
  assert.equal(parseReply(JSON.stringify({result:text}),'',null),text.slice(0,50000)+'\n[truncated]');
  assert.throws(()=>parseReply('','',{killed:true}),/timeout/);
  assert.throws(()=>parseReply('','',{code:'ERR_CHILD_PROCESS_STDIO_MAXBUFFER',killed:true}),/buffer exceeded/);
});
test('actual stdio transport preserves long UTF8 and restricts tools',async()=>{
  const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'cb-fixture-'));
  const cli=path.join(tmp,'fixture.cjs');
  fs.writeFileSync(cli,[
    "const args=process.argv.slice(2), input=require('fs').readFileSync(0,'utf8');",
    "const name=args[args.indexOf('--tools')+1];",
    "if(name==='WebSearch' && args[args.indexOf('--allowedTools')+1]!=='WebSearch')process.exit(1);",
    "if(!args.includes('--strict-mcp-config')||args.includes('-y'))process.exit(2);",
    "console.log(JSON.stringify([{type:'function_call',name},{type:'result',result:name+'|'+input.split('\\\\n').at(-1)}]));"
  ].join('\n').replace('\\\\n','\\n'));
  const {spawn}=require('node:child_process');
  const session=require('node:crypto').randomUUID();
  const store=path.join(tmp,'profiles');
  fs.mkdirSync(path.join(store,'.wb-sessions',session),{recursive:true});
  fs.writeFileSync(path.join(store,'.wb-sessions',session,'name.txt'),'test');
  const proc=spawn(process.execPath,[path.join(__dirname,'server.cjs')],{env:{...process.env,WB_PROFILE_ROOT:store,CODEBUDDY_CLI:cli},windowsHide:true});
  const lines=require('node:readline').createInterface({input:proc.stdout})[Symbol.asyncIterator]();
  const send=async (name,args)=>{
    proc.stdin.write(JSON.stringify({id:1,method:'tools/call',params:{name,arguments:name==='read_codebuddy'?args:{...args,session}}})+'\n');
    return JSON.parse((await lines.next()).value).result.content[0].text;
  };
  try {
    const text='中'.repeat(29999)+'文';
    assert.equal((await send('ask_codebuddy',{text}))==='|'+text,true);
    const {job}=JSON.parse(await send('submit_codebuddy',{text:'query',search:true}));
    const p=JSON.parse(await send('read_codebuddy',{job}));
    assert.match(p.text,/WEBSEARCH_CALLED.*\nWebSearch\|query$/);
  } finally { proc.stdin.end();fs.unlinkSync(cli);fs.rmSync(store,{recursive:true});fs.rmdirSync(tmp); }
});

test('selects default and explicit models and rejects unknown IDs', async () => {
  const calls = [];
  const run = (...a) => { calls.push(a); return 'ok'; };
  await call('ask_codebuddy',{text:'a'},run);
  await call('ask_codebuddy',{text:'b',model:'minimax-m4'},run);
  const r = await call('submit_codebuddy',{text:'c',search:true,model:'hy4.1-flash'},run);
  await call('read_codebuddy',{job:JSON.parse(r.result.content[0].text).job},run);
  for (const name of ['ask_codebuddy','submit_codebuddy'])
    assert.equal((await call(name,{text:'d',model:'unknown'},run)).error.code,-32602);
  assert.deepEqual(calls,[['a',false,'kimi-k3.2-flash'],['b',false,'minimax-m4'],['c',true,'hy4.1-flash']]);
});

test('task routing, queue, overrides and invalid categories', async () => {
  const seen=[];
  const run=(q,s,m)=>{seen.push(m);return 'ok'};
  for(const task of ['screening','research','math'])
    await call('ask_codebuddy',{text:'test',task},run);
  const job=JSON.parse((await call('submit_codebuddy',{text:'test',task:'review'},run)).result.content[0].text).job;
  await call('read_codebuddy',{job},run);
  await call('ask_codebuddy',{text:'test',task:'math',model:'qwen4-max'},run);
  assert.equal((await call('submit_codebuddy',{text:'test',task:'constructor'},run)).error.code,-32602);
  assert.deepEqual(seen,['hy4.1-flash','kimi-k3.2-flash','deepseek-v4.1-flash','minimax-m4','qwen4-max']);
});
