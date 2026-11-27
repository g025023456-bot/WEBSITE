# -*- coding: utf-8 -*-
"""
בונה את דף "עדכוני זכויות שבועיים" של מימושים (mimushim-updates.html)
ואת התקציר "מה חדש" בדף הבית, מתוך הקובץ updates/updates.json.

הרצה (מתיקיית האתר):  python tools/build_updates.py
- לא נוגעים ידנית ב-mimushim-updates.html. עורכים את updates/updates.json ומריצים שוב.
- התפריט, הכותרת התחתונה והסקריפטים נלקחים מ-mimushim.html, כך שהדף תמיד אחיד עם שאר דפי מימושים.
- הקובץ הזה לא עולה לאתר (רשום ב-.vercelignore).
"""
import json, re, html, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'updates', 'updates.json')
HOME = os.path.join(ROOT, 'mimushim.html')
OUT = os.path.join(ROOT, 'mimushim-updates.html')
SITEMAP = os.path.join(ROOT, 'sitemap.xml')
PAGE = 'mimushim-updates.html'

CATEGORIES = ['ביטוח לאומי', 'חקיקה', 'חינוך מיוחד', 'ניידות ותו נכה', 'מיסים', 'בריאות', 'דיור', 'נגישות ושוויון']
REQUIRED = ['date', 'category', 'title', 'summary', 'who', 'action', 'source_name', 'source_url']

e = lambda s: html.escape(str(s or ''), quote=True)

def he_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime('%d.%m.%Y')

def load():
    data = json.load(open(DATA, encoding='utf8'))
    weeks = sorted(data['weeks'], key=lambda w: w['week'], reverse=True)
    problems = []
    for w in weeks:
        datetime.date.fromisoformat(w['week'])
        for i, it in enumerate(w['items']):
            for k in REQUIRED:
                if not str(it.get(k, '')).strip():
                    problems.append(f"שבוע {w['week']} פריט {i+1}: חסר השדה {k}")
            if it.get('category') not in CATEGORIES:
                problems.append(f"שבוע {w['week']} פריט {i+1}: קטגוריה לא מוכרת '{it.get('category')}'")
            if not str(it.get('source_url', '')).startswith('https://'):
                problems.append(f"שבוע {w['week']} פריט {i+1}: קישור המקור חייב להתחיל ב-https://")
            if '—' in json.dumps(it, ensure_ascii=False):
                problems.append(f"שבוע {w['week']} פריט {i+1}: יש קו מפריד ארוך (—)")
            datetime.date.fromisoformat(it['date'])
    if problems:
        print('נמצאו בעיות בקובץ העדכונים:\n' + '\n'.join(problems))
        sys.exit(1)
    return weeks

def ico(name, cls='ico'):
    return f'<svg class="{cls}"><use href="#{name}"/></svg>'

def card(it, wid, idx):
    return f'''      <article class="upd reveal" id="{wid}-{idx}" data-cat="{e(it['category'])}">
        <div class="upd-meta"><span class="upd-cat" data-c="{e(it['category'])}">{e(it['category'])}</span><time datetime="{e(it['date'])}">{he_date(it['date'])}</time></div>
        <h3>{e(it['title'])}</h3>
        <p>{e(it['summary'])}</p>
        <dl class="upd-dl"><div><dt>למי זה רלוונטי</dt><dd>{e(it['who'])}</dd></div><div><dt>מה כדאי לעשות</dt><dd>{e(it['action'])}</dd></div></dl>
        <a class="upd-src" href="{e(it['source_url'])}" target="_blank" rel="noopener">למקור: {e(it['source_name'])}{ico('i-arrow')}</a>
      </article>'''

def week_block(w, title_tag='h2'):
    wid = 'week-' + w['week']
    cards = '\n'.join(card(it, wid, i + 1) for i, it in enumerate(w['items']))
    return f'''    <section class="upd-week" id="{wid}" aria-labelledby="{wid}-t">
      <{title_tag} class="upd-week-title" id="{wid}-t"><span>עדכון שבועי</span>{he_date(w['week'])}</{title_tag}>
      <div class="upd-grid">
{cards}
      </div>
    </section>'''

def split_home(home):
    head = home[:home.index('</head>')]
    pre = home[home.index('<body>'):home.index('<main id="main">') + len('<main id="main">')]
    post = home[home.index('</main>'):]
    return head, pre, post

