const test = require('node:test');
const assert = require('node:assert/strict');
const { handle, parseReply } = require('./server.cjs');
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
test('advertises two tools and ignores notifications', async () => {
  assert.equal((await handle({ id: 0, method: 'tools/list' })).result.tools.length, 2);
  assert.equal(await handle({ method: 'notifications/initialized' }), undefined);
});
test('rejects invalid inputs', async () => {
  for (const args of [{ text: '' }, { text: 'x', more: true }, { text: 'x'.repeat(8001) }, { text: '\0' }]) {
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
