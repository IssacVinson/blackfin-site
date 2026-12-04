(function () {
  var el = document.getElementById('bf-booking');
  if (!el || !window.BlackfinBooking) return;
  BlackfinBooking.mount(el, { api: (window.BLACKFIN_SITE || {}).bookingApi, returnUrl: location.origin + location.pathname });
})();
