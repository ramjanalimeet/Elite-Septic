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
    const chapters = $$('[data-video-chapter]', film), scenes = JSON.parse(film.dataset.scenes);
    let wanted = !reduced && !navigator.connection?.saveData, inView = true;
    const play = () => { if (wanted && inView && !document.hidden) video.play().catch(() => {}); else video.pause(); };
    const sync = () => {
      film.classList.toggle('is-playing', !video.paused);
      film.classList.toggle('has-sound', !video.muted);
      btn.setAttribute('aria-label', video.paused ? 'Play video' : 'Pause video');
      sound.setAttribute('aria-pressed', String(!video.muted));
      label.textContent = video.muted ? 'Play with sound' : 'Sound on';
    };
    const seek = t => {
      if (video.readyState) video.currentTime = t;
      else video.addEventListener('loadedmetadata', () => { video.currentTime = t; }, {once: true});
    };
    ['play', 'pause', 'volumechange'].forEach(n => video.addEventListener(n, sync));
    video.addEventListener('timeupdate', () => {
      const t = video.currentTime, now = scenes.filter(sc => t >= sc[0]).pop();
      if (now && cap.textContent !== now[1]) cap.textContent = now[1];
      if (video.duration) bar.style.transform = `scaleX(${t / video.duration})`;
      chapters.forEach(c => c.classList.toggle('is-on', t >= +c.dataset.videoChapter - .5 && t < +c.dataset.end));
    });
    video.addEventListener('ended', () => { video.muted = true; video.loop = true; play(); });
    btn.addEventListener('click', () => { wanted = video.paused; inView = true; play(); });
    sound.addEventListener('click', () => {
      video.muted = !video.muted;
      video.loop = video.muted;
      if (!video.muted) { seek(0); wanted = inView = true; play(); }
    });
    chapters.forEach(c => c.addEventListener('click', () => { seek(+c.dataset.videoChapter); wanted = inView = true; play(); }));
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


  /* ---------- custom service dropdown (keeps the native <select> for the value) ---------- */
  const SVG = d => `<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const ICONS = {
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    help: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    chev: '<path d="m6 9 6 6 6-6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    install: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',
    repair: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    inspect: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    replace: '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/>',
    maintain: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    drain: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
    pipe: '<path d="M3 7h11a5 5 0 0 1 5 5v9"/><path d="M3 11h11a1 1 0 0 1 1 1v9"/>',
    camera: '<path d="m16 13 5.2 3.1a.5.5 0 0 0 .8-.4V8.3a.5.5 0 0 0-.8-.4L16 11"/><rect x="2" y="6" width="14" height="12" rx="2"/>'
  };
  // One icon per service so the list scans at a glance.
  const optionIcon = v => /emergency/i.test(v) ? 'alert' : /not sure/i.test(v) ? 'help' : /camera/i.test(v) ? 'camera'
    : /sewer/i.test(v) ? 'pipe' : /drain/i.test(v) ? 'drain' : /maint/i.test(v) ? 'maintain' : /replace/i.test(v) ? 'replace'
    : /inspect/i.test(v) ? 'inspect' : /install/i.test(v) ? 'install' : 'repair';
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let ddUid = 0;
  function enhanceSelect(select) {
    if (select.dataset.dd) return;
    select.dataset.dd = '1';
    const id = 'dd' + (++ddUid);
    const wrap = select.closest('.input-ic') || select.parentElement;
    const lead = wrap.querySelector(':scope > svg');
    const options = [...select.options].filter(o => o.value);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'dd-btn';
    btn.id = id + '-btn';
    btn.setAttribute('aria-haspopup', 'listbox');
    btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = `<span class="dd-value"></span>${SVG(ICONS.chev).replace('class="i"', 'class="i dd-chev"')}`;
    const list = document.createElement('ul');
    list.className = 'dd-list';
    list.id = id + '-list';
    list.setAttribute('role', 'listbox');
    list.tabIndex = -1;
    list.hidden = true;
    btn.setAttribute('aria-controls', list.id);
    // The close "button" is decorative (aria-hidden): keyboard users close with Escape, touch users tap it,
    // the backdrop, or drag the sheet down. Real buttons don't belong inside a listbox.
    // Rows read like the homeowner's problem: a short title, then a plain-English hint.
    // <optgroup>s become small section headings.
    const esc = v => v.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
    let html = `<li class="dd-head" role="presentation"><span>Choose a service</span><span class="dd-x" aria-hidden="true">${SVG(ICONS.x)}</span></li>`;
    let group = null;
    options.forEach((o, i) => {
      const g = o.parentElement.tagName === 'OPTGROUP' ? o.parentElement.label : '';
      if (g && g !== group) html += `<li class="dd-group" role="presentation">${esc(g)}</li>`;
      group = g;
      const urgent = /emergency/i.test(o.value), unsure = /not sure/i.test(o.value);
      const hint = o.dataset.hint ? `<span class="dd-h">${esc(o.dataset.hint)}</span>` : '';
      html += `<li role="option" id="${id}-o${i}" data-value="${esc(o.value)}" class="dd-opt${urgent ? ' is-urgent' : ''}${unsure ? ' is-unsure' : ''}" aria-selected="false"><span class="dd-ic">${SVG(ICONS[optionIcon(o.value)])}</span><span class="dd-label"><span class="dd-t">${esc(o.textContent)}</span>${hint}</span>${SVG(ICONS.check).replace('class="i"', 'class="i dd-tick"')}</li>`;
    });
    list.innerHTML = html;
    const label = select.closest('.field')?.querySelector('label');
    if (label) { label.htmlFor = btn.id; label.id ||= id + '-label'; btn.setAttribute('aria-labelledby', `${label.id} ${btn.id}`); list.setAttribute('aria-labelledby', label.id); }
    select.classList.add('dd-native');
    select.tabIndex = -1;
    select.setAttribute('aria-hidden', 'true');
    wrap.classList.add('dd');
    wrap.append(btn, list);
    if (lead) btn.prepend(lead);
    select.eliteFocus = () => btn.focus();
    const opts = [...list.querySelectorAll('.dd-opt')];
    const title = li => li.querySelector('.dd-t').textContent.trim().toLowerCase();
    let active = -1;
    const sync = () => {
      const o = select.selectedOptions[0];
      const has = !!select.value;
      btn.querySelector('.dd-value').textContent = has ? o.textContent : (select.options[0]?.textContent || 'Choose…');
      btn.classList.toggle('is-placeholder', !has);
      opts.forEach(li => li.setAttribute('aria-selected', String(li.dataset.value === select.value)));
    };
    const setActive = i => {
      active = Math.max(0, Math.min(opts.length - 1, i));
      opts.forEach((li, n) => li.classList.toggle('is-active', n === active));
      list.setAttribute('aria-activedescendant', opts[active].id);
      opts[active].scrollIntoView({block: 'nearest'});
    };
    // Every screen size gets the same centred popup over a backdrop that fades in and
    // catches outside taps, so a tap never falls through to the page.
    const sheet = () => false;
    const backdrop = document.createElement('div');
    backdrop.className = 'dd-backdrop';
    backdrop.hidden = true;
    wrap.append(backdrop);
    backdrop.addEventListener('click', () => close(false));
    addEventListener('resize', () => { if (!list.hidden && sheet() !== list.classList.contains('is-sheet')) close(false); });
    const open = (viaKeyboard = false) => {
      if (list.classList.contains('is-closing')) { clearTimeout(closing); finish(false); }
      if (!list.hidden) return;
      // Only keyboard users need a highlighted row on open; for taps it looks like a pre-selected answer.
      list.classList.toggle('is-kbd', viaKeyboard);
      document.querySelectorAll('.dd.is-open').forEach(x => x !== wrap && x.ddClose?.(false));
      list.removeAttribute('style');
      list.classList.toggle('is-sheet', sheet());
      list.classList.toggle('is-pop', !sheet());
      backdrop.hidden = false;
      list.hidden = false;
      void backdrop.offsetWidth;  // start the fade from transparent
      wrap.classList.add('is-open');
      // Sections like the hero are their own layer, below the sticky header: lift them
      // while the popup is open so the backdrop covers the whole page, header included.
      for (let el = wrap.parentElement; el && el !== document.body; el = el.parentElement) {
        const cs = getComputedStyle(el);
        if (cs.isolation === 'isolate' || (cs.zIndex !== 'auto' && cs.position !== 'static')) el.classList.add('dd-raise');
      }
      document.documentElement.classList.add('dd-sheet-open');
      btn.setAttribute('aria-expanded', 'true');
      list.scrollTop = 0;
      const cur = opts.findIndex(li => li.dataset.value === select.value);
      setActive(cur >= 0 ? cur : 0);
      list.focus({preventScroll: true});
    };
    let closing;
    const close = (refocus = true) => {
      if (list.hidden) return;
      if (!reducedMotion && !list.classList.contains('is-closing')) {
        // Let the sheet slide away / the popup fade out before hiding it.
        list.classList.add('is-closing');
        wrap.classList.remove('is-open');
        btn.setAttribute('aria-expanded', 'false');
        document.documentElement.classList.remove('dd-sheet-open');
        if (refocus) btn.focus({preventScroll: true});
        closing = setTimeout(() => finish(false), list.classList.contains('is-sheet') ? 200 : 170);
        return;
      }
      finish(refocus);
    };
    const finish = refocus => {
      if (list.hidden) return;
      list.classList.remove('is-closing');
      list.hidden = true;
      backdrop.hidden = true;
      document.querySelectorAll('.dd-raise').forEach(el => el.classList.remove('dd-raise'));
      list.style.transform = '';
      list.style.transition = '';
      wrap.classList.remove('is-open');
      document.documentElement.classList.remove('dd-sheet-open');
      btn.setAttribute('aria-expanded', 'false');
      if (refocus) btn.focus({preventScroll: true});
    };
    wrap.ddClose = close;
    // Phone bottom sheet: drag it down (from the handle, or when the list is scrolled to the top) to close.
    let dragY = null, dragDy = 0;
    list.addEventListener('touchstart', ev => {
      if (!list.classList.contains('is-sheet')) return;
      const onHandle = ev.touches[0].clientY - list.getBoundingClientRect().top < 44;
      if (!onHandle && list.scrollTop > 0) return;
      dragY = ev.touches[0].clientY; dragDy = 0;
      list.style.transition = 'none';
    }, {passive: true});
    list.addEventListener('touchmove', ev => {
      if (dragY === null) return;
      dragDy = Math.max(0, ev.touches[0].clientY - dragY);
      if (dragDy > 0) { ev.preventDefault(); list.style.transform = `translateY(${dragDy}px)`; }
    }, {passive: false});
    const endDrag = () => {
      if (dragY === null) return;
      dragY = null;
      list.style.transition = 'transform .2s ease';
      if (dragDy > Math.min(120, list.offsetHeight * 0.25)) {
        list.style.transform = 'translateY(100%)';
        setTimeout(() => finish(false), 180);
        wrap.classList.remove('is-open');
        btn.setAttribute('aria-expanded', 'false');
        document.documentElement.classList.remove('dd-sheet-open');
      } else list.style.transform = '';
      dragDy = 0;
    };
    list.addEventListener('touchend', endDrag);
    list.addEventListener('touchcancel', endDrag);
    const choose = i => {
      select.value = opts[i].dataset.value;
      select.dispatchEvent(new Event('change', {bubbles: true}));
      // A brief beat so the tick on the chosen row registers before the popup closes.
      if (reducedMotion) close(); else setTimeout(() => close(), 140);
    };
    btn.addEventListener('click', ev => (list.hidden || list.classList.contains('is-closing') ? open(ev.detail === 0) : close()));
    btn.addEventListener('keydown', ev => {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(ev.key)) { ev.preventDefault(); open(true); }
    });
    list.addEventListener('keydown', ev => {
      if (/^(Arrow|Home|End)/.test(ev.key)) list.classList.add('is-kbd');
      if (ev.key === 'ArrowDown') { ev.preventDefault(); setActive(active + 1); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); setActive(active - 1); }
      else if (ev.key === 'Home') { ev.preventDefault(); setActive(0); }
      else if (ev.key === 'End') { ev.preventDefault(); setActive(opts.length - 1); }
      else if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); choose(active); }
      else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); close(); }
      else if (ev.key === 'Tab') close(false);
      else if (ev.key.length === 1) {
        const k = ev.key.toLowerCase();
        const n = opts.findIndex((li, j) => j > active && title(li).startsWith(k));
        const m = n >= 0 ? n : opts.findIndex(li => title(li).startsWith(k));
        if (m >= 0) setActive(m);
      }
    });
    list.addEventListener('click', ev => {
      const li = ev.target.closest('.dd-opt');
      if (li) choose(opts.indexOf(li));
      else if (ev.target.closest('.dd-x')) close();
    });
    list.addEventListener('mousemove', ev => { const li = ev.target.closest('.dd-opt'); if (li && opts.indexOf(li) !== active) { list.classList.add('is-kbd'); setActive(opts.indexOf(li)); } });
    document.addEventListener('pointerdown', ev => { if (!list.hidden && !wrap.contains(ev.target)) close(false); });
    select.addEventListener('change', sync);
    sync();
  }

  function enhance(form) {
    if (form.dataset.ready) return;
    form.dataset.ready = '1';
    const steps = $$('.qf-step', form);
    const stepper = $$('.qf-steps li', form);
    const picked = $('[data-picked]', form);
    const status = $('.qf-status', form);
    const phone = form.elements.namedItem('phone');
    const email = form.elements.namedItem('email');
    const name = form.elements.namedItem('name');

    const select = form.querySelector('select[name="service"]');
    if (select) enhanceSelect(select);
    // A blank dropdown never blocks a lead: it's sent as "not sure" and we ask on the call.
    const NOT_SURE = 'Not sure / something else';
    const service = () => (select ? select.value : (form.querySelector('input[name="service"]:checked')?.value || '')) || NOT_SURE;
    const msg = form.elements.namedItem('message');
    const msgHint = msg?.placeholder || '';
    const urgent = $('[data-urgent]', form);
    const onService = () => {
      const o = select?.selectedOptions[0];
      if (msg) msg.placeholder = (o && o.value && o.dataset.msg) || msgHint;
      if (urgent) urgent.hidden = !/emergency/i.test(select?.value || '');
    };
    let quiet = false;
    select?.addEventListener('change', () => {
      onService();
      if (select.value && !quiet) track('service_selected', {service: select.value, form_location: location.pathname});
    });
    // Funnel signal: how many visitors start the form vs. send it.
    let started = false;
    const start = () => { if (!started) { started = true; track('form_start', {form_location: location.pathname}); } };
    form.addEventListener('focusin', start);
    form.addEventListener('change', start);
    onService();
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
      if (select) {
        select.value = [...select.options].some(o => o.value === value) ? value : '';
        // Programmatic preselect: update the form without counting it as the visitor's choice.
        quiet = true;
        select.dispatchEvent(new Event('change'));
        quiet = false;
        return;
      }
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
    phone?.addEventListener('blur', () => { if (phone.value && !phoneOk(phone.value)) fieldError(phone, 'Please enter a valid 10-digit US phone number.'); });
    name?.addEventListener('input', () => { if (name.value.trim()) fieldError(name, ''); });
    email?.addEventListener('blur', () => fieldError(email, emailOk(email.value.trim()) ? '' : 'That email doesn’t look right — or leave it blank.'));

    let sending = false;
    form.addEventListener('submit', async ev => {
      ev.preventDefault();
      if (sending) return;
      status.textContent = '';
      // validate
      if (!select && !form.querySelector('input[name="service"]:checked')) {
        if (serviceErr) serviceErr.hidden = false;
        if (steps.length) go(1);
        else form.querySelector('input[name="service"]')?.focus();
        return;
      }
      let bad = null;
      if (!name.value.trim()) { fieldError(name, 'Please enter your name.'); bad ||= name; }
      if (!phoneOk(phone.value)) { fieldError(phone, phone.value ? 'Please enter a valid 10-digit US phone number.' : 'Please enter your phone number.'); bad ||= phone; }
      if (email && !emailOk(email.value.trim())) { const d = email.closest('details'); if (d) d.open = true; fieldError(email, 'That email doesn’t look right — or leave it blank.'); bad ||= email; }
      if (bad) { (bad.eliteFocus || bad.focus).call(bad); return; }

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
    form.style.minHeight = '';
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
      setTimeout(() => (touch ? dialog : dialog.querySelector('input[name="name"]'))?.focus({preventScroll: true}), 40);
    });
  }

  /* Preselect service from ?service= (e.g. /contact/?service=repair) */
  const qs = new URLSearchParams(location.search).get('service');
  if (qs) {
    const keys = {installation: 'Septic Tank Installation', repair: 'Septic Tank Repair', inspection: 'Septic Tank Inspection', replacement: 'Septic System Replacement', emergency: 'Emergency Septic Service', maintenance: 'Septic System Maintenance', drain: 'Drain Cleaning', sewer: 'Sewer Line Repair', camera: 'Sewer Camera Inspection'};
    const val = keys[qs];
    $$('main [data-quote-form]').forEach(f => { if (val && f.setService) f.setService(val); else if (val) { const r = $$('input[name="service"]', f).find(x => x.value === val); if (r) r.checked = true; } });
  }
})();
