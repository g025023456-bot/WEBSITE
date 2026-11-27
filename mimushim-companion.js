/* ============================================================
   mimushim-companion.js · בן הלוויה של דפי מימושים
   ------------------------------------------------------------
   שלושת הפסים מהלוגו (משפחה) הולכים לאורך כל הדף לפי הגלילה.
   · מחשב רחב: מסלול אנכי בצד, עם נקודה לכל מקטע. לחיצה על נקודה קופצת למקטע.
   · טלפון וטאבלט: פס קטן בתחתית המסך, בין הוואטסאפ לנגישות.
   · נעלם במקטע "איך זה עובד" (שם יש את המסע הגדול) וכשהתפריט הנייד פתוח.
   · שמות המקטעים נלקחים מהתווית (eyebrow) של כל מקטע.
   ============================================================ */
(function () {
  'use strict';
  var main = document.querySelector('main');
  if (!main || document.querySelector('.cmp')) return;

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var sections = [].slice.call(main.querySelectorAll(':scope > section')).filter(function (s) { return s.offsetHeight > 160; });
  if (sections.length < 3) return;

  function labelOf(s) {
    if (s.dataset.label) return s.dataset.label;
    if (s.classList.contains('hero') || s.classList.contains('page-hero')) return 'פתיחה';
    var el = s.querySelector('.eyebrow') || s.querySelector('h2, h1, h3');
    var t = el ? el.textContent.replace(/\s+/g, ' ').trim() : '';
    t = t.split('·')[0].trim();
    return t.length > 28 ? t.slice(0, 26) + '…' : t;
  }

  var FAMILY = '<svg viewBox="-32 -78 64 82" aria-hidden="true" focusable="false">'
    + '<ellipse cx="0" cy="2" rx="26" ry="5" fill="#24163A" opacity=".16"/>'
    + '<g class="cmp-fig"><rect x="-27" y="-34" width="14" height="32" rx="7" fill="#1CA6A6"/><circle cx="-20" cy="-43" r="7" fill="#EA6A4C"/></g>'
    + '<g class="cmp-fig"><rect x="-7" y="-46" width="14" height="44" rx="7" fill="#9B7DB9"/><circle cx="0" cy="-55" r="7" fill="#9B7DB9"/></g>'
    + '<g class="cmp-fig"><rect x="13" y="-58" width="14" height="56" rx="7" fill="#562E8C"/><circle cx="20" cy="-67" r="7" fill="#562E8C"/></g>'
    + '</svg>';

  var root = document.createElement('nav');
  root.className = 'cmp';
  root.setAttribute('aria-label', 'התקדמות בדף');
  var html = '<div class="cmp-track"><div class="cmp-fill"></div></div>';
  sections.forEach(function (s, i) {
    html += '<button type="button" class="cmp-dot" data-i="' + i + '" aria-label="מעבר אל: ' + labelOf(s).replace(/"/g, '') + '"><span class="cmp-tip">' + labelOf(s) + '</span></button>';
  });
  html += '<div class="cmp-fam">' + FAMILY + '</div>';
  root.innerHTML = html;
  document.body.appendChild(root);

  var dots = [].slice.call(root.querySelectorAll('.cmp-dot'));
  var marks = [];
  var ticking = false, walkT;

  function docRange() { return Math.max(1, document.documentElement.scrollHeight - window.innerHeight); }

  function layout() {
    var range = docRange(), vh = window.innerHeight;
    marks = sections.map(function (s, i) {
      if (i === 0) return 0;
      var top = s.getBoundingClientRect().top + window.scrollY;
      return Math.max(0, Math.min(1, (top - vh * 0.35) / range));
    });
    dots.forEach(function (d, i) { d.style.setProperty('--at', marks[i]); });
    update();
  }

  function update() {
    ticking = false;
    var p = Math.max(0, Math.min(1, window.scrollY / docRange()));
    root.style.setProperty('--p', p.toFixed(4));
    var idx = 0;
    marks.forEach(function (m, i) { if (p >= m - 0.002) idx = i; });
    dots.forEach(function (d, i) {
      d.classList.toggle('on', i <= idx);
      if (i === idx) d.setAttribute('aria-current', 'step'); else d.removeAttribute('aria-current');
    });
    root.classList.toggle('arrived', p > 0.985);
    if (!reduce) {
      root.classList.add('walking');
      clearTimeout(walkT);
      walkT = setTimeout(function () { root.classList.remove('walking'); }, 220);
    }
  }

  function req() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }

  dots.forEach(function (d, i) {
    d.addEventListener('click', function () {
      var s = sections[i];
      var y = s.getBoundingClientRect().top + window.scrollY - (i === 0 ? 0 : 90);
      window.scrollTo({ top: Math.max(0, y), behavior: reduce ? 'auto' : 'smooth' });
    });
  });

  /* במקטע המסע הגדול בן הלוויה מפנה את הבמה */
  var journey = document.querySelector('.jr-stage');
  if (journey && 'IntersectionObserver' in window) {
    var box = journey.closest('.how') || journey;
    new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { root.classList.toggle('cmp-hide', e.isIntersecting); });
    }, { rootMargin: '-25% 0px -25% 0px' }).observe(box);
  }

  window.addEventListener('scroll', req, { passive: true });
  window.addEventListener('resize', layout);
  window.addEventListener('load', layout);
  layout();
  setTimeout(layout, 1200); /* אחרי שתמונות ופונטים נטענו */
})();
