import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const source = await readFile(new URL('../worker.js', import.meta.url), 'utf8');
const { default: worker } = await import(`data:text/javascript;base64,${Buffer.from(source.replace("'./lib/spam-filter.mjs'",JSON.stringify(new URL('../lib/spam-filter.mjs',import.meta.url).href)).replace("'./lib/lead-email.mjs'",JSON.stringify(new URL('../lib/lead-email.mjs',import.meta.url).href)).replace("'./lib/resend-inbox.mjs'",JSON.stringify(new URL('../lib/resend-inbox.mjs',import.meta.url).href))).toString('base64')}`);
const password = 'local-test-password';
function environment(overrides = {}) {
  const writes = [];
  return {
    DASHBOARD_PASSWORD: password,
    DB: {
      prepare(sql) {
        return {
          sql,
          bind(...values) { this.values = values; return this; },
          async first() { return { count: 1 }; }
        };
      },
      async batch(statements) { writes.push(...statements); }
    },
    writes,
    ...overrides
  };
}
function login(env, data, origin = 'https://elitesepticservice.net') {
  return worker.fetch(new Request('https://elitesepticservice.net/api/login', {
    method: 'POST', headers: { Origin: origin, 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }), env);
}

test('valid credentials create a secure session and store only a hashed token', async () => {
  const env = environment();
  const response = await login(env, { username: 'admin', password });
  assert.equal(response.status, 200);
  const cookie = response.headers.get('Set-Cookie');
  assert.match(cookie, /HttpOnly; Secure; SameSite=Strict; Path=\/; Max-Age=43200/);
  const token = cookie.match(/elite_session=([a-f0-9]{64})/)[1];
  const saved = env.writes.find(s => s.sql.startsWith('INSERT INTO sessions'));
  assert.match(saved.values[0], /^[a-f0-9]{64}$/);
  assert.notEqual(saved.values[0], token);
});

for (const [label, data] of [
  ['wrong username', { username: 'someone-else', password }],
  ['wrong password', { username: 'admin', password: 'incorrect' }],
  ['missing username', { password }],
  ['missing password', { username: 'admin' }]
]) {
  test(`${label} is rejected without creating a session`, async () => {
    const env = environment();
    const response = await login(env, data);
    assert.equal(response.status, 401);
    assert.deepEqual(await response.json(), { error: 'Incorrect username or password.' });
    assert.equal(response.headers.get('Set-Cookie'), null);
    assert.equal(env.writes.length, 0);
  });
}

test('configured username replaces the default; remember-me keeps a 30-day session', async () => {
  const env = environment({ DASHBOARD_USERNAME: 'elitesepticser@gmail.com' });
  assert.equal((await login(env, { username: 'admin', password })).status, 401);
  const response = await login(env, { username: 'elitesepticser@gmail.com', password, remember: true });
  assert.equal(response.status, 200);
  assert.match(response.headers.get('Set-Cookie'), /Max-Age=2592000/);
});

test('login retains origin protection and rate limiting', async () => {
  const env = environment();
  assert.equal((await login(env, { username: 'admin', password }, 'https://other.example')).status, 403);
  env.DB.prepare = () => ({ bind() { return this; }, async first() { return { count: 11 }; } });
  assert.equal((await login(env, { username: 'admin', password })).status, 429);
  assert.equal(env.writes.length, 0);
});

test('missing password configuration fails closed', async () => {
  assert.equal((await login(environment({ DASHBOARD_PASSWORD: '' }), { username: 'admin', password })).status, 503);
});
