// Load off-screen embeds near the viewport and schedule legacy widgets during idle time.
(() => {
  document.querySelectorAll('link[rel="es-lazy-css"]').forEach(link => link.rel = 'stylesheet');
  document.querySelectorAll('img').forEach(image => image.decoding = 'async');
  const frames = [...document.querySelectorAll('iframe[data-es-src]')];
  const loadFrame = frame => {
    if (!frame.dataset.esSrc) return;
    if (document.querySelector('#elite-quote-dialog[open]')) { setTimeout(() => loadFrame(frame), 250); return; }
    frame.loading = 'lazy'; frame.src = frame.dataset.esSrc; delete frame.dataset.esSrc;
  };
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { loadFrame(entry.target); observer.unobserve(entry.target); }
    }), {rootMargin:'250px'});
    frames.forEach(frame => observer.observe(frame));
  } else frames.forEach(loadFrame);
  const scripts = [...document.querySelectorAll('script[type="es-delay"]')];
  let lastInteraction = -1000;
  ['scroll','pointerdown','keydown'].forEach(type => window.addEventListener(type, () => lastInteraction = performance.now(), {passive:true}));
  const idle = callback => {
    const run = () => {
      if (document.hidden || document.querySelector('#elite-quote-dialog[open]') || performance.now() - lastInteraction < 180) {
        setTimeout(() => idle(callback), 200); return;
      }
      callback();
    };
    if ('requestIdleCallback' in window) requestIdleCallback(run, {timeout:1200});
    else setTimeout(run, 100);
  };
  let index = 0;
  function next() {
    if (index >= scripts.length) return;
    idle(() => {
      const source = scripts[index++];
      if (!source.isConnected) { next(); return; }
      const script = document.createElement('script');
      for (const attribute of source.attributes) {
        if (!['type','data-src','data-async','data-hold'].includes(attribute.name)) script.setAttribute(attribute.name, attribute.value);
      }
      // Preserve dependencies and jQuery's existing hold/release sequence.
      const independent = source.hasAttribute('data-async');
      script.async = independent;
      const complete = () => {
        if (source.hasAttribute('data-hold') && window.jQuery) jQuery.holdReady(true);
        if (!independent) next();
      };
      script.addEventListener('load', complete, {once:true});
      script.addEventListener('error', () => { if (!independent) next(); }, {once:true});
      const src = source.getAttribute('data-src');
      if (src) script.src = src;
      else script.textContent = source.textContent;
      source.replaceWith(script);
      if (!src) complete();
      if (independent) next();
    });
  }
  if (document.readyState === 'complete') next();
  else window.addEventListener('load', next, {once:true});
})();
