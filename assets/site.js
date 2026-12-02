// Elite Septic Service — navigation, quote dialog and lead forms. No dependencies.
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
  const phoneOk = v => { const d = v.replace(/\D/g, ''); return d.length === 10 || (d.length === 11 && d[0] === '1'); };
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

  function buildDays(form) {
    const box = $('[data-days]', form);
    if (!box) return;
    box.textContent = '';
    const fmt = (d, o) => d.toLocaleDateString('en-US', o);
    const d = new Date();
    d.setHours(12, 0, 0, 0);
    let added = 0;
    while (added < 14) {
      d.setDate(d.getDate() + 1);
      if (d.getDay() === 0) continue; // closed Sundays
      const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      const label = document.createElement('label');
      label.className = 'bk-day';
      label.innerHTML = `<input type="radio" name="booking_date" value="${iso}" required><span><em>${fmt(d, {weekday: 'short'})}</em><strong>${d.getDate()}</strong><em>${fmt(d, {month: 'short'})}</em></span>`;
      label.querySelector('input').setAttribute('aria-label', fmt(d, {weekday: 'long', month: 'long', day: 'numeric'}));
      box.append(label);
      added++;
    }
  }

  function enhance(form) {
    if (form.dataset.ready) return;
    form.dataset.ready = '1';
    const booking = form.hasAttribute('data-booking');
    const steps = $$('.qf-step', form);
    const stepper = $$('.qf-steps li', form);
    const picked = $('[data-picked]', form);
    const status = $('.qf-status', form);
    const phone = form.elements.namedItem('phone');
    const email = form.elements.namedItem('email');
    const name = form.elements.namedItem('name');
    if (booking) buildDays(form);

    const service = () => form.querySelector('input[name="service"]:checked')?.value || '';
    const serviceErr = $('[data-error-for="service"]', form);

    const go = (n, focus = true) => {
      if (!steps.length) return;
      form.classList.add('is-enhanced');
      steps.forEach(s => { s.hidden = s.dataset.step !== String(n); });
      stepper.forEach((li, i) => li.classList.toggle('is-on', i < n));
      if (n === 2 && picked) {
        picked.hidden = !service();
        $('[data-picked-name]', picked).textContent = service();
        if (focus) setTimeout(() => name?.focus({preventScroll: true}), 30);
      }
      if (n === 1 && focus) setTimeout(() => form.querySelector('input[name="service"]:checked, input[name="service"]')?.focus({preventScroll: true}), 30);
    };
    form.setService = value => {
      const r = $$('input[name="service"]', form).find(x => x.value === value);
      if (r) r.checked = true;
      go(value && r ? 2 : 1, false);
    };
    if (steps.length) go(form.dataset.start === '2' && service() ? 2 : 1, false);

    // Keep the card the same height on both steps so the page never jumps.
    form.lockHeight = () => {
      if (!steps.length || !form.offsetParent) return;
      form.style.minHeight = '';
      const shown = steps.find(st => !st.hidden);
      const more = $('.qf-more', form);
      const wasOpen = more?.open;
      if (more) more.open = false;
      let h = 0;
      steps.forEach(st => { steps.forEach(x => { x.hidden = x !== st; }); h = Math.max(h, form.offsetHeight); });
      steps.forEach(x => { x.hidden = x !== shown; });
      if (more) more.open = wasOpen;
      form.style.minHeight = h + 'px';
    };
    (document.fonts?.ready || Promise.resolve()).then(() => form.lockHeight());
    let rt;
    addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => form.lockHeight(), 150); }, {passive: true});

    $$('input[name="service"]', form).forEach(r => r.addEventListener('change', () => {
      if (serviceErr) serviceErr.hidden = true;
      if (steps.length) setTimeout(() => go(2), reduced ? 0 : 140);
    }));
    $('[data-change]', form)?.addEventListener('click', () => go(1));

    phone?.addEventListener('input', () => {
      const pos = phone.selectionStart === phone.value.length;
      const f = formatPhone(phone.value);
      if (f !== phone.value) { phone.value = f; if (pos) phone.setSelectionRange(f.length, f.length); }
      if (phone.closest('.is-invalid') && phoneOk(phone.value)) fieldError(phone, '');
    });
    phone?.addEventListener('blur', () => { if (phone.value && !phoneOk(phone.value)) fieldError(phone, 'Please enter a 10-digit phone number.'); });
    name?.addEventListener('input', () => { if (name.value.trim()) fieldError(name, ''); });
    email?.addEventListener('blur', () => fieldError(email, emailOk(email.value.trim()) ? '' : 'That email doesn’t look right — or leave it blank.'));

    let sending = false;
    form.addEventListener('submit', async ev => {
      ev.preventDefault();
      if (sending) return;
      status.textContent = '';
      // validate
      if (!service()) {
        if (serviceErr) serviceErr.hidden = false;
        if (steps.length) go(1);
        else form.querySelector('input[name="service"]')?.focus();
        return;
      }
      const dateErr = $('[data-error-for="booking_date"]', form);
      if (booking && !form.querySelector('input[name="booking_date"]:checked, input[name="booking_date"][type="date"]')?.value) {
        if (dateErr) { dateErr.hidden = false; form.querySelector('input[name="booking_date"]')?.focus(); }
        return;
      } else if (dateErr) dateErr.hidden = true;
      let bad = null;
      if (!name.value.trim()) { fieldError(name, 'Please enter your name.'); bad ||= name; }
      if (!phoneOk(phone.value)) { fieldError(phone, phone.value ? 'Please enter a 10-digit phone number.' : 'Please enter your phone number.'); bad ||= phone; }
      if (email && !emailOk(email.value.trim())) { const d = email.closest('details'); if (d) d.open = true; fieldError(email, 'That email doesn’t look right — or leave it blank.'); bad ||= email; }
      if (bad) { bad.focus(); return; }

      const fd = new FormData(form);
      let message = (fd.get('message') || '').toString().trim();
      if (booking) {
        const extra = [];
        if (fd.get('window')) extra.push('Preferred time: ' + fd.get('window'));
        if ((fd.get('address') || '').toString().trim()) extra.push('Address: ' + fd.get('address').toString().trim());
        message = [message, ...extra].filter(Boolean).join('\n');
      }
      const payload = {
        name: name.value.trim(), phone: phone.value.trim(), email: (email?.value || '').trim(),
        service: service(), message, booking_date: (fd.get('booking_date') || '').toString(),
        website: (fd.get('website') || '').toString()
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
        success(form, payload, booking);
        try { window.dataLayer?.push({event: booking ? 'booking_request' : 'generate_lead', service: payload.service}); } catch (_) {}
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

  function success(form, p, booking) {
    const first = p.name.split(/\s+/)[0];
    const when = booking && p.booking_date ? new Date(p.booking_date + 'T12:00:00').toLocaleDateString('en-US', {weekday: 'long', month: 'long', day: 'numeric'}) : '';
    const box = document.createElement('div');
    box.className = 'qf-success';
    box.setAttribute('role', 'status');
    box.tabIndex = -1;
    box.innerHTML = `<div class="qf-success__ic"><svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
      <h3>Thanks${first ? ', ' + first.replace(/[<>&"]/g, '') : ''} — request received!</h3>
      <p>${booking ? `Your preferred day${when ? ' (' + when + ')' : ''} is noted.` : 'We’ve got your details.'} Here’s what happens next:</p>
      <ol><li>A local tech reviews your request.</li><li>We call you back${booking ? ' to confirm the time' : ' — usually the same day'}.</li><li>You get a flat-rate price in writing before any work.</li></ol>
      <p>Can’t wait? <a href="${TEL}"><strong>Call ${PHONE}</strong></a></p>`;
    form.style.minHeight = '';
    form.replaceChildren(box);
    box.focus({preventScroll: true});
    box.scrollIntoView({block: 'nearest', behavior: reduced ? 'auto' : 'smooth'});
  }

  $$('[data-quote-form]').forEach(enhance);

  /* ---------- quote dialog ---------- */
  const dialog = $('#quote-dialog');
  if (dialog && typeof dialog.showModal === 'function') {
    const dForm = $('form', dialog);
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
      // On the contact page, the inline form is right there.
      const inline = $('.contact-layout__form .qf, .qf--booking');
      if (inline && location.pathname.startsWith('/contact')) { ev.preventDefault(); inline.scrollIntoView({behavior: reduced ? 'auto' : 'smooth', block: 'start'}); inline.querySelector('input')?.focus({preventScroll: true}); return; }
      ev.preventDefault();
      if (nav?.classList.contains('is-open')) setNav(false);
      opener = a;
      if (dForm && dForm.isConnected && dForm.setService) dForm.setService(a.dataset.service || '');
      document.documentElement.classList.add('dialog-open');
      mobileBar?.classList.remove('is-visible');
      dialog.showModal();
      dForm?.lockHeight?.();
      const target = a.dataset.service ? dialog.querySelector('input[name="name"]') : dialog.querySelector('input[name="service"]');
      setTimeout(() => target?.focus({preventScroll: true}), 40);
    });
  }

  /* Preselect service from ?service= on the booking page */
  const qs = new URLSearchParams(location.search).get('service');
  if (qs) {
    const keys = {installation: 'Septic Tank Installation', repair: 'Septic Tank Repair', inspection: 'Septic Tank Inspection', replacement: 'Septic System Replacement', emergency: 'Emergency Septic Service', maintenance: 'Septic System Maintenance', drain: 'Drain Cleaning', sewer: 'Sewer Line Repair', camera: 'Sewer Camera Inspection'};
    const val = keys[qs];
    $$('main [data-quote-form]').forEach(f => { if (val && f.setService) f.setService(val); else if (val) { const r = $$('input[name="service"]', f).find(x => x.value === val); if (r) r.checked = true; } });
  }
})();
