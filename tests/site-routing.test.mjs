import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const source = await readFile(new URL('../worker.js', import.meta.url), 'utf8');
const lib = name => JSON.stringify(new URL(`../lib/${name}`, import.meta.url).href);
const { default: worker } = await import(`data:text/javascript;base64,${Buffer.from(source
  .replace("'./lib/lead-email.mjs'", lib('lead-email.mjs'))
  .replace("'./lib/spam-filter.mjs'", lib('spam-filter.mjs'))
  .replace("'./lib/resend-inbox.mjs'", lib('resend-inbox.mjs'))).toString('base64')}`);
const site = 'https://elitesepticservice.net';

function environment() {
  const saved = [];
  return {
    saved,
    assets: [],
    ASSETS: { fetch(req) { this.parent.assets.push(new URL(req.url).pathname); return new Response('asset'); } },
    DB: {
      prepare(sql) {
        return { sql, bind(...values) { this.values = values; return this; }, async first() { return { count: this.sql.includes('FROM leads') ? 0 : 1 }; }, async all() { return { results: [] }; } };
      },
      async batch(statements) {
        if (statements[0].sql.startsWith('INSERT INTO leads')) saved.push(statements[0].values);
        return [{ results: [{ id: saved.length }] }];
      }
    }
  };
}
const env = () => { const e = environment(); e.ASSETS.parent = e; return e; };
const ctx = { waitUntil() {} };
const form = (fields, path = '/api/submissions', origin = site) => new Request(site + path, {
  method: 'POST', headers: { Origin: origin, 'Content-Type': 'application/x-www-form-urlencoded' },
  body: new URLSearchParams(fields).toString()
});

test('www requests are redirected permanently to the apex domain, keeping path and query', async () => {
  const e = env();
  const res = await worker.fetch(new Request('https://www.elitesepticservice.net/services/drain-cleaning/?a=1'), e, ctx);
  assert.equal(res.status, 301);
  assert.equal(res.headers.get('Location'), `${site}/services/drain-cleaning/?a=1`);
  assert.deepEqual(e.assets, []);
});

test('apex page requests are served from static assets', async () => {
  const e = env();
  const res = await worker.fetch(new Request(`${site}/contact/`), e, ctx);
  assert.equal(await res.text(), 'asset');
  assert.deepEqual(e.assets, ['/contact/']);
});

test('the quote form works without JavaScript and redirects to the thank-you page', async () => {
  for (const path of ['/api/submissions', '/contact/']) {
    const e = env();
    const res = await worker.fetch(form({ name: 'Pat Doe', phone: '(936) 555-0100', service: 'Septic Tank Repair', website: '' }, path), e, ctx);
    assert.equal(res.status, 303, path);
    assert.equal(res.headers.get('Location'), `${site}/thank-you/`);
    assert.deepEqual(e.saved, [['Pat Doe', '(936) 555-0100', '', 'Septic Tank Repair', '']]);
  }
});

test('form fallback rejects missing fields, foreign origins and fills nothing from the honeypot', async () => {
  let e = env();
  let res = await worker.fetch(form({ name: 'Pat' }), e, ctx);
  assert.equal(res.status, 400);
  assert.match(await res.text(), /Name and phone are required/);
  // A blank service never blocks a lead: it is saved as "not sure".
  res = await worker.fetch(form({ name: 'Pat Doe', phone: '(936) 555-0100', service: '' }), e, ctx);
  assert.equal(res.status, 303);
  assert.deepEqual(e.saved.pop(), ['Pat Doe', '(936) 555-0100', '', 'Not sure / something else', '']);
  res = await worker.fetch(form({ name: 'Pat', phone: '1', service: 'x' }, '/api/submissions', 'https://evil.example'), e, ctx);
  assert.equal(res.status, 403);
  res = await worker.fetch(form({ name: 'Bot', phone: '1', service: 'x', website: 'spam.example' }), e, ctx);
  assert.equal(res.status, 303);
  assert.deepEqual(e.saved, []);
});

test('the chosen visit time is saved on top of the message, and unknown values are ignored', async () => {
  const e = env();
  const lead = { name: 'Pat Doe', phone: '(936) 555-0100', service: 'Septic Tank Repair', message: 'Slow drains' };
  await worker.fetch(form({ ...lead, when: 'This week' }), e, ctx);
  await worker.fetch(form({ ...lead, when: '<b>x</b>' }), e, ctx);
  assert.deepEqual(e.saved.map(v => v[4]), ['Preferred visit: This week\n\nSlow drains', 'Slow drains']);
  const html = await readFile(new URL('../index.html', import.meta.url), 'utf8');
  const times = [...new Set([...html.matchAll(/name="when" value="([^"]+)"/g)].map(m => m[1]))];
  assert.equal(times.length, 4);
  for (const time of times) assert.ok(source.includes(`'${time}'`), time);
});

test('videos answer byte-range requests', async () => {
  const e = { ASSETS: { fetch: async () => new Response('0123456789', { headers: { 'Content-Type': 'video/mp4', 'Content-Length': '10' } }) } };
  const get = Range => worker.fetch(new Request(`${site}/assets/video/a.mp4`, { headers: Range ? { Range } : {} }), e, ctx);
  let res = await get('bytes=0-1');
  assert.equal(res.status, 206);
  assert.equal(res.headers.get('Content-Range'), 'bytes 0-1/10');
  assert.equal(await res.text(), '01');
  assert.equal(await (await get('bytes=-3')).text(), '789');
  assert.equal(await (await get('bytes=7-')).text(), '789');
  assert.equal((await get('bytes=10-')).status, 416);
  res = await get();
  assert.equal(res.status, 200);
  assert.equal(res.headers.get('Accept-Ranges'), 'bytes');
});
