(() => {
  if (document.getElementById('elite-quote-dialog') || !window.EliteForms?.init || typeof HTMLDialogElement === 'undefined' || !HTMLDialogElement.prototype.showModal) return;
  const dialog = document.createElement('dialog');
  dialog.id = 'elite-quote-dialog';
  dialog.className = 'elite-quote-dialog';
  dialog.setAttribute('aria-labelledby', 'elite-quote-title');
  dialog.setAttribute('aria-describedby', 'elite-quote-description');
  dialog.innerHTML = `
    <div class="elite-quote-panel">
      <header class="elite-quote-heading">
        <div class="elite-quote-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M5 4h14a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H8l-5 3V6a2 2 0 0 1 2-2Z"/><path d="M7 9h10M7 13h6"/></svg></div>
        <button type="button" class="elite-quote-close" aria-label="Close estimate form"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m6 6 12 12M18 6 6 18"/></svg></button>
      </header>
      <span class="elite-quote-eyebrow">LET’S GET YOUR SEPTIC SORTED</span>
      <h2 id="elite-quote-title">Get a free estimate</h2>
      <p id="elite-quote-description">A few details, and our local team will be in touch.</p>
      <form class="elite-quote-form" method="post" action="/api/submissions">
        <div class="elite-quote-fields">
          <label for="elite-quote-name">Full name <span aria-hidden="true">*</span><input id="elite-quote-name" name="name" autocomplete="name" placeholder="Your full name" maxlength="120" required></label>
          <label for="elite-quote-phone">Phone number <span aria-hidden="true">*</span><input id="elite-quote-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="(936) 555-0123" maxlength="50" required></label>
          <label for="elite-quote-email">Email <small>(optional)</small><input id="elite-quote-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" maxlength="200"></label>
          <label for="elite-quote-service">Service needed <span aria-hidden="true">*</span><select id="elite-quote-service" name="service" required>
            <option value="">Select a service</option>
            <option>Septic Tank Installation</option><option>Septic Tank Repair</option><option>Septic Tank Inspection</option><option>Emergency Septic Service</option><option>Septic System Maintenance</option><option>Septic System Replacement</option><option>Drain Cleaning</option><option>Sewer Line Repair</option><option>Sewer Camera Inspection</option><option>Not sure / something else</option>
          </select></label>
          <label class="elite-quote-wide" for="elite-quote-message">Anything we should know? <small>(optional)</small><textarea id="elite-quote-message" name="message" rows="3" maxlength="4000" placeholder="Your location, the problem, or a good time to call…"></textarea></label>
        </div>
        <label class="elite-quote-honeypot" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
        <button type="submit" class="elite-quote-submit"><span>Request my free estimate</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M4 12h16m-6-6 6 6-6 6"/></svg></button>
        <p class="elite-quote-reassurance"><span aria-hidden="true">✓</span> Free estimate <span class="elite-quote-separator">·</span> No payment required</p>
      </form>
      <div class="elite-quote-footer"><span>Need urgent help?</span><a href="tel:+19362083153">Call (936) 208–3153</a></div>
    </div>`;
  document.body.append(dialog);
  window.EliteForms?.init(dialog.querySelector('form'));
  dialog.querySelectorAll('select').forEach(select => window.EliteServiceSelect?.enhance(select));
  document.body.classList.add('elite-popup-ready');
  if (/^\/(?:index\.html)?$/.test(location.pathname)) document.body.classList.add('elite-popup-home');
  let trigger = null;
  let scrollPosition = 0;
  let locked = false;
  let closing = false;
  let motion = null;
  let transition = 0;
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  function cleanup() {
    if (!locked) return;
    locked = false;
    closing = false;
    transition++;
    motion?.cancel(); motion = null;
    dialog.classList.remove('is-closing');
    dialog.style.removeProperty('height');
    const root = document.documentElement;
    root.classList.remove('elite-quote-open');
    root.style.removeProperty('--elite-quote-scroll-top');
    root.style.removeProperty('--elite-page-width');
    window.scrollTo({top:scrollPosition,behavior:'instant'});
    if (trigger?.isConnected && trigger.getClientRects().length) trigger.focus({preventScroll:true});
    else document.querySelector('#masthead button.menu-toggle')?.focus({preventScroll:true});
    trigger = null;
  }
  function finishClose() {
    if (dialog.open) dialog.close();
    cleanup();
  }
  function open(button) {
    if (dialog.open && !closing) return;
    if (closing) finishClose();
    trigger = button;
    const menu = document.querySelector('#masthead button.menu-toggle[aria-expanded="true"]');
    if (menu) menu.click();
    scrollPosition = window.scrollY;
    const root = document.documentElement;
    root.style.setProperty('--elite-page-width', document.body.getBoundingClientRect().width + 'px');
    root.style.setProperty('--elite-quote-scroll-top', `${-scrollPosition}px`);
    root.classList.add('elite-quote-open');
    locked = true;
    dialog.showModal();
    // Keep confirmation/error content inside a stable card instead of recentering it.
    dialog.style.height = dialog.getBoundingClientRect().height + 'px';
    if (!reducedMotion.matches) {
      motion = dialog.animate([
        {opacity:0,transform:'translate3d(0,12px,0) scale(.985)'},
        {opacity:1,transform:'translate3d(0,0,0) scale(1)'}
      ], {duration:220,easing:'cubic-bezier(.2,.75,.25,1)'});
    }
    if (matchMedia('(min-width: 768px)').matches) dialog.querySelector('input[name=name]').focus({preventScroll:true});
  }
  function close() {
    if (!dialog.open || closing) return;
    closing = true;
    window.EliteServiceSelect?.close();
    if (reducedMotion.matches) { finishClose(); return; }
    const ticket = ++transition;
    const current = getComputedStyle(dialog);
    const from = {opacity:current.opacity,transform:current.transform};
    motion?.cancel();
    dialog.classList.add('is-closing');
    motion = dialog.animate([from,{opacity:0,transform:'translate3d(0,8px,0) scale(.99)'}],
      {duration:160,easing:'ease-in',fill:'forwards'});
    motion.finished.then(() => { if (transition === ticket) finishClose(); }, () => {});
  }
  dialog.querySelector('.elite-quote-close').addEventListener('click', close);
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    if (window.EliteServiceSelect?.isOpen()) window.EliteServiceSelect.close();
    else close();
  });
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Tab') return;
    const focusable = [...dialog.querySelectorAll('a[href], button, input, select, textarea, [tabindex]')]
      .filter(element => !element.disabled && element.tabIndex >= 0 && element.getClientRects().length);
    const first = focusable[0], last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) close();
  });
  dialog.addEventListener('close', () => { if (!dialog.open) cleanup(); });
  window.addEventListener('resize', () => {
    if (locked) document.documentElement.style.setProperty('--elite-page-width', document.documentElement.clientWidth + 'px');
  }, {passive:true});
  // Leave real contact navigation, phone links, and dedicated booking pages usable.
  function quoteLink(link) {
    if (!link || dialog.contains(link)) return false;
    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) return false;
    const destination = url.pathname.replace(/\/$/, '');
    const label = `${link.textContent} ${link.getAttribute('aria-label') || ''}`.replace(/\s+/g, ' ');
    return (['/contact','/bookings'].includes(destination) || /^#(?:quote|estimate|booking|book)/i.test(url.hash)) && /\b(?:book(?:ing)?s?|quotes?|estimates?)\b/i.test(label);
  }
  document.querySelectorAll('a[href]').forEach(link => {
    if (quoteLink(link)) { link.setAttribute('aria-haspopup', 'dialog'); link.setAttribute('aria-controls', dialog.id); }
  });
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href]');
    if (!quoteLink(link)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    open(link);
  }, true);
})();