def make_head(head, last_week):
    title = 'עדכוני זכויות שבועיים · ביטוח לאומי, חוקים וחוזרים חדשים | מימושים'
    desc = f'מה השתנה השבוע בזכויות של אנשים עם מוגבלות: ביטוח לאומי, חקיקה, חינוך מיוחד, תו נכה ומיסים. בשפה פשוטה, עם קישור למקור. עודכן {he_date(last_week)}.'
    h = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>\n*', '', head)
    h = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', h)
    for attr in ['name="description"', 'property="og:description"', 'name="twitter:description"']:
        h = re.sub(r'(<meta ' + re.escape(attr) + r' content=")[^"]*', lambda m: m.group(1) + desc, h)
    for attr in ['property="og:title"', 'name="twitter:title"']:
        h = re.sub(r'(<meta ' + re.escape(attr) + r' content=")[^"]*', lambda m: m.group(1) + 'מה חדש בזכויות · עדכון שבועי של מימושים', h)
    return h.replace('https://ho-me.org.il/mimushim.html', f'https://ho-me.org.il/{PAGE}')

def build_page(weeks, home):
    head, pre, post = split_home(home)
    cats = [c for c in CATEGORIES if any(it['category'] == c for w in weeks for it in w['items'])]
    filters = '\n'.join(f'      <button class="filter" type="button" data-f="{e(c)}" aria-pressed="false">{e(c)}</button>' for c in cats)
    latest = week_block(weeks[0])
    older = ''
    if len(weeks) > 1:
        older = f'''
    <details class="upd-older">
      <summary>עדכונים משבועות קודמים{ico('i-down')}</summary>
{chr(10).join(week_block(w, 'h3') for w in weeks[1:])}
    </details>'''
    main = f'''
<section class="page-hero on-dark">
  <div class="blocks" aria-hidden="true"><span class="glow"></span><span class="blk b1"></span><span class="blk c b2"></span><span class="blk b3"></span><span class="blk c b4"></span></div>
  <div class="wrap">
    <nav class="crumbs" aria-label="מיקום בדף"><a href="mimushim.html">מימושים</a><span aria-hidden="true">·</span><span>עדכונים</span></nav>
    <h1>מה חדש <em>בזכויות</em></h1>
    <p>כל שבוע אנחנו עוברים על ההודעות של ביטוח לאומי, החוקים החדשים וחוזרי המשרדים, ומסכמים בשפה פשוטה מה השתנה ומה זה אומר בשבילכם. עודכן לאחרונה: {he_date(weeks[0]['week'])}.</p>
  </div>
</section>

<section class="section" id="updates">
  <div class="wrap">
    <div class="filters" role="group" aria-label="סינון לפי נושא">
      <button class="filter" type="button" data-f="all" aria-pressed="true">הכל</button>
{filters}
    </div>
{latest}{older}
    <p class="upd-empty" id="updEmpty">אין עדכונים בנושא הזה כרגע.</p>
    <p class="note">המידע כללי ואינו ייעוץ משפטי. לכל עדכון מצורף קישור למקור הרשמי, וכדאי לבדוק שם את הפרטים המלאים. רוצים לדעת מה זה אומר במקרה שלכם? דברו איתנו.</p>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="wrap">
    <div class="more-band reveal" style="margin-top:0">
      <span class="blk mb1" aria-hidden="true"></span><span class="blk mb2" aria-hidden="true"></span>
      <div>
        <h3>רוצים את זה <em>ישר למייל?</em></h3>
        <p>הניוזלטר השבועי של "הורה ומיוחד": זכות אחת, דבר אחד שאסור לפספס וטיפ אחד, כל שבוע. בחינם, ואפשר להסיר את עצמכם בכל רגע.</p>
      </div>
      <a class="btn btn-purple" href="newsletter/">להרשמה לניוזלטר{ico('i-arrow')}</a>
    </div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="wrap">
    <div class="cta-band reveal">
      <span class="blk c cb1" aria-hidden="true"></span><span class="blk cb2" aria-hidden="true"></span>
      <div><h2>מה זה אומר <em>בשבילכם?</em></h2><p>שינוי בחוק או בנוהל יכול לפתוח זכות חדשה. השאירו פרטים, ונבדוק את זה איתכם.</p></div>
      <div class="btns">
        <a class="btn btn-primary" href="#lead">השאירו פרטים</a>
        <a class="btn btn-ghost-dark" href="router.html" target="_blank" rel="noopener">{ico('i-calc')}בדיקת זכאות</a>
      </div>
    </div>
  </div>
</section>

<script>
/* סינון העדכונים לפי נושא */
(function(){{
  var btns=document.querySelectorAll('#updates .filter'), cards=document.querySelectorAll('#updates .upd'),
      weeks=document.querySelectorAll('#updates .upd-week'), older=document.querySelector('.upd-older'), empty=document.getElementById('updEmpty');
  btns.forEach(function(b){{ b.addEventListener('click',function(){{
    var f=b.dataset.f, shown=0;
    btns.forEach(function(x){{ x.setAttribute('aria-pressed', x===b?'true':'false'); }});
    cards.forEach(function(c){{ c.hidden = !(f==='all' || c.dataset.cat===f); if(!c.hidden){{ shown++; c.classList.add('visible'); }} }});
    weeks.forEach(function(w){{ w.hidden = !w.querySelector('.upd:not([hidden])'); }});
    if(older && f!=='all') older.open=true;
    empty.style.display = shown ? 'none' : 'block';
  }}); }});
}})();
</script>
'''
    return make_head(head, weeks[0]['week']) + '</head>\n' + pre + '\n' + main + '\n' + post

