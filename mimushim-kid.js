/* ============================================================
   mimushim-kid.js · "הילד מהלוגו" רץ בין הדברים בדף
   ------------------------------------------------------------
   הפס הטורקיז הקטן עם הנקודה הכתומה מהלוגו קיבל ידיים, רגליים ופנים.
   בזמן הגלילה הוא רץ וקופץ מנקודת עצירה אחת לשנייה (תמונה, כרטיסים,
   גרף, טופס), ובכל עצירה עושה משהו אחר: מנופף, מצביע, שמח.
   · דף הבית: נקודות עצירה מוגדרות ידנית (HOME_STOPS).
   · שאר דפי מימושים: נקודות עצירה אוטומטיות לפי הכרטיסים בדף.
   · נעלם במקטע "איך זה עובד" (שם יש את המסע של המשפחה), כשהתפריט
     הנייד פתוח, ואצל מי שביקש במכשיר פחות תנועה.
   ============================================================ */
(function () {
  'use strict';
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (document.querySelector('.kid-wrap')) return;

  /* נקודות עצירה בדף הבית. at: נקודה על האלמנט (tl/tr/tc = על הקצה העליון, bl/br = למטה) */
  var HOME_STOPS = [
    { sel: '.hero-photo', at: 'bl', dx: 0.12, dy: -0.06, pose: 'wave', say: 'שלום!' },
    { sel: '.aud-card', n: 0, at: 'tr', pose: 'idle' },
    { sel: '.aud-card', n: 1, at: 'tl', pose: 'point' },
    { sel: '.aud-card', n: 2, at: 'tr', pose: 'idle' },
    { sel: '.aud-card', n: 3, at: 'tl', pose: 'cheer' },
    { sel: '.more-band', at: 'tr', pose: 'point', say: 'ועוד הרבה!' },
    { sel: '.story-media img', at: 'bl', pose: 'love' },
    { sel: '.chart-card .bars', at: 'tc', game: 'bars', pose: 'cheer', say: 'כמה מגיע לכם?' },
    { sel: '#news .teaser', n: 0, at: 'tl', pose: 'read', say: 'מה חדש?' },
    { sel: '.quote', n: 1, at: 'tc', pose: 'love' },
    { sel: '.faq', at: 'tr', pose: 'think', say: 'יש שאלה?' },
    { sel: '.form-card', at: 'tl', pose: 'mail', say: 'שלחו לנו!', sent: 'קיבלנו, תודה!' }
  ];

  function autoStops() {
    var stops = [];
    var hero = document.querySelector('.page-hero h1');
    if (hero) stops.push({ el: hero, at: 'bl', pose: 'wave', say: 'שלום!' });
    var cards = [].slice.call(document.querySelectorAll('main .svc, main .ben, main .quote, main .office, main .upd, main .more-band, main .form-card'))
      .filter(function (el) { return el.offsetParent !== null; });
    var step = Math.max(1, Math.ceil(cards.length / 9));
    cards.forEach(function (el, i) {
      if (i % step === 0) stops.push({ el: el, at: stops.length % 2 ? 'tl' : 'tr', pose: ['idle', 'point', 'cheer'][stops.length % 3] });
    });
    var end = document.querySelector('main .cta-band') || document.querySelector('main .form-card');
    if (end) stops.push({ el: end, at: 'tl', pose: 'wave', say: 'דברו איתנו!' });
    return stops;
  }

  function resolve(list) {
    return list.map(function (s) {
      if (s.el) return s;
      var all = document.querySelectorAll(s.sel);
      var el = all[s.n || 0];
      return el ? Object.assign({ el: el }, s) : null;
    }).filter(Boolean);
  }

  var stops = resolve(document.querySelector('.hero') ? HOME_STOPS : autoStops());
  if (stops.length < 2) return;

  var KID = '<svg class="kid" viewBox="-34 -86 68 92" aria-hidden="true" focusable="false">'
    + '<ellipse class="k-shadow" cx="0" cy="2" rx="15" ry="4"/>'
    + '<g class="k-body">'
    + '<line class="k-leg k-leg-b" x1="-3" y1="-24" x2="-3" y2="-3"/>'
    + '<line class="k-arm k-arm-b" x1="-1" y1="-45" x2="-1" y2="-29"/>'
    + '<rect class="k-torso" x="-10" y="-53" width="20" height="33" rx="10"/>'
    + '<line class="k-leg k-leg-f" x1="3" y1="-24" x2="3" y2="-3"/>'
    + '<g class="k-arm-f"><line class="k-arm" x1="1" y1="-45" x2="1" y2="-29"/>'
    + '<g class="k-env"><rect x="-6" y="-32" width="15" height="11" rx="2"/><path d="M-6 -32 l7.5 6 l7.5 -6"/></g>'
    + '<g class="k-paper"><rect x="-6" y="-35" width="14" height="17" rx="2"/><path d="M-3 -30h8M-3 -26h8M-3 -22h5"/></g></g>'
    + '<g class="k-head"><circle class="k-face" cx="0" cy="-65" r="12"/>'
    + '<ellipse class="k-eye" cx="1.5" cy="-67" rx="1.7" ry="2.1"/><ellipse class="k-eye" cx="6.5" cy="-67" rx="1.7" ry="2.1"/>'
    + '<path class="k-smile" d="M1 -61.5 q3 3 6.5 0"/><circle class="k-cheek" cx="9" cy="-62" r="1.8"/></g>'
    + '<path class="k-heart" d="M2 -84 c-3 -4 -9 -2 -9 3 c0 4 5 7 9 10 c4 -3 9 -6 9 -10 c0 -5 -6 -7 -9 -3z"/>'
    + '</g></svg>';

  var wrap = document.createElement('div');
  wrap.className = 'kid-wrap';
  wrap.setAttribute('aria-hidden', 'true');
  wrap.innerHTML = '<div class="kid-say"></div><div class="kid-flip">' + KID + '</div>';
  document.body.appendChild(wrap);
  var svg = wrap.querySelector('.kid'), flip = wrap.querySelector('.kid-flip'), bubble = wrap.querySelector('.kid-say');
  var journey = document.querySelector('.how');

  var cur = null, lastScroll = 0, raf = 0, facing = 1, lastPose = '';
  /* ?kidtest: מצב בדיקה שעובד גם כשהדף ברקע (דפדפן מוסתר עוצר requestAnimationFrame) */
  var nextFrame = /[?&]kidtest/.test(location.search) ? function (cb) { return setTimeout(cb, 16); } : window.requestAnimationFrame.bind(window);

  var game = { stop: null, phase: 0, timer: 0 }, formSent = false;

  function gameTick(s) {
    clearTimeout(game.timer);
    game.timer = setTimeout(function () {
      if (game.stop !== s) return;
      var n = s.el.querySelectorAll('i').length;
      if (game.phase < n - 1) { game.phase++; kick(); gameTick(s); }
    }, 750);
  }

  function pointOf(s) {
    var el = s.el;
    if (s.game === 'bars') {
      var bars = el.querySelectorAll('i');
      el = bars[game.stop === s ? game.phase : 0] || el;
    }
    var r = el.getBoundingClientRect();
    var mx = 26, x, y;
    switch (s.at) {
      case 'tl': x = r.left + mx; y = r.top; break;
      case 'tr': x = r.right - mx; y = r.top; break;
      case 'tc': x = r.left + r.width / 2; y = r.top; break;
      case 'bl': x = r.left + mx; y = r.bottom; break;
      case 'br': x = r.right - mx; y = r.bottom; break;
      default: x = r.left + r.width / 2; y = r.top;
    }
    if (s.dx) x += r.width * s.dx;
    if (s.dy) y += r.height * s.dy;
    return { x: x, y: y + window.scrollY };
  }

  function setPose(p) {
    if (p === lastPose) return;
    svg.classList.remove('run', 'idle', 'wave', 'cheer', 'point', 'love', 'read', 'think', 'mail');
    svg.classList.add(p);
    lastPose = p;
  }

  function frame() {
    raf = 0;
    var vh = window.innerHeight, vw = document.documentElement.clientWidth;
    var focus = window.scrollY + vh * 0.55;
    var pts = stops.map(pointOf);
    var i = 0;
    while (i < pts.length - 1 && pts[i + 1].y <= focus) i++;
    var a = pts[i], b = pts[Math.min(i + 1, pts.length - 1)];
    var t = (b.y === a.y) ? 0 : Math.max(0, Math.min(1, (focus - a.y) / (b.y - a.y)));
    if (focus < pts[0].y) t = 0;
    /* תנועה רכה: עומד בעצירה, ורק באמצע המעבר רץ וקופץ */
    var e = t < 0.2 ? 0 : t > 0.8 ? 1 : (t - 0.2) / 0.6;
    e = e * e * (3 - 2 * e);
    var tx = a.x + (b.x - a.x) * e;
    var ty = a.y + (b.y - a.y) * e - Math.sin(Math.PI * e) * Math.min(90, Math.abs(b.x - a.x) * 0.3 + 30);
    var sy = ty - window.scrollY;

    if (!cur) cur = { x: tx, y: sy };
    var dx = tx - cur.x, dy = sy - cur.y;
    cur.x += dx * 0.22; cur.y += dy * 0.22;
    var w = wrap.offsetWidth || 60;
    var x = Math.max(w / 2 + 6, Math.min(vw - w / 2 - 6, cur.x));
    wrap.style.transform = 'translate3d(' + (x - w / 2).toFixed(1) + 'px,' + (cur.y - wrap.offsetHeight).toFixed(1) + 'px,0)';

    var moving = Math.abs(dx) > 1.2 || (e > 0.02 && e < 0.98);
    if (Math.abs(dx) > 0.8) facing = dx < 0 ? -1 : 1;
    flip.style.transform = 'scaleX(' + facing + ')';
    var stop = t < 0.5 ? stops[i] : stops[Math.min(i + 1, stops.length - 1)];
    var atStop = t < 0.2 || t > 0.8;
    if (stop.game && atStop) {
      if (game.stop !== stop) { game.stop = stop; game.phase = 0; gameTick(stop); }
    } else if (game.stop && (!atStop || game.stop !== stop)) { game.stop = null; game.phase = 0; clearTimeout(game.timer); }
    var gameDone = !stop.game || game.phase >= stop.el.querySelectorAll('i').length - 1;
    var pose = stop.pose || 'idle', sayText = stop.say || '';
    if (stop.sent && formSent) { pose = 'cheer'; sayText = stop.sent; }
    setPose(moving ? 'run' : (gameDone ? pose : 'idle'));
    var say = !moving && gameDone && sayText ? sayText : '';
    if (bubble.textContent !== say) bubble.textContent = say;
    wrap.classList.toggle('say-on', !!say);

    var inJourney = false;
    if (journey) {
      var jr = journey.getBoundingClientRect();
      inJourney = jr.top < vh * 0.55 && jr.bottom > vh * 0.45;
    }
    wrap.classList.toggle('kid-hide', inJourney || document.body.classList.contains('menu-open'));

    if (Math.abs(dx) > 0.3 || Math.abs(dy) > 0.3 || performance.now() - lastScroll < 250) raf = nextFrame(frame);
  }

  function kick() { lastScroll = performance.now(); if (!raf) raf = nextFrame(frame); }

  /* אחרי שליחת הטופס הילד שמח ואומר תודה */
  var rf = document.getElementById('rightsForm');
  if (rf) rf.addEventListener('submit', function () {
    setTimeout(function () {
      var ok = document.getElementById('formOk');
      if (ok && getComputedStyle(ok).display !== 'none') { formSent = true; lastPose = ''; kick(); }
    }, 60);
  });
  window.addEventListener('scroll', kick, { passive: true });
  window.addEventListener('resize', kick);
  window.addEventListener('load', kick);
  kick();
  setTimeout(kick, 1200);
})();
