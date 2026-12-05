/* BlackFin booking widget (no dependencies). Usage:
   BlackfinBooking.mount(document.getElementById('x'), { api: 'https://worker.example', returnUrl: location.origin + location.pathname }) */
(function () {
  'use strict';

  function h(tag, attrs) {
    var el = document.createElement(tag);
    attrs = attrs || {};
    Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v === false || v === null || v === undefined) return;
      if (k === 'class') el.className = v;
      else if (k === 'text') el.textContent = v;
      else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
      else if (k === 'value') el.value = v;
      else el.setAttribute(k, v === true ? '' : v);
    });
    (function add(list) {
      for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c === null || c === undefined || c === false) continue;
        if (Array.isArray(c)) add(c);
        else el.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
      }
    })(Array.prototype.slice.call(arguments, 2));
    return el;
  }
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DOW = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ym(y, m) { return y + '-' + pad(m); }

  function mount(root, opts) {
    opts = opts || {};
    var api = (opts.api || '').replace(/\/$/, '');
    var returnUrl = opts.returnUrl || (location.origin + location.pathname);
    var inIframe = window.self !== window.top;
    var S = {
      cfg: null, level: '', month: null, months: [], avail: {}, day: '', slot: null, slotLabel: '',
      f: { customerName: '', customerEmail: '', customerPhone: '', riderName: '', riderAge: '', guardianName: '', signature: '', waiverAccepted: false, website: '' },
      errors: {}, busy: false, message: '', sameAsRider: false, paymentMethod: '',
    };

    function call(path, init) {
      return fetch(api + path, init).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; });
      });
    }
    function money(c) { return '$' + (c / 100).toFixed(2).replace(/\.00$/, ''); }
    function reportHeight() {
      if (!inIframe) return;
      try { parent.postMessage({ type: 'blackfin-booking-height', height: document.documentElement.scrollHeight }, '*'); } catch (e) { /* ignore */ }
    }

    function riderAgeNum() { return parseInt(S.f.riderAge, 10); }
    function ageKnown() { var a = riderAgeNum(); return S.f.riderAge !== '' && !isNaN(a); }
    function isTooYoung() { return ageKnown() && riderAgeNum() < (S.cfg.minRiderAge || 9); }
    function isMinor() { return ageKnown() && !isTooYoung() && riderAgeNum() < S.cfg.adultAge; }
    function ageRule() { return 'Riders must be at least ' + (S.cfg.minRiderAge || 9) + ' years old; riders under 18 need a parent or guardian to sign the waiver.'; }

    /* ---------- month list ---------- */
    function buildMonths(cfg) {
      var out = [], now = new Date(), y = now.getFullYear(), m = now.getMonth() + 1;
      for (var i = 0; i < 18; i++) {
        var a = cfg.seasonStartMonth, b = cfg.seasonEndMonth;
        var inSeason = a <= b ? (m >= a && m <= b) : (m >= a || m <= b);
        if (inSeason) out.push({ y: y, m: m });
        m++; if (m > 12) { m = 1; y++; }
      }
      return out;
    }
    function loadMonth(mo) {
      var key = ym(mo.y, mo.m);
      if (S.avail[key]) return Promise.resolve();
      return call('/api/availability?month=' + key).then(function (r) {
        S.avail[key] = (r.body && r.body.days) || {};
      }).catch(function () { S.avail[key] = {}; S.message = 'Could not load times. Please refresh.'; });
    }

    /* ---------- rendering ---------- */
    function step(num, title, body) {
      return h('section', { class: 'bfb-step' },
        h('header', null, h('span', { class: 'bfb-num', text: num }), h('h3', { text: title })),
        h('div', { class: 'bfb-body' }, body));
    }
    function field(label, id, input, key) {
      return h('div', { class: 'bfb-field' }, h('label', { class: 'l', for: id, text: label }), input, h('span', { class: 'err', id: 'err-' + id, text: S.errors[key] || '' }));
    }
    function textInput(key, id, type, extra) {
      var attrs = { id: id, name: key, type: type || 'text', value: S.f[key], 'aria-invalid': S.errors[key] ? 'true' : false,
        oninput: function (e) { S.f[key] = e.target.value; if (extra && extra.live) render(true); }, autocomplete: (extra && extra.ac) || 'off' };
      if (extra && extra.inputmode) attrs.inputmode = extra.inputmode;
      if (extra && extra.min !== undefined) { attrs.min = extra.min; attrs.max = extra.max; }
      return h('input', attrs);
    }

    function levelsStep() {
      var wrap = h('div', { class: 'bfb-levels', role: 'radiogroup', 'aria-label': 'Ride level' });
      S.cfg.levels.forEach(function (lv, i) {
        wrap.appendChild(h('button', { type: 'button', class: 'bfb-level', role: 'radio', 'aria-checked': S.level === lv.id ? 'true' : 'false',
          onclick: function () { S.level = lv.id; render(); } },
          h('span', { class: 'n', text: pad(i + 1) }), h('span', { class: 't', text: lv.name }), h('span', { class: 'd', text: lv.description })));
      });
      return step('01', 'Choose Your Level', [wrap, S.errors.level ? h('p', { class: 'err', text: S.errors.level }) : null]);
    }

    function whenStep() {
      var mo = S.months[S.month];
      var key = ym(mo.y, mo.m);
      var days = S.avail[key] || {};
      var first = new Date(Date.UTC(mo.y, mo.m - 1, 1)).getUTCDay();
      var dim = new Date(Date.UTC(mo.y, mo.m, 0)).getUTCDate();
      var grid = h('div', { class: 'bfb-grid', role: 'group', 'aria-label': 'Choose a date' });
      DOW.forEach(function (d) { grid.appendChild(h('div', { class: 'bfb-dow', text: d })); });
      for (var i = 0; i < first; i++) grid.appendChild(h('div', { class: 'bfb-blank' }));
      for (var d = 1; d <= dim; d++) {
        (function (d) {
          var dk = key + '-' + pad(d);
          var open = (days[dk] || []).length > 0;
          grid.appendChild(h('button', { type: 'button', class: 'bfb-day', text: String(d), disabled: !open, 'aria-pressed': S.day === dk ? 'true' : 'false',
            'aria-label': MONTHS[mo.m - 1] + ' ' + d + (open ? '' : ', unavailable'),
            onclick: function () { S.day = dk; S.slot = null; render(); } }));
        })(d);
      }
      var cal = h('div', null,
        h('div', { class: 'bfb-cal-head' },
          h('button', { type: 'button', class: 'bfb-iconbtn', 'aria-label': 'Previous month', disabled: S.month === 0, onclick: function () { go(-1); } }, '‹'),
          h('b', { text: MONTHS[mo.m - 1] + ' ' + mo.y }),
          h('button', { type: 'button', class: 'bfb-iconbtn', 'aria-label': 'Next month', disabled: S.month >= S.months.length - 1, onclick: function () { go(1); } }, '›')),
        grid);
      var times = h('div', null);
      if (S.day) {
        var slots = (S.avail[S.day.slice(0, 7)] || {})[S.day] || [];
        var label = new Date(S.day + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
        times.appendChild(h('h4', { class: 'bfb-times-h', text: label }));
        times.appendChild(h('p', { class: 'bfb-hint', text: 'Times are Alaska time (' + (slots[0] ? slots[0].tz : 'AKDT') + '). Each ride is ' + S.cfg.rideMinutes + ' minutes.' }));
        if (!slots.length) times.appendChild(h('p', { class: 'bfb-empty', text: 'No times left on this day.' }));
        var t = h('div', { class: 'bfb-times' });
        slots.forEach(function (s) {
          t.appendChild(h('button', { type: 'button', class: 'bfb-time', text: s.time, 'aria-pressed': S.slot === s.start ? 'true' : 'false',
            onclick: function () { S.slot = s.start; S.slotLabel = label + ' at ' + s.time + ' ' + s.tz; render(); } }));
        });
        times.appendChild(t);
      } else {
        times.appendChild(h('p', { class: 'bfb-empty', text: 'Pick a date to see open times. Season: ' + MONTHS[S.cfg.seasonStartMonth - 1] + ' to ' + MONTHS[S.cfg.seasonEndMonth - 1] + '.' }));
      }
      return step('02', 'Pick a Date & Time', [h('div', { class: 'bfb-when' }, cal, times), S.errors.slotStart ? h('p', { class: 'err', text: S.errors.slotStart }) : null]);
    }
    function go(delta) {
      var n = S.month + delta;
      if (n < 0 || n >= S.months.length) return;
      S.month = n; S.day = ''; S.slot = null;
      loadMonth(S.months[n]).then(function () { render(); });
    }

    function detailsStep() {
      var sameBox = h('label', { class: 'bfb-check' }, h('input', { type: 'checkbox', checked: S.sameAsRider ? true : false, onchange: function (e) {
        S.sameAsRider = e.target.checked; if (S.sameAsRider) S.f.riderName = S.f.customerName; render(); } }),
        h('span', { text: 'The rider is the person booking' }));
      return step('03', 'Your Details', [
        h('p', { class: 'bfb-sub', text: 'Who is booking' }),
        h('div', { class: 'bfb-row' },
          field('Full name', 'bf-name', textInput('customerName', 'bf-name', 'text', { ac: 'name' }), 'customerName'),
          field('Email', 'bf-email', textInput('customerEmail', 'bf-email', 'email', { ac: 'email' }), 'customerEmail')),
        field('Phone', 'bf-phone', textInput('customerPhone', 'bf-phone', 'tel', { ac: 'tel' }), 'customerPhone'),
        h('p', { class: 'bfb-sub', text: 'Who is riding (one passenger per ride)' }),
        sameBox,
        h('div', { class: 'bfb-row' },
          field('Rider full name', 'bf-rider', textInput('riderName', 'bf-rider', 'text'), 'riderName'),
          field('Rider age', 'bf-age', textInput('riderAge', 'bf-age', 'number', { live: true, inputmode: 'numeric', min: S.cfg.minRiderAge || 9, max: 110 }), 'riderAge')),
        h('p', { class: 'bfb-hint', text: ageRule() }),
        isTooYoung() ? h('p', { class: 'err', text: 'Riders must be at least ' + S.cfg.minRiderAge + ' years old. We cannot book this ride.' }) : null,
      ]);
    }

    function waiverStep() {
      var w = S.cfg.waiver, minor = isMinor();
      var box = [
        h('p', { class: 'bfb-fine', text: w.status + ' Waiver ' + w.version + '.' }),
        h('div', { class: 'bfb-waiver', tabindex: '0', role: 'region', 'aria-label': 'Liability waiver text', text: w.body }),
      ];
      if (!ageKnown()) {
        box.push(h('p', { class: 'bfb-hint', text: ageRule() + ' Enter the rider’s age above to continue.' }));
      } else if (isTooYoung()) {
        box.push(h('p', { class: 'err', text: 'Riders must be at least ' + S.cfg.minRiderAge + ' years old. We cannot book this ride.' }));
      } else {
        box.push(h('p', { class: 'bfb-sub', text: minor ? 'Parent / guardian consent signature (rider is 9 to 17)' : 'Rider signature (adult, 18 or older)' }));
        if (minor) box.push(field('Parent or guardian full name', 'bf-guardian', textInput('guardianName', 'bf-guardian', 'text', { ac: 'off' }), 'guardianName'));
        box.push(field(minor ? 'Type the guardian name again as signature' : 'Type your full name as your signature', 'bf-sig', textInput('signature', 'bf-sig', 'text'), 'signature'));
        box.push(h('label', { class: 'bfb-check' }, h('input', { type: 'checkbox', checked: S.f.waiverAccepted ? true : false, 'aria-invalid': S.errors.waiverAccepted ? 'true' : false, onchange: function (e) { S.f.waiverAccepted = e.target.checked; } }),
          h('span', { text: minor ? w.guardianAttestation : w.adultAttestation })));
        if (S.errors.waiverAccepted) box.push(h('p', { class: 'err', text: S.errors.waiverAccepted }));
      }
      return step('04', 'Liability Waiver', box);
    }

    function payStep() {
      var lv = S.cfg.levels.filter(function (l) { return l.id === S.level; })[0];
      var dl = h('dl', { class: 'bfb-summary' },
        h('dt', { text: 'Level' }), h('dd', { text: lv ? lv.name : 'Not chosen yet' }),
        h('dt', { text: 'When' }), h('dd', { text: S.slot ? S.slotLabel : 'Not chosen yet' }),
        h('dt', { text: 'Rider' }), h('dd', { text: S.f.riderName || 'Not entered yet' }),
        h('dt', { text: 'Where' }), h('dd', { text: S.cfg.location }),
        h('dt', { text: 'Total (' + S.cfg.rideMinutes + ' min, 1 passenger)' }), h('dd', { class: 'bfb-total', text: S.cfg.price }));
      var mode = S.cfg.paymentsMode;
      var cardBlocked = mode === 'unconfigured' || mode === 'blocked';
      var venmo = (S.cfg.venmo && S.cfg.venmo.handle) || '@BlackfinAlaska';
      var choices = h('div', { class: 'bfb-pay', role: 'radiogroup', 'aria-label': 'Payment method' },
        h('button', { type: 'button', class: 'bfb-pay-choice', role: 'radio', 'aria-checked': S.paymentMethod === 'card' ? 'true' : 'false',
          disabled: cardBlocked ? true : false,
          onclick: function () { S.paymentMethod = 'card'; render(); } },
          h('span', { class: 't', text: 'Pay with Card' }),
          h('span', { class: 'd', text: cardBlocked ? 'Card checkout is not set up yet.' : (mode === 'mock' ? 'Test card checkout (no real charge).' : 'Secure card checkout with Stripe.') })),
        h('button', { type: 'button', class: 'bfb-pay-choice', role: 'radio', 'aria-checked': S.paymentMethod === 'venmo' ? 'true' : 'false',
          onclick: function () { S.paymentMethod = 'venmo'; render(); } },
          h('span', { class: 't', text: 'Pay with Venmo' }),
          h('span', { class: 'd', text: 'Send ' + S.cfg.price + ' to ' + venmo + '. Your time is held for ' + ((S.cfg.venmo && S.cfg.venmo.holdHours) || 24) + ' hours while we confirm payment.' }))
      );
      var btnText = S.busy ? 'Reserving your time…' : (S.paymentMethod === 'venmo' ? 'Hold my time and show Venmo details' : (S.paymentMethod === 'card' ? (mode === 'mock' ? 'Continue to test payment' : 'Continue to secure card payment') : 'Choose a payment option'));
      var blocked = isTooYoung() || !S.paymentMethod || (S.paymentMethod === 'card' && cardBlocked);
      var parts = [dl, h('p', { class: 'bfb-sub', text: 'How would you like to pay?' }), choices,
        S.errors.paymentMethod ? h('p', { class: 'err', text: S.errors.paymentMethod }) : null,
        h('div', { class: 'bfb-hp', 'aria-hidden': 'true' }, h('input', { type: 'text', tabindex: '-1', autocomplete: 'off', name: 'website', oninput: function (e) { S.f.website = e.target.value; } })),
        h('button', { type: 'submit', class: 'bfb-cta', disabled: S.busy || blocked ? true : false }, S.busy ? h('span', { class: 'bfb-spin' }) : null, btnText),
      ];
      if (S.paymentMethod === 'card' && cardBlocked) parts.push(h('div', { class: 'bfb-msg', text: 'Card payments are not set up yet. You can pay by Venmo, or call ' + S.cfg.supportPhone + '.' }));
      if (S.message) parts.push(h('div', { class: 'bfb-msg', role: 'alert', text: S.message }));
      if (S.paymentMethod === 'card') {
        parts.push(h('p', { class: 'bfb-fine', text: 'Your time is held for about 35 minutes while you pay. Card payments are processed by Stripe. BlackFin never sees your card number.' }));
      } else if (S.paymentMethod === 'venmo') {
        parts.push(h('p', { class: 'bfb-fine', text: 'We will hold your time for ' + ((S.cfg.venmo && S.cfg.venmo.holdHours) || 24) + ' hours and show you the Venmo handle, the exact amount, and a booking reference to put in the Venmo note.' }));
      }
      parts.push(h('p', { class: 'bfb-fine', text: S.cfg.cancellationPolicy }));
      return step('05', 'Review & Pay', parts);
    }

    function render(keepFocus) {
      var active = document.activeElement, id = active && active.id, pos = active && active.selectionStart;
      var form = h('form', { novalidate: true, onsubmit: submit });
      if (S.cfg.paymentsMode === 'test' || S.cfg.paymentsMode === 'mock') {
        form.appendChild(h('div', { class: 'bfb-test' }, h('strong', { text: 'Test mode' }),
          S.cfg.paymentsMode === 'mock' ? ' This is a preview. No real card is used or charged; payment is simulated.' : ' Stripe test mode: use card 4242 4242 4242 4242, any future expiry and any CVC. No real card is charged.'));
      }
      form.appendChild(levelsStep());
      form.appendChild(whenStep());
      form.appendChild(detailsStep());
      form.appendChild(waiverStep());
      form.appendChild(payStep());
      root.replaceChildren(h('div', { class: 'bfb' }, form));
      if (id) { var el = document.getElementById(id); if (el && keepFocus) { el.focus(); try { if (pos != null) el.setSelectionRange(pos, pos); } catch (e) { /* number input */ } } }
      reportHeight();
    }

    /* ---------- submit ---------- */
    function submit(e) {
      e.preventDefault();
      if (S.busy) return;
      S.errors = {}; S.message = '';
      var pre = {};
      if (!S.level) pre.level = 'Choose a level.';
      if (!S.slot) pre.slotStart = 'Choose a date and time.';
      if (isTooYoung()) pre.riderAge = 'Riders must be at least ' + S.cfg.minRiderAge + ' years old. We cannot book this ride.';
      if (!S.paymentMethod) pre.paymentMethod = 'Choose Pay with Card or Pay with Venmo.';
      if (Object.keys(pre).length) { S.errors = pre; render(); focusFirstError(); return; }
      S.busy = true; render();
      var f = S.f;
      var body = {
        level: S.level, slotStart: S.slot, customerName: f.customerName, customerEmail: f.customerEmail, customerPhone: f.customerPhone,
        riderName: f.riderName, riderAge: f.riderAge, guardianName: f.guardianName, signature: f.signature,
        waiverAccepted: f.waiverAccepted === true, waiverVersion: S.cfg.waiver.version, website: f.website, returnUrl: returnUrl,
        paymentMethod: S.paymentMethod,
      };
      call('/api/book', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(function (r) {
        S.busy = false;
        if (r.status === 200 && r.body.status === 'awaiting_venmo' && r.body.venmo) { showVenmo(r.body); return; }
        if (r.status === 200 && r.body.checkoutUrl) { redirect(r.body.checkoutUrl); return; }
        if (r.status === 400 && r.body.errors) { S.errors = r.body.errors; S.message = 'Please fix the highlighted fields.'; }
        else if (r.status === 409) { S.message = r.body.message || 'That time was just booked.'; S.avail = {}; S.slot = null; loadMonth(S.months[S.month]).then(function () { render(); }); return; }
        else S.message = (r.body && r.body.message) || 'Something went wrong. Please try again.';
        render(); focusFirstError();
      }).catch(function () { S.busy = false; S.message = 'Network error. Please try again.'; render(); });
    }
    function focusFirstError() {
      setTimeout(function () {
        var el = root.querySelector('[aria-invalid="true"], .err:not(:empty), .bfb-msg');
        if (el && el.scrollIntoView) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }, 30);
    }
    function redirect(url) {
      if (inIframe) {
        try { window.top.location.href = url; return; } catch (e) { /* cross-origin top blocked */ }
        root.replaceChildren(h('div', { class: 'bfb' }, h('div', { class: 'bfb-result' }, h('h2', { text: 'Time held' }),
          h('p', { text: 'Continue to payment to finish your booking.' }), h('p', null, h('a', { class: 'bfb-cta', style: 'display:block;text-decoration:none;padding-top:16px', href: url, target: '_top', rel: 'noopener', text: 'Continue to payment' })))));
        reportHeight();
        return;
      }
      window.location.href = url;
    }

    /* ---------- return from checkout ---------- */
    function showVenmo(info) {
      var v = info.venmo;
      var hours = (S.cfg.venmo && S.cfg.venmo.holdHours) || 24;
      showResult(h('div', { class: 'bfb-result' },
        h('h2', { text: 'Pay with Venmo' }),
        h('p', { class: 'big', text: 'Send ' + info.amount + ' to ' + v.handle }),
        h('p', { text: 'Put this exact note on the Venmo payment so we can match it to your ride:' }),
        h('p', { class: 'big', text: v.note }),
        h('p', { text: 'Your booking reference is ' + info.reference + '. We will hold this time for ' + hours + ' hours while we confirm the payment. Your driver will see the ride as Venmo pending until then.' }),
        h('p', null, h('a', { class: 'bfb-cta', style: 'display:block;text-decoration:none;padding-top:16px', href: v.payUrl || v.url, target: '_blank', rel: 'noopener noreferrer', text: 'Open Venmo' })),
        h('p', { class: 'bfb-fine' }, 'Or pay @BlackfinAlaska in the Venmo app: ', h('a', { href: v.url, target: '_blank', rel: 'noopener noreferrer', text: v.url })),
        h('p', { class: 'bfb-fine', text: 'Questions? ' + S.cfg.supportEmail + ' · ' + S.cfg.supportPhone }),
        cancelNote(info.booking)
      ));
    }
    function cancelNote(b) {
      if (!b || !b.cancelUrl) return null;
      return h('p', { class: 'bfb-fine' }, h('a', { href: b.cancelUrl, text: 'Need to cancel? Cancel any time for a refund of your payment minus a $30 cancellation fee.' }));
    }
    function showResult(inner) { root.replaceChildren(h('div', { class: 'bfb' }, inner)); reportHeight(); root.scrollIntoView && root.scrollIntoView({ block: 'start' }); }
    function handleReturn(status, id) {
      if (status === 'cancelled') {
        call('/api/booking/' + id + '/release', { method: 'POST' }).then(function () { clean(); S.message = ''; start(); });
        return;
      }
      var tries = 0;
      showResult(h('div', { class: 'bfb-result' }, h('h2', null, h('span', { class: 'bfb-spin' }), 'Confirming…'), h('p', { text: 'Hang tight while we confirm your payment.' })));
      (function poll() {
        call('/api/booking/' + id).then(function (r) {
          var b = r.body;
          if (r.status === 200 && b.status === 'paid') {
            showResult(h('div', { class: 'bfb-result' },
              b.test ? h('div', { class: 'bfb-test', text: 'TEST BOOKING: no real payment was made.' }) : null,
              h('h2', { text: 'You’re booked' }),
              h('p', { class: 'big', text: b.level + ' ride · ' + b.riderFirstName }),
              h('p', { class: 'big', text: b.date + ' at ' + b.time }),
              h('p', { text: 'Paid ' + b.amount + '. ' + S.cfg.location }),
              h('p', { text: 'Reference ' + b.id.slice(0, 8).toUpperCase() + '. Keep this for your records.' }),
              h('p', { text: 'Please arrive 15 minutes early and bring warm layers.' }),
              h('p', { class: 'bfb-fine', text: 'Questions? ' + S.cfg.supportEmail + ' · ' + S.cfg.supportPhone }),
              cancelNote(b)));
            return;
          }
          if (r.status === 200 && (b.status === 'held') && ++tries < 12) { setTimeout(poll, 1500); return; }
          if (r.status === 200 && b.status === 'held') {
            showResult(h('div', { class: 'bfb-result' }, h('h2', { text: 'Almost there' }), h('p', { text: 'We have not received confirmation of your payment yet. If you were charged, your booking will appear shortly and we will email you. Otherwise contact ' + S.cfg.supportEmail + '.' })));
            return;
          }
          showResult(h('div', { class: 'bfb-result' }, h('h2', { text: 'Booking not found' }), h('p', { text: 'This booking is not active (it may have expired). Please try booking again.' }),
            h('button', { type: 'button', class: 'bfb-ghost', onclick: function () { clean(); start(); } }, 'Start over')));
        }).catch(function () { if (++tries < 12) setTimeout(poll, 1500); });
      })();
    }
    function clean() { try { history.replaceState(null, '', location.pathname); } catch (e) { /* ignore */ } }

    /* ---------- start ---------- */
    function start() {
      return call('/api/config').then(function (r) {
        S.cfg = r.body;
        S.months = buildMonths(S.cfg); S.month = 0;
        var qp = new URLSearchParams(location.search);
        if (qp.get('booking') && /^[0-9a-f]{32}$/.test(qp.get('booking')) && (qp.get('status') === 'success' || qp.get('status') === 'cancelled') && !S._returned) {
          S._returned = true; return handleReturn(qp.get('status'), qp.get('booking'));
        }
        var pay = (qp.get('pay') || qp.get('payment') || '').toLowerCase();
        if (pay === 'card' || pay === 'venmo') S.paymentMethod = pay;
        return loadMonth(S.months[0]).then(function () {
          render();
          if (location.hash === '#book') {
            var target = document.getElementById('book') || root;
            if (target && target.scrollIntoView) target.scrollIntoView({ block: 'start' });
          }
        });
      }).catch(function (err) {
        if (window.console) console.error('BlackFin booking failed to start', err);
        root.replaceChildren(h('div', { class: 'bfb' }, h('div', { class: 'bfb-msg', text: 'The booking system is unavailable right now. Please call or email us to reserve.' })));
      });
    }
    root.replaceChildren(h('div', { class: 'bfb' }, h('p', { class: 'bfb-hint' }, h('span', { class: 'bfb-spin' }), 'Loading booking…')));
    window.addEventListener('resize', reportHeight);
    return start();
  }

  window.BlackfinBooking = { mount: mount };
})();