def build_teaser(weeks):
    items = []
    for w in weeks:
        for i, it in enumerate(w['items']):
            items.append((it, f"week-{w['week']}-{i+1}"))
    items = items[:3]
    cards = '\n'.join(f'''      <a class="teaser reveal" href="{PAGE}#{aid}">
        <div class="upd-meta"><span class="upd-cat" data-c="{e(it['category'])}">{e(it['category'])}</span><time datetime="{e(it['date'])}" style="font-size:14px;color:var(--ink-soft);font-weight:600">{he_date(it['date'])}</time></div>
        <h3>{e(it['title'])}</h3>
      </a>''' for it, aid in items)
    return f'''<!--updates-teaser:start-->
<!-- ============== מה חדש (נבנה אוטומטית מ-updates/updates.json) ============== -->
<section class="section" id="news" data-label="מה חדש בזכויות">
  <div class="wrap">
    <div class="section-head reveal">
      <span class="eyebrow">עדכון שבועי · {he_date(weeks[0]['week'])}</span>
      <h2 class="title">מה חדש <em>בזכויות</em></h2>
      <p>מה השתנה לאחרונה בביטוח לאומי, בחוקים ובחוזרי המשרדים, בשפה פשוטה.</p>
    </div>
    <div class="teaser-list">
{cards}
    </div>
    <div class="center-cta reveal"><a class="link-arrow" href="{PAGE}">לכל העדכונים{ico('i-arrow')}</a></div>
  </div>
</section>
<!--updates-teaser:end-->'''

def update_sitemap(last_week):
    if not os.path.exists(SITEMAP):
        return
    s = open(SITEMAP, encoding='utf8').read()
    entry = f'''  <url>
    <loc>https://ho-me.org.il/{PAGE}</loc>
    <lastmod>{last_week}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>
'''
    if PAGE in s:
        s = re.sub(r'(<loc>https://ho-me\.org\.il/' + re.escape(PAGE) + r'</loc>\s*<lastmod>)[^<]*', r'\g<1>' + last_week, s)
    else:
        s = s.replace('</urlset>', entry + '</urlset>')
    open(SITEMAP, 'w', encoding='utf8').write(s)

def main():
    weeks = load()
    home = open(HOME, encoding='utf8').read()
    if '<!--updates-teaser:start-->' not in home:
        print('חסר הסימון <!--updates-teaser:start--> בדף הבית'); sys.exit(1)
    home = re.sub(r'<!--updates-teaser:start-->[\s\S]*?<!--updates-teaser:end-->', lambda m: build_teaser(weeks), home)
    open(HOME, 'w', encoding='utf8').write(home)
    open(OUT, 'w', encoding='utf8').write(build_page(weeks, home))
    update_sitemap(weeks[0]['week'])
    n = sum(len(w['items']) for w in weeks)
    print(f'נבנה {PAGE}: {len(weeks)} שבועות, {n} עדכונים. השבוע האחרון: {weeks[0]["week"]}')

if __name__ == '__main__':
    main()
