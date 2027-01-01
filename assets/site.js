// Elite Septic Service — navigation, quote popup and the contact form. No dependencies.
(() => {
  'use strict';
  const PHONE = '(936) 208-3153';
  const TEL = 'tel:+19362083153';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- header + mobile nav ---------- */
  const header = $('[data-header]');
  const nav = $('[data-nav]');
  const menuBtn = $('[data-menu-btn]');
  const mobileBar = $('[data-mobile-bar]');
  const hero = $('.hero');
  let formInView = false;
  const onScroll = () => {
    const y = scrollY;
    header?.classList.toggle('is-scrolled', y > 8);
    if (mobileBar) {
      const past = hero ? y > hero.offsetTop + hero.offsetHeight * 0.6 : y > 300;
      mobileBar.classList.toggle('is-visible', past && !formInView && !document.documentElement.classList.contains('dialog-open'));
    }
  };
  const inlineForms = $$('main [data-quote-form]');
  if (mobileBar && inlineForms.length && 'IntersectionObserver' in window) {
    const visible = new Set();
    const io = new IntersectionObserver(entries => {
      entries.forEach(en => { if (en.isIntersecting) visible.add(en.target); else visible.delete(en.target); });
      formInView = visible.size > 0;
      onScroll();
    }, {threshold: 0.15});
    inlineForms.forEach(f => io.observe(f));
  }
  addEventListener('scroll', onScroll, {passive: true});
  onScroll();

  const setNav = open => {
    if (!nav || !menuBtn) return;
    document.documentElement.style.setProperty('--nav-top', Math.max(0, header.getBoundingClientRect().bottom) + 'px');
    nav.classList.toggle('is-open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.body.classList.toggle('nav-open', open);
  };
  menuBtn?.addEventListener('click', () => setNav(!nav.classList.contains('is-open')));
  $$('.nav__toggle').forEach(btn => btn.addEventListener('click', () => {
    const li = btn.closest('li');
    const open = !li.classList.contains('is-open');
    $$('.has-menu.is-open').forEach(x => { if (x !== li) { x.classList.remove('is-open'); x.querySelector('.nav__toggle')?.setAttribute('aria-expanded', 'false'); } });
    li.classList.toggle('is-open', open);
    btn.setAttribute('aria-expanded', String(open));
  }));
  document.addEventListener('keydown', ev => {
    if (ev.key !== 'Escape') return;
    if (nav?.classList.contains('is-open')) { setNav(false); menuBtn.focus(); }
    $$('.has-menu.is-open').forEach(x => { x.classList.remove('is-open'); x.querySelector('.nav__toggle')?.setAttribute('aria-expanded', 'false'); });
  });
  document.addEventListener('click', ev => {
    if (!ev.target.closest('.has-menu')) $$('.has-menu.is-open').forEach(x => { if (innerWidth >= 1100) x.classList.remove('is-open'); });
  });
  addEventListener('resize', () => { if (innerWidth >= 1100 && nav?.classList.contains('is-open')) setNav(false); });

  /* ---------- home hero video ----------
     The poster image shows first; the video loads after the page and plays muted on a loop, but
     never by itself for visitors who asked for reduced motion or data saving. "Play with sound"
     starts the narration from the top; when it finishes, the muted loop takes over again. */
  const film = $('[data-hero-video]');
  if (film) {
    const video = $('video', film), btn = $('[data-video-toggle]', film), cap = $('[data-video-caption]', film);
    const sound = $('[data-video-sound]', film), label = $('[data-video-sound-label]', film), bar = $('[data-video-bar]', film);
    const scenes = JSON.parse(film.dataset.scenes);
    let wanted = !reduced && !navigator.connection?.saveData, inView = true;
    const play = () => { if (wanted && inView && !document.hidden) video.play().catch(() => {}); else video.pause(); };
    const sync = () => {
      film.classList.toggle('is-playing', !video.paused);
      film.classList.toggle('has-sound', !video.muted);
      btn.setAttribute('aria-label', video.paused ? 'Play video' : 'Pause video');
      sound.setAttribute('aria-pressed', String(!video.muted));
      label.textContent = video.muted ? 'Play with sound' : 'Sound on';
    };
    ['play', 'pause', 'volumechange'].forEach(n => video.addEventListener(n, sync));
    video.addEventListener('timeupdate', () => {
      const t = video.currentTime, now = scenes.filter(sc => t >= sc[0]).pop();
      if (now && cap.textContent !== now[1]) cap.textContent = now[1];
      if (video.duration) bar.style.transform = `scaleX(${t / video.duration})`;
    });
    video.addEventListener('ended', () => { video.muted = true; video.loop = true; play(); });
    btn.addEventListener('click', () => { wanted = video.paused; inView = true; play(); });
    sound.addEventListener('click', () => {
      video.muted = !video.muted;
      video.loop = video.muted;
      if (!video.muted) { if (video.readyState) video.currentTime = 0; wanted = inView = true; play(); }
    });
    document.addEventListener('visibilitychange', play);
    if ('IntersectionObserver' in window) new IntersectionObserver(([en]) => { inView = en.isIntersecting; play(); }, {threshold: 0.2}).observe(film);
    else if (document.readyState === 'complete') play(); else addEventListener('load', play);
    sync();
  }

  /* ---------- article contents: collapsed on phones so the article starts sooner ---------- */
  if (innerWidth < 768) $$('[data-toc]').forEach(d => { d.open = false; });

  /* ---------- lazy map ---------- */
  const maps = $$('[data-map] iframe[data-src]');
  if (maps.length) {
    const load = f => { f.src = f.dataset.src; f.removeAttribute('data-src'); f.addEventListener('load', () => f.parentElement.classList.add('is-loaded'), {once: true}); };
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver(entries => entries.forEach(en => { if (en.isIntersecting) { load(en.target); io.unobserve(en.target); } }), {rootMargin: '300px'});
      maps.forEach(m => io.observe(m));
    } else maps.forEach(load);
  }

  /* ---------- forms ---------- */
  const formatPhone = v => {
    let d = v.replace(/\D/g, '');
    if (d.length === 11 && d[0] === '1') d = d.slice(1);
    if (d.length > 10) return v;
    if (d.length < 4) return d;
    if (d.length < 7) return `(${d.slice(0, 3)}) ${d.slice(3)}`;
    return `(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}`;
  };
  // Same rule as lib/spam-filter.mjs: US area codes and exchanges start with 2-9.
  const phoneOk = v => { const d = v.replace(/\D/g, '').replace(/^1(?=\d{10}$)/, ''); return /^[2-9]\d{2}[2-9]\d{6}$/.test(d); };
  const emailOk = v => !v || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);

  function fieldError(input, msg) {
    const field = input.closest('.field');
    if (!field) return;
    field.classList.toggle('is-invalid', !!msg);
    input.setAttribute('aria-invalid', msg ? 'true' : 'false');
    let el = field.querySelector('.field-error');
    if (msg) {
      if (!el) { el = document.createElement('p'); el.className = 'field-error'; el.id = input.id + '-err'; field.append(el); }
      el.textContent = msg;
      input.setAttribute('aria-describedby', el.id);
    } else if (el) { el.remove(); input.removeAttribute('aria-describedby'); }
  }


  function enhance(form) {
    if (form.dataset.ready) return;
    form.dataset.ready = '1';
    const status = $('.qf-status', form);
    const phone = form.elements.namedItem('phone');
    const email = form.elements.namedItem('email');
    const name = form.elements.namedItem('name');

    // A blank choice never blocks a lead: it's sent as "not sure" and we ask on the call.
    const NOT_SURE = 'Not sure / something else';
    const tiles = $$('input[name="service"]', form), other = tiles.find(t => 'other' in t.dataset);
    const chosen = () => tiles.find(t => t.checked);
    const service = () => chosen()?.value || NOT_SURE;
    const msg = form.elements.namedItem('message');
    const msgHint = msg?.placeholder || '';
    const urgent = $('[data-urgent]', form);
    const onService = () => {
      if (msg) msg.placeholder = chosen()?.dataset.msg || msgHint;
      if (urgent) urgent.hidden = !/emergency/i.test(chosen()?.value || '');
    };
    tiles.forEach(t => t.addEventListener('change', () => {
      onService();
      track('service_selected', {service: t.value, form_location: location.pathname});
    }));
    // Funnel signal: how many visitors start the form vs. send it.
    let started = false;
    const start = () => { if (!started) { started = true; track('form_start', {form_location: location.pathname}); } };
    form.addEventListener('focusin', start);
    form.addEventListener('change', start);
    onService();
    // Preselect without counting it as the visitor's choice. A service with no tile of its own
    // (sewer line, camera…) takes over the "Something else" tile.
    form.setService = value => {
      const match = tiles.find(t => t !== other && t.value === value);
      if (other) {
        const own = value && !match;
        other.value = own ? value : NOT_SURE;
        $('b', other.closest('.pick')).textContent = own ? value : 'Something else';
      }
      tiles.forEach(t => { t.checked = !!value && t === (match || other); });
      onService();
    };
    const mark = (input, ok) => input?.closest('.input-ic')?.classList.toggle('is-ok', ok);

    phone?.addEventListener('input', () => {
      const pos = phone.selectionStart === phone.value.length;
      const f = formatPhone(phone.value);
      if (f !== phone.value) { phone.value = f; if (pos) phone.setSelectionRange(f.length, f.length); }
      if (phone.closest('.is-invalid') && phoneOk(phone.value)) fieldError(phone, '');
      mark(phone, phoneOk(phone.value));
    });
    phone?.addEventListener('blur', () => { if (phone.value && !phoneOk(phone.value)) fieldError(phone, 'Please enter a valid 10-digit US phone number.'); });
    name?.addEventListener('input', () => { if (name.value.trim()) fieldError(name, ''); mark(name, name.value.trim().length > 1); });
    email?.addEventListener('blur', () => fieldError(email, emailOk(email.value.trim()) ? '' : 'That email doesn’t look right — or leave it blank.'));

    let sending = false;
    form.addEventListener('submit', async ev => {
      ev.preventDefault();
      if (sending) return;
      status.textContent = '';
      // validate
      let bad = null;
      if (!name.value.trim()) { fieldError(name, 'Please enter your name.'); bad ||= name; }
      if (!phoneOk(phone.value)) { fieldError(phone, phone.value ? 'Please enter a valid 10-digit US phone number.' : 'Please enter your phone number.'); bad ||= phone; }
      if (email && !emailOk(email.value.trim())) { const d = email.closest('details'); if (d) d.open = true; fieldError(email, 'That email doesn’t look right — or leave it blank.'); bad ||= email; }
      if (bad) { bad.focus(); return; }

      const fd = new FormData(form);
      const message = (fd.get('message') || '').toString().trim();
      const payload = {
        name: name.value.trim(), phone: phone.value.trim(), email: (email?.value || '').trim(),
        service: service(), message,
        when: (fd.get('when') || '').toString(),
        website: (fd.get('website') || '').toString(),
        elapsed: Math.round(performance.now())
      };
      const btn = $('.qf-submit', form);
      const btnLabel = btn ? $('span', btn).textContent : '';
      sending = true;
      if (btn) { btn.disabled = true; btn.setAttribute('aria-busy', 'true'); $('span', btn).textContent = 'Sending…'; }
      try {
        const res = await fetch('/api/submissions', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
        let data = {};
        try { data = await res.json(); } catch (_) { /* non-JSON */ }
        if (!res.ok) throw new Error(data.error || 'server');
        success(form, payload);
        if (data.id) track('generate_lead', {service: payload.service, form_location: location.pathname});
      } catch (err) {
        const msg = err.message && err.message !== 'server' && err.message !== 'Failed to fetch' && !/NetworkError|Load failed/i.test(err.message)
          ? err.message : 'We couldn’t send your request just now.';
        status.innerHTML = `${msg} ${msg.endsWith('instead.') ? 'Call' : 'Please try again, or call'} <a href="${TEL}">${PHONE}</a> — we answer 24/7.`;
        status.focus({preventScroll: true});
        status.scrollIntoView({block: 'nearest', behavior: reduced ? 'auto' : 'smooth'});
      } finally {
        sending = false;
        if (btn && btn.isConnected) { btn.disabled = false; btn.removeAttribute('aria-busy'); $('span', btn).textContent = btnLabel; }
      }
    });
  }

  function success(form, p) {
    const first = p.name.split(/\s+/)[0];
    const box = document.createElement('div');
    box.className = 'qf-success';
    box.setAttribute('role', 'status');
    box.tabIndex = -1;
    box.innerHTML = `<div class="qf-success__ic"><svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
      <h3>Thanks${first ? ', ' + first.replace(/[<>&"]/g, '') : ''} — request received!</h3>
      <p>We’ve got your details. Here’s what happens next:</p>
      <ol><li>A local tech reviews your request.</li><li>We call you back — usually the same day.</li><li>You get a flat-rate price in writing before any work.</li></ol>
      <p>Can’t wait? <a href="${TEL}"><strong>Call ${PHONE}</strong></a></p>`;
    form.replaceChildren(box);
    box.focus({preventScroll: true});
    box.scrollIntoView({block: 'nearest', behavior: reduced ? 'auto' : 'smooth'});
  }

  $$('[data-quote-form]').forEach(enhance);

  /* ---------- conversion tracking (Google tag in <head>) ----------
     Most jobs start with a phone call, so tap-to-call links count as leads too. */
  function track(name, params) {
    try { if (typeof window.gtag === 'function') window.gtag('event', name, params); } catch (_) { /* never block the visitor */ }
  }
  document.addEventListener('click', ev => {
    const link = ev.target.closest?.('a[href^="tel:"], a[href^="mailto:"]');
    if (!link) return;
    track(link.href.startsWith('tel:') ? 'phone_call_click' : 'email_click', {link_location: location.pathname});
  }, {capture: true, passive: true});

  /* ---------- quote popup ----------
     Every "Free Estimate" / quote button opens the form in a popup.
     On /contact/ the form is the page, so buttons just jump to it. */
  const dialog = $('#quote-dialog');
  const onContact = location.pathname.startsWith('/contact');
  const pageForm = $('main [data-quote-form]');
  // On touch screens, focusing a field pops the keyboard over the form before the visitor
  // has even seen it. Let them tap a field first; keep the shortcut for mouse/keyboard users.
  const touch = matchMedia('(pointer: coarse)').matches;
  if (dialog && typeof dialog.showModal === 'function') {
    const dForm = $('form', dialog);
    dialog.tabIndex = -1;
    let opener = null;
    const close = () => {
      if (!dialog.open) return;
      if (reduced) { dialog.close(); return; }
      dialog.classList.add('is-closing');
      setTimeout(() => { dialog.classList.remove('is-closing'); dialog.close(); }, 150);
    };
    dialog.addEventListener('close', () => {
      document.documentElement.classList.remove('dialog-open');
      opener?.focus?.({preventScroll: true});
      onScroll();
    });
    dialog.addEventListener('cancel', ev => { ev.preventDefault(); close(); });
    dialog.addEventListener('click', ev => { if (ev.target === dialog) close(); });
    $('[data-close]', dialog)?.addEventListener('click', close);
    document.addEventListener('click', ev => {
      const a = ev.target.closest('[data-quote]');
      if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button) return;
      ev.preventDefault();
      if (nav?.classList.contains('is-open')) setNav(false);
      const svc = a.dataset.service || '';
      if (onContact && pageForm) {
        if (svc && pageForm.setService) pageForm.setService(svc);
        pageForm.scrollIntoView({behavior: reduced ? 'auto' : 'smooth', block: 'center'});
        if (!touch) setTimeout(() => pageForm.querySelector('input[name="name"]')?.focus({preventScroll: true}), reduced ? 0 : 450);
        return;
      }
      opener = a;
      if (dForm && dForm.isConnected && dForm.setService) dForm.setService(svc);
      document.documentElement.classList.add('dialog-open');
      mobileBar?.classList.remove('is-visible');
      dialog.showModal();
      // Touch: focus the dialog itself (screen readers still land inside it, no keyboard opens).
      setTimeout(() => (touch || !svc ? dialog : dialog.querySelector('input[name="name"]'))?.focus({preventScroll: true}), 40);
    });
  }

  /* Preselect service from ?service= (e.g. /contact/?service=repair) */
  const qs = new URLSearchParams(location.search).get('service');
  if (qs) {
    const keys = {installation: 'Septic Tank Installation', repair: 'Septic Tank Repair', inspection: 'Septic Tank Inspection', replacement: 'Septic System Replacement', emergency: 'Emergency Septic Service', maintenance: 'Septic System Maintenance', drain: 'Drain Cleaning', sewer: 'Sewer Line Repair', camera: 'Sewer Camera Inspection'};
    const val = keys[qs];
    if (val) $$('main [data-quote-form]').forEach(f => f.setService(val));
  }
})();
