// Customer cancel page. Uses BLACKFIN_SITE.bookingApi.
(function () {
  var root = document.getElementById('cancel-app');
  if (!root) return;
  var API = (window.BLACKFIN_SITE && window.BLACKFIN_SITE.bookingApi) || '';
  var qp = new URLSearchParams(location.search);
  var booking = (qp.get('booking') || '').toLowerCase();
  var token = qp.get('token') || '';

  function el(tag, attrs, children) {
    var n = document.createElement(tag);
    attrs = attrs || {};
    Object.keys(attrs).forEach(function (k) {
      if (k === 'text') n.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on' && typeof attrs[k] === 'function') n.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] != null) n.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function show(nodes) { root.replaceChildren.apply(root, nodes.filter(Boolean)); }
  function field(id, label, type, value) {
    return el('label', { class: 'block mb-4', for: id }, [
      el('span', { class: 'block text-sm font-semibold tracking-widest uppercase mb-2', text: label }),
      el('input', { id: id, name: id, type: type || 'text', value: value || '', class: 'w-full bg-secondary border border-border rounded px-4 py-3 text-foreground', autocomplete: 'on' })
    ]);
  }
  function homeHref() {
    var a = document.querySelector('header a');
    return (a && a.getAttribute('href')) || '/';
  }
  function message(title, body) {
    show([
      el('h2', { class: 'font-heading text-2xl font-bold uppercase mb-3', text: title }),
      el('p', { class: 'text-muted-foreground leading-relaxed', text: body }),
      el('p', { class: 'mt-8' }, [el('a', { href: homeHref(), class: 'text-sm font-semibold tracking-widest uppercase', text: 'Back to BlackFin' })])
    ]);
  }
  function cancel(body) {
    show([el('p', { class: 'text-muted-foreground', text: 'Canceling…' })]);
    var url, payload;
    if (body.booking && /^[0-9a-f]{32}$/.test(body.booking) && body.token) {
      url = API + '/api/booking/' + body.booking + '/customer-cancel';
      payload = { token: body.token };
    } else {
      url = API + '/api/customer-cancel';
      payload = body;
    }
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      .then(function (r) { return r.json().then(function (j) { return { status: r.status, body: j }; }); })
      .then(function (r) {
        if (r.status === 200 && r.body && r.body.ok) {
          var b = r.body.booking || {};
          var extra = ' Nothing is owed on this booking.';
          if (b.status === 'canceled_refund_due_venmo') extra = ' Your Venmo refund of the payment minus the $30 fee will be sent shortly.';
          else if (b.refundAmountCents > 0) extra = ' A refund of your payment minus the $30 cancellation fee is on the way.';
          message('Booking canceled', 'Your ride has been canceled.' + extra);
        } else {
          message('We could not cancel that booking', (r.body && r.body.message) || 'Please check the details and try again, or email info@blackfinalaska.com.');
        }
      })
      .catch(function () {
        message('Something went wrong', 'Please try again, or email info@blackfinalaska.com.');
      });
  }

  function form() {
    var wrap = el('form', { id: 'cancel-form' }, [
      field('reference', 'Booking reference', 'text', ''),
      field('email', 'Email used to book', 'email', ''),
      el('button', { type: 'submit', class: 'mt-2 px-6 py-3 bg-primary text-primary-foreground font-semibold text-sm tracking-widest uppercase', text: 'Cancel this booking' })
    ]);
    wrap.addEventListener('submit', function (e) {
      e.preventDefault();
      cancel({
        reference: (document.getElementById('reference').value || '').trim(),
        email: (document.getElementById('email').value || '').trim()
      });
    });
    show([
      el('p', { class: 'text-muted-foreground mb-6', text: 'Enter your booking reference (the 8-character code from your confirmation) and the email you used to book.' }),
      wrap
    ]);
  }

  if (booking && token && /^[0-9a-f]{32}$/.test(booking)) {
    var btn = el('button', { type: 'button', id: 'confirm-cancel', class: 'px-6 py-3 bg-primary text-primary-foreground font-semibold text-sm tracking-widest uppercase', text: 'Cancel this booking' });
    show([
      el('p', { class: 'text-muted-foreground mb-6', text: 'This will cancel booking ' + booking.slice(0, 8).toUpperCase() + '. You will receive a refund of your payment minus a $30 cancellation fee, or nothing will be owed if you have not paid yet.' }),
      btn
    ]);
    btn.addEventListener('click', function () { cancel({ booking: booking, token: token }); });
  } else {
    form();
  }
})();
