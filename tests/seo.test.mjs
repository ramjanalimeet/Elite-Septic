import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir, access } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const skip = new Set(['source', 'dist', 'node_modules', '.git', '.wrangler', 'scripts', 'tests', 'lib', 'wp-content', 'leads', 'v6']);
async function pages(dir = root) {
  const out = [];
  for (const item of await readdir(dir, { withFileTypes: true })) {
    if (skip.has(item.name)) continue;
    const file = path.join(dir, item.name);
    if (item.isDirectory()) out.push(...await pages(file));
    else if (item.name === 'index.html') out.push({ url: '/' + path.relative(root, dir).split(path.sep).join('/') + (dir === root ? '' : '/'), html: await readFile(file, 'utf8') });
  }
  return out;
}
const site = 'https://elitesepticservice.net';
const all = await pages();
const indexable = all.filter(p => !/name="robots"[^>]*noindex|noindex[^>]*name="robots"|content="noindex"/.test(p.html));

test('every indexable page has an absolute self-referencing canonical and absolute social/schema URLs', () => {
  assert.ok(indexable.length > 90);
  for (const { url, html } of indexable) {
    const canonical = html.match(/<link href="([^"]+)" rel="canonical"/)?.[1];
    assert.equal(canonical, site + url.replace(/^\/\//, '/'), url);
    assert.doesNotMatch(html, /content="\/[^"]*" property="og:(url|image)"/, url);
    for (const m of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
      assert.doesNotMatch(m[1], /"(?:@id|url|item|image|contentUrl|logo)":"\/(?!\/)/, url);
    }
  }
});

test('sitemap lists every indexable page and robots.txt points to it', async () => {
  const sitemap = await readFile(path.join(root, 'sitemap.xml'), 'utf8');
  const locs = new Set([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]));
  assert.equal(locs.size, indexable.length);
  for (const { url } of indexable) assert.ok(locs.has(site + url.replace(/^\/\//, '/')), url);
  assert.ok(![...locs].some(l => l.includes('thank-you')));
  assert.match(await readFile(path.join(root, 'robots.txt'), 'utf8'), /^Sitemap: https:\/\/elitesepticservice\.net\/sitemap\.xml$/m);
  await access(path.join(root, 'favicon.ico'));
});

test('meta descriptions are present and not thin', () => {
  for (const { url, html } of indexable) {
    const d = html.match(/<meta content="([^"]*)" name="description"/)?.[1] ?? '';
    assert.ok(d.length >= 70, `${url}: ${d}`);
  }
});

test('quote forms post to the lead API so they still work without JavaScript', () => {
  for (const { url, html } of all) {
    for (const m of html.matchAll(/<form class="qf[^"]*" action="([^"]+)" method="post"/g)) assert.equal(m[1], '/api/submissions', url);
  }
});

test('only the contact page has an inline form; every other page books through the popup', async () => {
  for (const [file, inline] of [['index.html', 0], ['services/septic-tank-repair/index.html', 0], ['lufkin-tx/index.html', 0], ['contact/index.html', 1]]) {
    const html = await readFile(new URL(`../${file}`, import.meta.url), 'utf8');
    const main = html.slice(html.indexOf('<main'), html.indexOf('</main>'));
    assert.equal((main.match(/data-quote-form/g) || []).length, inline, file);
    assert.match(html, /id="quote-dialog"/, file);
    if (!inline) assert.match(main, /data-quote[ >]/, `${file} has a button that opens the popup`);
  }
});

test('the home video waits for a click', async () => {
  const html = await readFile(new URL('../index.html', import.meta.url), 'utf8');
  const video = html.match(/<video[^>]*>/)[0];
  assert.doesNotMatch(video, /autoplay/);
  assert.match(video, /preload="none"/);
  assert.match(html, /data-video-start/);
});
