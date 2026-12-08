/* Hero visual: gentle float (CSS) + pointer / touch tilt + tap feedback. Only the hero image and its two chips respond. */
(function () {
  'use strict';
  var stage = document.querySelector('[data-hero-stage]');
  var tilt = stage && stage.querySelector('[data-hero-tilt]');
  if (!tilt) { return; }
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var chips = stage.querySelectorAll('[data-depth]');
  var MAX = 9, raf = 0, last = null;

  function frame() {
    raf = 0;
    if (!last) { return; }
    var r = tilt.getBoundingClientRect();
    var px = (last.x - r.left) / r.width, py = (last.y - r.top) / r.height;
    var cx = Math.max(-0.6, Math.min(1.6, px)) - 0.5, cy = Math.max(-0.6, Math.min(1.6, py)) - 0.5;
    tilt.style.transform = 'rotateY(' + (cx * MAX * 2).toFixed(2) + 'deg) rotateX(' + (-cy * MAX * 2).toFixed(2) + 'deg) scale(1.02)';
    tilt.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
    tilt.style.setProperty('--my', (py * 100).toFixed(1) + '%');
    chips.forEach(function (c) {
      var d = parseFloat(c.getAttribute('data-depth')) || 1;
      c.style.transform = 'translate3d(' + (cx * 26 * d).toFixed(1) + 'px,' + (cy * 20 * d).toFixed(1) + 'px,0)';
    });
  }
  function move(e) { last = { x: e.clientX, y: e.clientY }; tilt.classList.add('is-active'); if (!raf) { raf = requestAnimationFrame(frame); } }
  function reset() {
    last = null; tilt.classList.remove('is-active'); tilt.style.transform = '';
    chips.forEach(function (c) { c.style.transform = ''; });
  }
  function ripple(e) {
    var r = tilt.getBoundingClientRect(), s = document.createElement('span');
    s.className = 'hero-ripple';
    s.style.left = ((e.clientX || r.left + r.width / 2) - r.left) + 'px';
    s.style.top = ((e.clientY || r.top + r.height / 2) - r.top) + 'px';
    tilt.querySelector('.hero-float').appendChild(s);
    setTimeout(function () { s.remove(); }, 850);
    tilt.classList.remove('is-pop'); void tilt.offsetWidth; tilt.classList.add('is-pop');
    if (navigator.vibrate) { try { navigator.vibrate(8); } catch (x) { /* optional */ } }
  }
  if (!reduce) {
    tilt.addEventListener('pointerenter', move);
    tilt.addEventListener('pointermove', move);
    tilt.addEventListener('pointerleave', reset);
    tilt.addEventListener('pointerup', function (e) { if (e.pointerType !== 'mouse') { setTimeout(reset, 450); } });
    tilt.addEventListener('pointercancel', reset);
    tilt.addEventListener('blur', reset);
  }
  tilt.addEventListener('click', function (e) { if (!reduce) { ripple(e); } });
  tilt.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (!reduce) { ripple({}); } } });
})();
