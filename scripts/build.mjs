import { cp, mkdir, readdir, rm, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Copies the generated static site into dist/ for Cloudflare. Pages are produced
// from source/ by `python3 -m scripts.redesign.generate` and committed, so the
// deploy needs no Python. Only assets the redesigned pages use are published.
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'dist');
const entries = [
  'index.html', '404.html', '_redirects', 'robots.txt', 'sitemap.xml', 'favicon.ico', 'thank-you',
  'assets', 'leads', 'about', 'accessibility-statement', 'blog',
  'contact', 'cookie-policy', 'jasper-tx', 'lufkin-tx',
  'privacy-policy', 'service-areas', 'services', 'terms-of-use',
  'wp-content/uploads', 'wp-content/astra-local-fonts'
];
const skip = new Set(['es-css', 'elementor', 'trustindex-google-widget.css']);

for (const entry of entries) await stat(path.join(root, entry));
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });
for (const entry of entries) {
  await cp(path.join(root, entry), path.join(output, entry), {
    recursive: true,
    filter: src => !skip.has(path.basename(src))
  });
}

let count = 0;
async function validate(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const filename = path.join(directory, entry.name);
    if (entry.isDirectory()) await validate(filename);
    else {
      if ((await stat(filename)).size > 25 * 1024 * 1024) {
        throw new Error(`Cloudflare's 25 MiB asset limit exceeded: ${filename}`);
      }
      count++;
    }
  }
}
await validate(output);
console.log(`Built ${count} website files in dist/`);
