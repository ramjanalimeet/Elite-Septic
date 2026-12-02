// Shared form submission for inline quotes, the quote dialog, and bookings.
(() => {
  const initialized = new WeakSet();
  function init(form) {
    if (!form || initialized.has(form)) return;
    initialized.add(form);
    const booking = form.classList.contains('esb__form');
    form.classList.remove('ff-form-loading');
    if (!booking) {
      const name = form.elements.namedItem('names_1[first_name]') || form.elements.namedItem('name');
      const phone = form.elements.namedItem('phone');
      const email = form.elements.namedItem('email');
      const service = form.elements.namedItem('dropdown') || form.elements.namedItem('service');
      if (name) { name.required = true; name.autocomplete = 'name'; name.placeholder ||= 'Your full name'; }
      if (phone) { phone.required = true; phone.autocomplete = 'tel'; phone.inputMode = 'tel'; phone.placeholder ||= '(936) 555-0123'; }
      if (service) service.required = true;
      const message = form.elements.namedItem('message');
      if (message) message.placeholder ||= 'Your location, the problem, or a good time to call…';
      if (email) { email.autocomplete = 'email'; email.placeholder ||= 'you@example.com'; if (email.getAttribute('aria-required') === 'true') email.required = true; }
    }
    const notice = document.createElement('p');
    notice.className = 'mirror-form-notice';
    notice.setAttribute('role', 'status');
    notice.tabIndex = -1;
    notice.style.cssText = 'font-size:13px;line-height:1.5;margin:12px 0;color:inherit';
    form.append(notice);
    let sending = false;
    form.addEventListener('submit', async event => {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (sending || !form.reportValidity()) return;
      const serviceField = form.elements.namedItem('dropdown') || form.elements.namedItem('service');
      if (serviceField?.eliteSelect && !serviceField.eliteSelect.validate()) return;
      const fields = new FormData(form);
      const value = (...keys) => keys.map(key => fields.get(key)).find(Boolean) || '';
      const payload = {
        name: value('names_1[first_name]', 'name', 'full_name', 'b_name'),
        phone: value('phone', 'b_phone'), email: value('email', 'b_email'),
        service: value('dropdown', 'service'), message: value('message', 'notes', 'bnotes'),
        booking_date: value('bdate', 'booking_date'), website: value('website')
      };
      if (booking) {
        payload.message += '\nAddress: ' + value('b_address') + ', ' + value('b_city') + ' ' + value('b_zip');
        if (fields.get('bwindow')) payload.message += '\nPreferred time: ' + fields.get('bwindow');
      }
      const button = form.querySelector('[type="submit"]');
      sending = true;
      if (button) button.disabled = true;
      form.setAttribute('aria-busy', 'true');
      notice.dataset.error = 'false';
      notice.textContent = 'Sending your request…';
      try {
        const response = await fetch('/api/submissions', {
          method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Unable to send your request. Please call (936) 208–3153.');
        form.reset();
        notice.textContent = booking
          ? 'Your booking request has been received. We will contact you to confirm availability.'
          : 'Thank you! Your request has been received. Our team will contact you shortly.';
        notice.focus({preventScroll: true});
        if (form.closest('dialog[open]')) notice.scrollIntoView({block: 'nearest'});
      } catch (error) {
        notice.dataset.error = 'true';
        notice.textContent = error.message === 'Failed to fetch'
          ? 'We couldn’t connect. Please try again, or call (936) 208–3153.'
          : error.message || 'Unable to send your request. Please call (936) 208–3153.';
        notice.focus({preventScroll: true});
        if (form.closest('dialog[open]')) notice.scrollIntoView({block: 'nearest'});
      } finally {
        sending = false;
        form.removeAttribute('aria-busy');
        if (button) button.disabled = false;
      }
    }, true);
  }
  window.EliteForms = {init};
  document.querySelectorAll('form.frm-fluent-form, form.esb__form').forEach(init);
})();
