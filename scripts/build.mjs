import { cp, mkdir, readdir, readFile, writeFile, rm, stat } from 'node:fs/promises';
import path from 'node:path';
import { Buffer } from 'node:buffer';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'dist');
const entries = [
  'index.html', 'mirror.js', 'assets', 'leads', 'about', 'accessibility-statement', 'blog',
  'bookings', 'contact', 'cookie-policy', 'jasper-tx', 'lufkin-tx',
  'privacy-policy', 'service-areas', 'services', 'terms-of-use',
  'wp-content', 'wp-includes'
];

// Validate sources before replacing the previous build.
for (const entry of entries) await stat(path.join(root, entry));
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });
for (const entry of entries) {
  await cp(path.join(root, entry), path.join(output, entry), { recursive: true });
}

let count = 0;
async function validate(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const filename = path.join(directory, entry.name);
    if (entry.isDirectory()) await validate(filename);
    else {
      const relative = path.relative(output, filename);
      if (entry.name === 'index.html' && !relative.startsWith('leads' + path.sep)) {
        let page = await readFile(filename, 'utf8');
        if (!page.includes('href="/assets/quote-popup.css"')) page = page.replace('</head>', '<link rel="stylesheet" href="/assets/quote-popup.css"></head>');
        if (!page.includes('src="/mirror.js"')) page = page.replace('</body>', '<script src="/mirror.js" defer></script></body>');
        if (['index.html', path.join('contact', 'index.html')].includes(relative)) {
          page = page.replace('</head>', '<link rel="stylesheet" href="/assets/contact-sections.css"></head>');
        }
        // Own form handling replaces obsolete WordPress AJAX/mask handlers. Avoid
        // speculative whole-page prefetches and the duplicate reviews bootstrap.
        page = page.replace(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi, (script, attributes) => {
          if (/id=["']es-delay-loader["']/.test(attributes)) return '';
          const source = attributes.match(/(?:data-src|src)=["']([^"']*)["']/)?.[1] || '';
          if (/fluentform\/assets\/(?:js|libs)\//.test(source) || source.includes('link-prefetch.min.js')) return '';
          if (source.startsWith('data:text/javascript;base64,')) {
            const code = Buffer.from(source.split(',')[1], 'base64').toString('utf8');
            if (code.includes('tiLoaderFallback') || code.includes('fluentform_')) return '';
          }
          return script;
        });
        if (!page.includes('src="/assets/service-select.js"')) page = page.replace('</body>', '<script src="/assets/service-select.js" defer></script></body>');
        if (!page.includes('src="/assets/quote-popup.js"')) page = page.replace('</body>', '<script src="/assets/quote-popup.js" defer></script></body>');
        if (!page.includes('src="/assets/site-performance.js"')) page = page.replace('</body>', '<script src="/assets/site-performance.js" defer></script></body>');
        // The transparent header can become sticky on desktop, but not on mobile.
        page = page.replace("document.body.classList.toggle('es-nav-stuck',window.pageYOffset>THRESHOLD)", "document.body.classList.toggle('es-nav-stuck',window.innerWidth>921&&window.pageYOffset>THRESHOLD)");
        await writeFile(filename, page);
      }
      if ((await stat(filename)).size > 25 * 1024 * 1024) {
        throw new Error(`Cloudflare's 25 MiB asset limit exceeded: ${filename}`);
      }
      count++;
    }
  }
}
await validate(output);
console.log(`Built ${count} website files in dist/`);
