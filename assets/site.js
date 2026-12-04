(function () {
  'use strict';
  var cfg = window.BLACKFIN_SITE || {};
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* reveal on scroll */
  var items = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));
  function show(el, delay) { el.style.setProperty('--rd', (delay || 0) + 'ms'); el.classList.add('in'); }
  if (!('IntersectionObserver' in window) || reduce) { items.forEach(function (el) { show(el, 0); }); }
  else {
    var hero = document.querySelector('main > section');
    var heroItems = hero ? items.filter(function (el) { return hero.contains(el); }) : [];
    heroItems.forEach(function (el, i) { setTimeout(function () { show(el, 0); }, 150 + i * 120); });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var siblings = e.target.parentElement ? Array.prototype.indexOf.call(e.target.parentElement.children, e.target) : 0;
        show(e.target, Math.min(siblings, 4) * 80); io.unobserve(e.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -5% 0px' });
    items.forEach(function (el) { if (heroItems.indexOf(el) === -1) io.observe(el); });
    // safety: never leave content hidden
    setTimeout(function () { items.forEach(function (el) { if (!el.classList.contains('in') && el.getBoundingClientRect().top < innerHeight) show(el, 0); }); }, 2500);
  }

  /* header: transparent at top, solid after 40px (same as live) */
  var header = document.querySelector('header');
  function onScroll() {
    var s = window.scrollY > 40;
    ['bg-background/95', 'backdrop-blur-md', 'border-b', 'border-border'].forEach(function (c) { header.classList.toggle(c, s); });
    header.classList.toggle('bg-transparent', !s);
  }
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

  /* mobile menu */
  var toggle = document.querySelector('[data-menu-toggle]'), menu = document.querySelector('[data-mobile-menu]');
  if (toggle && menu) {
    toggle.addEventListener('click', function () {
      var open = menu.hasAttribute('hidden');
      if (open) menu.removeAttribute('hidden'); else menu.setAttribute('hidden', '');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.querySelector('[data-icon-open]').toggleAttribute('hidden', open);
      toggle.querySelector('[data-icon-close]').toggleAttribute('hidden', !open);
    });
  }

  /* countdown to opening day (same target as live) */
  var cd = {}; document.querySelectorAll('[data-countdown]').forEach(function (el) { cd[el.getAttribute('data-countdown')] = el; });
  if (cd.days) {
    var target = new Date(cfg.countdownTarget || '2027-05-01T00:00:00').getTime();
    var p2 = function (n) { return (n < 10 ? '0' : '') + n; };
    (function tick() {
      var d = Math.max(0, target - Date.now()), s = Math.floor(d / 1000);
      cd.days.textContent = p2(Math.floor(s / 86400)); cd.hours.textContent = p2(Math.floor(s % 86400 / 3600));
      cd.minutes.textContent = p2(Math.floor(s % 3600 / 60)); cd.seconds.textContent = p2(s % 60);
      setTimeout(tick, 1000);
    })();
  }

  /* cookie banner (preview has no analytics; remembers the choice like live) */
  var cb = document.getElementById('cookie-banner');
  try {
    if (cb && !localStorage.getItem('c2_analytics_consent')) cb.removeAttribute('hidden');
    if (cb) cb.addEventListener('click', function (e) {
      var b = e.target.closest('[data-cookie]'); if (!b) return;
      localStorage.setItem('c2_analytics_consent', b.getAttribute('data-cookie')); cb.setAttribute('hidden', '');
    });
  } catch (e) { /* storage blocked */ }

  /* autoplay kick for the hero video */
  document.querySelectorAll('video').forEach(function (v) { v.muted = true; var p = v.play(); if (p && p.catch) p.catch(function () {}); });
})();
