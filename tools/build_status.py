# -*- coding: utf-8 -*-
"""
בונה את דף "הסטטוס שלנו" של מימושים (mimushim-status.html)
ואת הקטע "זכויות בדקה" בדף הבית, מתוך הסרטונים שכבר עלו לסטטוס בוואטסאפ.

הרצה (מתיקיית האתר):  python tools/build_status.py
  --dry      רק מראה מה נמצא, בלי להכין קבצים ובלי לכתוב דפים
  --pages    רק בונה מחדש את הדפים, אחרי שינוי עיצוב. לא קורא את תיקיית הסרטונים
  --videos   נתיב אחר לתיקייה "סרטונים לעצלנים"

מה הכלי עושה, לפי הסדר:
1. קורא את לוח ההעלאה בתיקייה "חומר להעלאה לסטטוס" (כל החודשים, כולל "כבר עלה").
   מכל שם קובץ הוא לוקח את התאריך והשעה (למשל "שלישי 15.12 - שעה 20.00").
2. סרטון נכנס לאתר רק אחרי שעלה לסטטוס: כשהשעה שלו כבר עברה (שעון ישראל),
   או כשהוא נמצא בתיקייה "כבר עלה".
3. את המקור של כל סרטון הוא מוצא ב"הסרטונים שלי" (לפי גודל הקובץ, מספר הפרק או השם),
   ומשם לוקח את הקאבר ואת הטקסט לפוסט. הווידאו עצמו נלקח מהקובץ שבלוח, כי זה מה שעלה בפועל.
4. מכין גרסה קלה לאתר (status/v/<id>.mp4) ותמונה קטנה (status/c/<id>.webp),
   רק למה שעוד אין. ffmpeg רץ על ליבה אחת ובעדיפות נמוכה, כדי לא להעמיס על המחשב.
5. שומר הכל ב-status/status.json. הקובץ הזה מצטבר: סרטון שנכנס פעם נשאר לתמיד,
   גם אם הקובץ נמחק או הועבר מהתיקייה במחשב.
   היוצא מן הכלל היחיד: סרטון שיהודה ביקש להוריד. הוא רשום ב-tools/status_removed.json,
   וכל עוד הוא שם הוא יורד מהאתר ומהתור ולא חוזר, גם כשהקובץ שלו עדיין בלוח.
6. בונה מחדש את mimushim-status.html, את הקטע בדף הבית ואת מפת האתר.

הכנה מראש (מ-15.12.2026, בקשת יהודה: "בשעה 11:30 בלילה המחשב לא הולך להיות דלוק"):
סרטון שמתוזמן ל-7 הימים הקרובים ועוד לא עלה מוכן כבר עכשיו, לתוך status/queue
(הווידאו, הקאבר, תמונת השיתוף, והפרטים ב-status/queue/queue.json עם שעת הפרסום, publishAt).
התיקייה הזו לא עולה לאתר (.vercelignore). בשעת הסטטוס הענן של GitHub מריץ
  python tools/build_status.py --publish-due
שמעביר מהתור לאתר רק את מה שהגיע זמנו, ובונה מחדש את הדפים. בלי ffmpeg ובלי גישה למחשב.
ההגדרה: .github/workflows/status-publish.yml.

לא נוגעים ידנית ב-mimushim-status.html. התפריט, הכותרת התחתונה והסקריפטים נלקחים מ-mimushim.html.
הכלי רק קורא מתיקיית הסרטונים. הוא לא משנה, לא מעביר ולא מוחק שם כלום.
"""
import json, re, html, os, sys, datetime, subprocess, difflib, argparse
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'status', 'status.json')
REMOVED = os.path.join(ROOT, 'tools', 'status_removed.json')   # סרטונים שיהודה ביקש להוריד מהאתר, ולא חוזרים
VDIR = os.path.join(ROOT, 'status', 'v')
CDIR = os.path.join(ROOT, 'status', 'c')
HOME = os.path.join(ROOT, 'mimushim.html')
OUT = os.path.join(ROOT, 'mimushim-status.html')
SITEMAP = os.path.join(ROOT, 'sitemap.xml')
PAGE = 'mimushim-status.html'
VIDEOS_DEFAULT = r'C:\Users\a0527\Desktop\סרטונים לעצלנים'
TZ = ZoneInfo('Asia/Jerusalem')
# כמה סרטוני זכויות מוצגים לפני הכפתור "לכל הסרטונים": 4 בטלפון, 6 בטאבלט, 5 במחשב (.st-fold ב-mimushim.css)
HOME_COUNT = 4           # כמה סרטונים מופיעים בדף הבית

DISCLAIMER = 'המידע בסרטונים כללי ואינו מהווה ייעוץ משפטי. הזכאות נקבעת על ידי המוסד לביטוח לאומי. המידע נכון למועד שבו הסרטון עלה לסטטוס.'
SKI_QUOTE = 'זו רק חוויה אישית שאני משתף מהחיים שלי, בלי אחריות.'
SITE = 'https://www.ho-me.org.il'
NL_DATA = os.path.join(ROOT, 'newsletter', 'newsletter-data.js')
NL_SHOW = 4              # כמה גיליונות של הניוזלטר מוצגים לפני הכפתור "לגיליונות הקודמים"
OGDIR = os.path.join(ROOT, 'status', 'og')
STDIR = os.path.join(ROOT, 'status')
QDIR = os.path.join(ROOT, 'status', 'queue')       # מוכן מראש, מחכה לשעת הסטטוס (לא עולה לאתר)
QDATA = os.path.join(QDIR, 'queue.json')
HORIZON_DAYS = 7         # כמה ימים קדימה מכינים מראש, כדי שהפרסום ירוץ גם כשהמחשב כבוי
# הקשר בין הסקי לזכויות: משפט קבוע, ומשפט מיוחד כשמילה מסוימת מופיעה בשם הפרק
SKI_BRIDGE = 'על השלג, כמו מול ביטוח לאומי: מתחילים מהמסלול הקל, ולא מוותרים אחרי הנפילה הראשונה.'
SKI_BRIDGES = [
    (('נפיל', 'נופל', 'קמים'), 'קיבלתם דחייה מביטוח לאומי? כמו בסקי, קמים וממשיכים: מגישים ערר.'),
    (('ציוד',), 'גם לוועדה רפואית מגיעים עם ציוד: מסמכים רפואיים מסודרים, מוכנים מראש.'),
    (('מפה', 'צבעים'), 'גם לזכויות יש מפה. כדאי לדעת באיזה מסלול אתם נמצאים, ומה עוד פתוח בפניכם.'),
    (('בזול',), 'לגלוש בזול זה חכם. לוותר על מה שמגיע לכם, פחות.'),
    (('משתנה',), 'השלג משתנה, וגם הזכויות מתעדכנות. שווה לבדוק מדי פעם מה חדש.'),
]

e = lambda s: html.escape(str(s or ''), quote=True)


# ---------------------------------------------------------------- עזרים
def he_date(iso):
    return datetime.date.fromisoformat(iso).strftime('%d.%m.%Y') if iso else ''


def mmss(sec):
    sec = int(round(sec or 0))
    return f'{sec // 60}:{sec % 60:02d}'


def ico(name, cls='ico'):
    return f'<svg class="{cls}"><use href="#{name}"/></svg>'


DL_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14"/></svg>'
SEND_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 3.5 3.5 10.6l6.8 2.7 2.7 6.8 7.5-16.6zM10.3 13.3l4.4-4.4"/></svg>'
SKI_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m8 3 4 8 5-5 5 15H2L8 3z"/><path d="M4.14 15.08c2.62-1.57 5.24-1.43 7.86.42 2.74 1.94 5.49 2 8.23.19"/></svg>'
HANDS_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2"/><path d="M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3"/><path d="M3 4h8"/></svg>'
LINK_SVG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.2 13.8a4 4 0 0 0 5.6 0l3-3a4 4 0 0 0-5.6-5.6l-1.1 1.1M13.8 10.2a4 4 0 0 0-5.6 0l-3 3a4 4 0 0 0 5.6 5.6l1.1-1.1"/></svg>'

# הניוזלטר בתוך דף הסטטוס: רשימת הגיליונות, קורא גיליון בחלון, שיתוף והרשמה.
# הכתובות הישנות (/newsletter, /newsletter/latest, /newsletter/<תאריך>) מגיעות לכאן עם ?nl= בהפניה מ-vercel.json.
# הקורא מציג את קובץ הגיליון עצמו בתוך iframe עם ?embed=1, שלא מופנה.
NL_JS = r'''
/* הניוזלטר בתוך הדף: כל הגיליונות, קורא גיליון בחלון, שיתוף והרשמה.
   הרשימה נטענת מ-newsletter/newsletter-data.js, שהארגונית מעדכנת כשגיליון מתפרסם. */
(function(){
  var SITE='__SITE__', SHOW=__SHOW__;
  var LOCAL=/^(localhost|127\.0\.0\.1)$/.test(location.hostname); /* בבדיקה במחשב אין כתובות בלי .html */
  var nl=window.NEWSLETTER_ISSUES||[], byDate={}, box=document.getElementById('nlList');
  var moreWrap=document.getElementById('nlMoreWrap'), moreBtn=document.getElementById('nlMoreBtn');
  nl.forEach(function(it){ byDate[it.date]=it; });
  function fmt(d){ var p=String(d||'').split('-'); return p.length===3?(p[2]+'.'+p[1]+'.'+p[0]):''; }
  function nlCard(it,i){
    var a=document.createElement('a'); a.className='teaser st-nl-card'+(i===0?' st-nl-latest':'');
    a.href='#nl-'+it.date; a.setAttribute('data-nl',it.date); if(i>=SHOW) a.hidden=true;
    if(i===0){ var b=document.createElement('span'); b.className='st-nl-badge'; b.textContent='הגיליון האחרון'; a.appendChild(b); }
    var m=document.createElement('span'); m.className='st-nl-meta'; m.textContent='גיליון '+it.n+' · '+fmt(it.date); a.appendChild(m);
    var h=document.createElement('h3'); h.textContent=it.title; a.appendChild(h);
    if(it.sub){ var p=document.createElement('p'); p.className='st-nl-sub'; p.textContent=it.sub; a.appendChild(p); }
    var g=document.createElement('span'); g.className='st-nl-go'; g.innerHTML='לקריאת הגיליון<svg class="ico"><use href="#i-arrow"/></svg>'; a.appendChild(g);
    return a;
  }
  /* הרשימה נבנתה בזמן הבנייה. בונים אותה שוב מהקובץ העדכני, למקרה שבינתיים התפרסם גיליון חדש */
  if(box && nl.length){
    box.innerHTML=''; nl.forEach(function(it,i){ box.appendChild(nlCard(it,i)); });
    if(moreWrap) moreWrap.hidden = nl.length<=SHOW;
  }
  if(moreBtn) moreBtn.addEventListener('click',function(){
    var first=null;
    [].forEach.call(box.querySelectorAll('[data-nl][hidden]'),function(c){ c.hidden=false; if(!first) first=c; });
    moreWrap.hidden=true; moreBtn.setAttribute('aria-expanded','true');
    if(first) first.focus();
  });

  /* קורא הגיליון: הגיליון עצמו נפתח בחלון בתוך הדף, בלי לצאת מאתר מימושים */
  var modal=document.getElementById('nlModal'), body=document.getElementById('nlrBody'), kicker=document.getElementById('nlrKicker'),
      title=document.getElementById('nlrTitle'), closeBtn=document.getElementById('nlrClose'), share=document.getElementById('nlrShare'),
      copyBtn=document.getElementById('nlrCopy'), lead=document.getElementById('nlrLead');
  if(!modal) return;
  var cur=null, opener=null, pushed=false, frame=null;
  function link(it){ return SITE+'/newsletter/'+it.date; }
  function setLabel(b,t){ var s=b.querySelector('span'); if(s) s.textContent=t; }
  function track(name,extra){ if(window.gtag&&cur){ var o={issue:cur.date}; for(var k in extra) o[k]=extra[k]; gtag('event',name,o); } }
  function fit(){
    if(!frame) return;
    try{ var d=frame.contentDocument; if(d&&d.body) frame.style.height=Math.max(d.body.scrollHeight,240)+'px'; }catch(err){}
  }
  function prep(fr){
    var d; try{ d=fr.contentDocument; }catch(err){ return; }
    if(!d||!d.body||fr!==frame) return;
    var st=d.createElement('style');
    st.textContent='.backbar,.a11y-fab,.a11y-panel{display:none!important}html,body{overflow:hidden!important}';
    (d.head||d.body).appendChild(st);
    [].forEach.call(d.querySelectorAll('a[href]'),function(a){
      var h=a.getAttribute('href')||'';
      if(/^(mailto|tel):/i.test(h)) return;
      var m=h.match(/\/newsletter\/(\d{4}-\d{2}-\d{2}|latest)/), to=m&&(m[1]==='latest'?(nl[0]&&nl[0].date):m[1]);
      if(to && byDate[to]){ a.addEventListener('click',function(ev){ ev.preventDefault(); show(to,false,null); }); return; }
      if(/(^|\/)newsletter\/?(index(\.html)?)?([?#].*)?$/.test(h)){
        a.addEventListener('click',function(ev){ ev.preventDefault(); close(); setTimeout(function(){ if(window.stTab) stTab('newsletter',{hash:true}); },80); });
        return;
      }
      var same=/^\/(?!\/)/.test(h) || /^https?:\/\/(www\.)?ho-me\.org\.il/i.test(h);
      a.target = same ? '_top' : '_blank'; if(!same) a.rel='noopener';
    });
    d.addEventListener('keydown',function(ev){ if(ev.key==='Escape') close(); });
    fit(); setTimeout(fit,300); setTimeout(fit,1200);
    try{ var RO=fr.contentWindow.ResizeObserver; if(RO) new RO(fit).observe(d.body); }catch(err){}
    [].forEach.call(d.images,function(img){ if(!img.complete) img.addEventListener('load',fit); });
  }
  function load(it){
    if(frame) frame.remove();
    var fr=frame=document.createElement('iframe');
    fr.title='גיליון '+it.n+' של הניוזלטר: '+it.title;
    fr.addEventListener('load',function(){ prep(fr); });
    fr.src='newsletter/'+it.date+(LOCAL?'.html':'')+'?embed=1';
    body.appendChild(fr); body.scrollTop=0;
  }
  function show(date,push,from){
    var it=byDate[date]; if(!it) return false;
    if(window.stTab) stTab('newsletter');
    var wasOpen=!modal.hidden;
    cur=it; if(!wasOpen) opener=from||null;
    kicker.textContent='הניוזלטר · גיליון '+it.n+' · '+fmt(it.date);
    title.textContent=it.title;
    share.href='https://api.whatsapp.com/send?text='+encodeURIComponent(it.title+'\nהניוזלטר השבועי על זכויות מביטוח לאומי. לקריאה:\n'+link(it));
    setLabel(copyBtn,'העתקת קישור');
    load(it);
    if(wasOpen){ history.replaceState(pushed?{nl:date}:null,'','#nl-'+date); }
    else {
      modal.hidden=false; document.body.classList.add('st-open');
      if(push){ history.pushState({nl:date},'','#nl-'+date); pushed=true; } else { pushed=false; }
    }
    closeBtn.focus();
    track('newsletter_issue_open',{});
    return true;
  }
  function shut(){
    if(modal.hidden) return;
    modal.hidden=true; document.body.classList.remove('st-open');
    if(frame){ frame.remove(); frame=null; }
    if(opener && document.contains(opener) && !opener.hidden) opener.focus();
    cur=null;
  }
  function close(){
    if(pushed){ pushed=false; history.back(); }
    else { shut(); if(location.hash) history.replaceState(null,'',location.pathname+location.search); }
  }
  window.addEventListener('popstate',function(){ if(!modal.hidden && !(history.state&&history.state.nl)) shut(); });
  document.addEventListener('click',function(ev){
    var a=ev.target.closest?ev.target.closest('[data-nl]'):null;
    if(a && !modal.contains(a) && show(a.getAttribute('data-nl'),true,a)) ev.preventDefault();
  });
  closeBtn.addEventListener('click',close);
  modal.addEventListener('click',function(ev){ if(ev.target===modal) close(); });
  lead.addEventListener('click',function(){ track('newsletter_issue_lead',{}); close(); });
  share.addEventListener('click',function(){ track('newsletter_issue_share',{method:'whatsapp'}); });
  copyBtn.addEventListener('click',function(){
    var it=cur; if(!it) return; var url=link(it);
    function done(){ setLabel(copyBtn,'הקישור הועתק'); track('newsletter_issue_share',{method:'copy'}); setTimeout(function(){ setLabel(copyBtn,'העתקת קישור'); },2500); }
    function old(){
      var ta=document.createElement('textarea'); ta.value=url; ta.setAttribute('readonly',''); ta.style.position='fixed'; ta.style.opacity='0';
      document.body.appendChild(ta); ta.select(); var ok=false; try{ ok=document.execCommand('copy'); }catch(err){} ta.remove();
      if(ok) done(); else { try{ window.prompt('העתיקו את הקישור:',url); }catch(err){} }
    }
    if(navigator.clipboard&&navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done,old); else old();
  });
  document.addEventListener('keydown',function(ev){
    if(modal.hidden) return;
    if(ev.key==='Escape'){ close(); }
    if(ev.key==='Tab'){
      var f=[closeBtn,frame,share,copyBtn,lead].filter(function(x){ return x && x.offsetParent!==null; });
      var a=f[0], z=f[f.length-1];
      if(ev.shiftKey && document.activeElement===a){ ev.preventDefault(); z.focus(); }
      else if(!ev.shiftKey && document.activeElement===z){ ev.preventDefault(); a.focus(); }
    }
  });
  window.addEventListener('resize',fit);
  window.addEventListener('hashchange',function(){ if(modal.hidden && /^#nl-/.test(location.hash)) show(location.hash.slice(4),false,null); });

  /* כתובות הניוזלטר הישנות מגיעות לכאן עם ?nl= : latest, תאריך של גיליון, או archive (דף כל הגיליונות) */
  var q=null; try{ q=new URLSearchParams(location.search).get('nl'); }catch(err){}
  if(q!==null){
    var target = q==='latest' ? (nl[0]&&nl[0].date) : (byDate[q]?q:null), h=location.hash;
    history.replaceState(null,'',location.pathname+(target?('#nl-'+target):(h||'#newsletter')));
    if(target) show(target,false,box&&box.querySelector('[data-nl="'+target+'"]'));
    else if(window.stTab) setTimeout(function(){ stTab('newsletter',{target:document.getElementById(h==='#signup'?'signup':'newsletter')}); },60);
  } else if(/^#nl-/.test(location.hash)){
    var d0=location.hash.slice(4); show(d0,false,box&&box.querySelector('[data-nl="'+d0+'"]'));
  }

  /* הרשמה לניוזלטר: נשלחת בשקט לקובץ "פניות עמותה וניוזלטר", אותו טופס גוגל כמו בדף הניוזלטר הקודם */
  var GF='https://docs.google.com/forms/d/e/1FAIpQLSe5AwpEtnqMhNBiXautOXTIb-e6URbwYtbZNq361QEqqAWhdQ/formResponse';
  var GM={type:'entry.1477666269',name:'entry.1196494233',email:'entry.545485552',consent:'entry.615742920'};
  var form=document.getElementById('newsForm'), ok=document.getElementById('newsOk');
  if(form && ok){
    var nm=document.getElementById('newsName'), em=document.getElementById('newsEmail'), err=document.getElementById('newsEmailErr'), cb=document.getElementById('newsConsent');
    em.addEventListener('input',function(){ em.classList.remove('invalid'); err.classList.remove('show'); });
    form.addEventListener('submit',function(ev){
      ev.preventDefault();
      var name=nm.value.trim(), email=em.value.trim(), hp=(form.querySelector('[name="hp_check"]')||{}).value||'';
      if(!name){ nm.focus(); return; }
      if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)){ em.classList.add('invalid'); err.classList.add('show'); em.focus(); return; }
      if(!cb.checked){ cb.focus(); return; }
      var bot=!!hp || /^[A-Za-z]{12,}$/.test(name);
      if(!bot){
        try{
          var data={type:'הרשמה לניוזלטר',name:name,email:email,consent:'כן'}, b=new URLSearchParams();
          Object.keys(data).forEach(function(k){ b.append(GM[k],data[k]); });
          fetch(GF,{method:'POST',mode:'no-cors',body:b,keepalive:true});
        }catch(err2){}
        if(window.gtag) gtag('event','newsletter_signup',{source:'mimushim_status'});
      }
      form.style.display='none'; ok.style.display='block'; ok.focus();
    });
  }
})();
'''

# הלשוניות (בקשת יהודה, 15.12.2026: "זה לגלגל המון מלמעלה ללמטה, אולי 3 טאבים"), וחלון "שיתוף פעולה".
# רץ לפני שאר הסקריפטים של הדף. קישורים ישירים ממשיכים לעבוד: #ski, #newsletter, #signup, #r9, #nl-<תאריך>, #partners, #notes.
TABS_JS = r'''
(function(){
  var tabs=[].slice.call(document.querySelectorAll('.st-tabs [role="tab"]')), bar=document.querySelector('.st-tabs'), anchor=document.getElementById('stTabsTop');
  var OF={rights:'rights',ski:'ski',newsletter:'newsletter',signup:'newsletter'}, cur='rights';
  function panel(n){ return document.getElementById(n); }
  function toTop(target){
    var off=bar.offsetHeight+(parseInt(getComputedStyle(bar).top,10)||0)+14;
    var y=(target||anchor).getBoundingClientRect().top+window.scrollY-(target?off:(parseInt(getComputedStyle(bar).top,10)||0));
    window.scrollTo({top:Math.max(0,y),behavior:'instant'});
  }
  function pick(name,o){
    o=o||{}; if(!panel(name)) return false;
    var changed=name!==cur; cur=name;
    tabs.forEach(function(t){
      var on=t.getAttribute('aria-controls')===name;
      t.setAttribute('aria-selected',on?'true':'false'); t.tabIndex=on?0:-1;
      panel(t.getAttribute('aria-controls')).hidden=!on;
      if(on&&o.focus) t.focus({preventScroll:true});
    });
    if(o.hash) history.replaceState(history.state,'','#'+name);
    if(o.target) toTop(o.target);
    else if(changed && anchor.getBoundingClientRect().top<0) toTop();
    if(changed){
      document.dispatchEvent(new CustomEvent('st:tab',{detail:name}));
      if(window.gtag && o.hash) gtag('event','status_tab',{tab:name});
    }
    return true;
  }
  window.stTab=pick;
  tabs.forEach(function(t,i){
    t.addEventListener('click',function(ev){ ev.preventDefault(); pick(t.getAttribute('aria-controls'),{hash:true}); });
    t.addEventListener('keydown',function(ev){
      var d={ArrowLeft:1,ArrowRight:-1}[ev.key], to=null;      /* מימין לשמאל: חץ שמאלה = הבאה */
      if(d) to=tabs[(i+d+tabs.length)%tabs.length];
      if(ev.key==='Home') to=tabs[0]; if(ev.key==='End') to=tabs[tabs.length-1];
      if(ev.key===' ') to=t;
      if(to){ ev.preventDefault(); pick(to.getAttribute('aria-controls'),{hash:true,focus:true}); }
    });
  });

  /* כל הסרטונים: נפתח באותה רשימה */
  var all=document.getElementById('stMoreBtn'), grid=document.getElementById('stGrid');
  window.stUnfold=function(){ if(grid){ grid.classList.add('open'); if(all) all.parentNode.hidden=true; } };
  if(all) all.addEventListener('click',function(){
    var first=[].filter.call(grid.children,function(c){ return c.offsetParent===null; })[0];
    stUnfold(); if(first){ grid.querySelectorAll('.reveal').forEach(function(x){ x.classList.add('visible'); }); first.focus({preventScroll:true}); }
    document.dispatchEvent(new CustomEvent('st:tab',{detail:cur}));
  });

  /* שיתוף פעולה, הערות והארות: חלון אחד לכל הלשוניות. הפנייה נשלחת לארגונית (public-lead,
     action=site_message) ונפתחת שם משימה. אם הארגונית לא קלטה, נרשמת שורה בקובץ "פניות עמותה וניוזלטר".
     ⚠ השמות contact_name ו-contact_phone בכוונה שונים מאלה של ליד, כדי שלא ייפתח תיק. */
  var API='https://htbgubnpdkozjdwoppvj.supabase.co/functions/v1/public-lead';
  var LOCAL=/^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  var GF='https://docs.google.com/forms/d/e/1FAIpQLSe5AwpEtnqMhNBiXautOXTIb-e6URbwYtbZNq361QEqqAWhdQ/formResponse';
  var GM={type:'entry.1477666269',name:'entry.1196494233',phone:'entry.1480221884',message:'entry.1010706641',consent:'entry.615742920'};
  var err=document.getElementById('ptErr'), m=document.getElementById('ptModal'), box=document.getElementById('ptBox'), f=document.getElementById('ptForm'), ok=document.getElementById('ptOk'), x=document.getElementById('ptClose'), from=null;
  var TAB={rights:'זכויות',newsletter:'ניוזלטר',ski:'סקי'};
  function share(){ return !!f.querySelector('[name="what"]:checked'); }
  function need(){ box.classList.toggle('is-share',share()); }
  function openPt(el){
    from=el||null; f.hidden=false; ok.hidden=true; clean(); need();
    m.hidden=false; document.body.classList.add('st-open'); box.scrollTop=0; x.focus();
    if(window.gtag) gtag('event','partner_open');
  }
  function closePt(){
    if(m.hidden) return; m.hidden=true; document.body.classList.remove('st-open');
    if(/^#(partners|notes)$/.test(location.hash)) history.replaceState(null,'',location.pathname+location.search+'#'+cur);
    if(from&&document.contains(from)) from.focus({preventScroll:true});
  }
  document.addEventListener('click',function(ev){
    var a=ev.target.closest?ev.target.closest('[data-partner]'):null;
    if(a){ ev.preventDefault(); openPt(a); }
  });
  x.addEventListener('click',closePt);
  m.addEventListener('click',function(ev){ if(ev.target===m) closePt(); });
  document.getElementById('ptDone').addEventListener('click',closePt);
  document.addEventListener('keydown',function(ev){
    if(m.hidden) return;
    if(ev.key==='Escape') closePt();
    if(ev.key==='Tab'){
      var l=[].filter.call(m.querySelectorAll('button,a[href],input,textarea'),function(n){ return n.offsetParent!==null && n.tabIndex>=0; }), a=l[0], z=l[l.length-1];
      if(ev.shiftKey&&document.activeElement===a){ ev.preventDefault(); z.focus(); }
      else if(!ev.shiftKey&&document.activeElement===z){ ev.preventDefault(); a.focus(); }
    }
  });
  function sheet(d){
    var v={type:d.kind==='partner'?'שיתוף פעולה':'הערות והארות',name:d.contact_name||'בלי שם',phone:d.contact_phone,consent:'לא',
      message:[d.offers?'מה מציעים: '+d.offers:'',d.text,'נשלח מדף "הסטטוס שלנו"'+(d.tab?', '+d.tab:''),'לא נקלט בארגונית'].filter(Boolean).join('\n')}, b=new URLSearchParams();
    Object.keys(v).forEach(function(k){ b.append(GM[k],v[k]); });
    if(LOCAL){ console.log('בדיקה במחשב, לקובץ:',JSON.stringify(v)); return; }
    try{ fetch(GF,{method:'POST',mode:'no-cors',body:b,keepalive:true}); }catch(e2){}
  }
  function send(d){
    if(LOCAL){ console.log('בדיקה במחשב, לארגונית:',JSON.stringify(d)); sheet(d); return; }
    if(window.gtag) gtag('event',d.kind==='partner'?'partner_lead':'notes_sent');
    try{
      fetch(API,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d),keepalive:true})
        .then(function(r){ if(!r.ok) throw 0; return r.json(); }).then(function(j){ if(!j||j.success!==true) throw 0; })
        .catch(function(){ sheet(d); });
    }catch(e3){ sheet(d); }
  }
  function clean(){ err.classList.remove('show'); [].forEach.call(f.querySelectorAll('.invalid'),function(n){ n.classList.remove('invalid'); }); }
  function bad(n,t){ clean(); err.textContent=t; err.classList.add('show'); n.classList.add('invalid'); n.focus(); }
  f.addEventListener('input',function(){ clean(); need(); });
  f.addEventListener('submit',function(ev){
    ev.preventDefault();
    var name=f.elements.name.value.trim(), raw=f.elements.phone.value.trim(), phone=raw.replace(/[^\d+]/g,''), more=f.elements.more.value.trim();
    var sh=share(), what=[].filter.call(f.querySelectorAll('[name="what"]'),function(c){ return c.checked; }).map(function(c){ return c.value; }).join(', ');
    if(!sh&&!more) return bad(f.elements.more,'סמנו מה תרצו לתת, או כתבו לנו כמה מילים');
    if(sh&&!name) return bad(f.elements.name,'איך קוראים לכם?');
    if((sh||raw)&&phone.replace(/\D/g,'').length<9) return bad(f.elements.phone,sh?'חסר מספר טלפון, כדי שנוכל לחזור אליכם':'מספר הטלפון לא מלא. אפשר גם להשאיר ריק');
    if(!f.elements.hp_check.value && !/^[A-Za-z]{12,}$/.test(name)) send({action:'site_message',kind:sh?'partner':'notes',contact_name:name,contact_phone:raw,offers:what,text:more,tab:TAB[cur]||''});
    document.getElementById('ptOkText').textContent=sh?'נחזור אליכם בהקדם.':'כל הערה עוזרת לנו להשתפר.';
    f.reset(); f.hidden=true; ok.hidden=false; need(); document.getElementById('ptDone').focus();
  });

  function fromHash(){
    var h=(location.hash||'').slice(1);
    if(h==='partners'||h==='notes'){ openPt(null); return; }
    if(!OF[h]) return;
    pick(OF[h],{target:h==='signup'?document.getElementById('signup'):null});
    if(h!=='signup') toTop();
  }
  window.addEventListener('hashchange',fromHash);
  fromHash();
})();
'''

PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L8.5 3.64A1 1 0 0 0 7 4.5z" fill="currentColor"/></svg>'


def norm(s):
    s = re.sub(r'[^\w]', '', s or '')
    return s.replace('_', '')


def run_low(cmd):
    """מריץ פקודה בעדיפות נמוכה (בחלונות), כדי שהמחשב לא יורגש עמוס."""
    flags = getattr(subprocess, 'IDLE_PRIORITY_CLASS', 0)
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf8', errors='replace', creationflags=flags)


def duration_of(path):
    r = run_low(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
    try:
        return round(float(r.stdout.strip()), 1)
    except ValueError:
        return 0


# ---------------------------------------------------------------- 1. המקורות ב"הסרטונים שלי"
def index_sources(videos_root):
    """כל הסרטונים המוכנים, לפי גודל הקובץ. מחזיר מילון: גודל -> פרטי המקור."""
    mine = os.path.join(videos_root, 'הסרטונים שלי')
    by_size = {}
    for dirpath, dirnames, filenames in os.walk(mine):
        dirnames[:] = [d for d in dirnames if d != 'ארכיון']
        if os.path.basename(dirpath) != '1 - להעלאה':
            continue
        topic_dir = os.path.dirname(dirpath)
        topic = os.path.basename(topic_dir)
        parent = os.path.basename(os.path.dirname(topic_dir))
        for f in filenames:
            if not f.lower().endswith('.mp4'):
                continue
            p = os.path.join(dirpath, f)
            m = re.match(r'^(\d+)\s*-\s*(.+)$', topic)
            num, topic_name = (int(m.group(1)), m.group(2).strip()) if m else (0, topic)
            title = re.sub(r'^1\s*-\s*להעלאה לסטטוס\s*-\s*', '', os.path.splitext(f)[0]).strip()
            src = {'path': p, 'dir': dirpath, 'num': num, 'topic': topic_name, 'title': title}
            if parent.startswith('סקי למתחילים'):
                sm = re.search(r'סדרה\s*(\d+)', parent)
                src.update(kind='ski', series=int(sm.group(1)) if sm else 1,
                           ep=0 if 'טריילר' in topic_name else num)
            else:
                src.update(kind='rights')
            by_size.setdefault(os.path.getsize(p), []).append(src)
    return by_size


def all_sources(by_size):
    return [s for lst in by_size.values() for s in lst]


# ---------------------------------------------------------------- 2. לוח ההעלאה
def guess_year(month, day, today):
    best = None
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            d = datetime.date(y, month, day)
        except ValueError:
            continue
        if best is None or abs((d - today).days) < abs((best - today).days):
            best = d
    return best


def parse_schedule_name(name, today):
    stem = os.path.splitext(name)[0]
    before_time = stem.split('שעה')[0]
    date = None
    dm = re.search(r'(?<![\d.])(\d{1,2})\.(\d{1,2})(?![\d.])', before_time)
    if dm:
        date = guess_year(int(dm.group(2)), int(dm.group(1)), today)
    tm = re.search(r'שעה\s*(\d{1,2})[.:](\d{2})', stem)
    hhmm = f'{int(tm.group(1)):02d}:{tm.group(2)}' if tm else None
    label = stem.split(' - ')[-1].strip()
    ski = 'סקי' in stem
    series = ep = None
    if ski:
        sm = re.search(r'סדרה\s*(\d+)', stem)
        pm = re.search(r'פרק\s*(\d+)', stem)
        series = int(sm.group(1)) if sm else 1
        ep = int(pm.group(1)) if pm else None
    return {'date': date, 'time': hhmm, 'label': label, 'ski': ski, 'series': series, 'ep': ep}


def read_schedule(videos_root, today):
    root = None
    for cand in ('חומר להעלאה לסטטוס', 'חומר להלאעה לסטטוס'):
        p = os.path.join(videos_root, cand)
        if os.path.isdir(p):
            root = p
            break
    if not root:
        print('לא נמצאה התיקייה "חומר להעלאה לסטטוס".')
        return []
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != 'ארכיון']
        posted_folder = 'כבר עלה' in os.path.relpath(dirpath, root).split(os.sep)
        for f in filenames:
            if not f.lower().endswith('.mp4'):
                continue
            p = os.path.join(dirpath, f)
            info = parse_schedule_name(f, today)
            info.update(path=p, file=f, size=os.path.getsize(p), posted_folder=posted_folder)
            rows.append(info)
    return rows


def match_source(row, by_size, sources):
    cands = by_size.get(row['size'], [])
    if len(cands) == 1:
        return cands[0], 'גודל'
    pool = cands or sources
    if row['ski']:
        same = [s for s in pool if s['kind'] == 'ski' and s['series'] == row['series'] and s['ep'] == row['ep']]
        if row['ep'] is not None and len(same) == 1:
            return same[0], 'פרק'
        pool = [s for s in pool if s['kind'] == 'ski']
    else:
        pool = [s for s in pool if s['kind'] == 'rights']
    target = norm(row['label'])
    best, score = None, 0
    for s in pool:
        for t in (s['title'], s['topic']):
            r = difflib.SequenceMatcher(None, target, norm(t)).ratio()
            if r > score:
                best, score = s, r
    return (best, f'שם {score:.2f}') if score >= 0.72 else (None, '')


# ---------------------------------------------------------------- 3. טקסט לפוסט
GREETING = re.compile(r'(שמח|שבוע טוב|חג |חודש טוב|שנה טובה|גמר חתימה|מועדים לשמחה|בוקר טוב|ערב טוב|צהריים טובים|לילה טוב|שלום לכולם)')
CLOSING = re.compile(r'^(עד אז|עד הפעם הבאה|שיהיה לכם|שיהיה לך|המשך יום|יום טוב|ערב טוב|לילה טוב|שבוע טוב|שבת שלום)')
SIGNATURE = re.compile(r'^(מימושים מבית|טלפון:|אתר:|המידע כללי|המידע בסרטון)')
CTA = re.compile(r'^(רוצים|רוצה|כתבו לנו|ענו לנו|שלחו לנו|דברו איתנו)')


def read_post_text(src_dir):
    files = [f for f in os.listdir(src_dir) if f.startswith('4 - טקסט לפוסט') and f.endswith('.txt')]
    if not files:
        return '', ''
    files.sort(key=lambda f: (f != '4 - טקסט לפוסט.txt', f))
    raw = open(os.path.join(src_dir, files[0]), encoding='utf-8-sig', errors='replace').read()
    lines = [l.rstrip() for l in raw.replace('\r', '').split('\n')]
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and len(lines[0]) <= 30 and GREETING.search(lines[0]):
        lines.pop(0)
    keep = []
    for l in lines:
        s = l.strip()
        if SIGNATURE.match(s) or CTA.match(s) or '02-5023456' in s or 'ho-me.org.il' in s:
            continue
        keep.append(s)
    while keep and (not keep[-1] or (len(keep[-1]) <= 60 and CLOSING.match(keep[-1]))):
        keep.pop()
    text = re.sub(r'\n{3,}', '\n\n', '\n'.join(keep)).strip()
    hook = next((l for l in text.split('\n') if l.strip()), '')
    return text, hook


# ---------------------------------------------------------------- 4. קבצים לאתר
def make_web_files(item, src, video_path, dry, base=STDIR):
    """הווידאו נלקח מהקובץ שבלוח (מה שעלה בפועל לסטטוס). הקאבר מהתיקייה המקורית.
    base: status (באתר) או status/queue (מוכן מראש, מחכה לשעת הסטטוס)"""
    vdir, cdir = os.path.join(base, 'v'), os.path.join(base, 'c')
    vout = os.path.join(vdir, item['id'] + '.mp4')
    cout = os.path.join(cdir, item['id'] + '.webp')
    if dry:
        return
    os.makedirs(vdir, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)
    if not os.path.exists(vout):
        tmp = vout + '.part.mp4'
        print(f'  מכין גרסה קלה לאתר: {item["id"]} ...', flush=True)
        r = run_low(['ffmpeg', '-y', '-v', 'error', '-threads', '1', '-filter_threads', '1', '-i', video_path,
                     '-vf', "scale='min(540,iw)':-2", '-c:v', 'libx264', '-preset', 'medium', '-crf', '28',
                     '-maxrate', '900k', '-bufsize', '1800k',
                     '-pix_fmt', 'yuv420p', '-threads', '1', '-c:a', 'aac', '-b:a', '80k', '-ac', '2',
                     '-movflags', '+faststart', tmp])
        if r.returncode != 0:
            print('  ffmpeg נכשל:', r.stderr[-500:])
            if os.path.exists(tmp):
                os.remove(tmp)
            return
        os.replace(tmp, vout)
    if not os.path.exists(cout):
        cover = os.path.join(src['dir'], '3 - קאבר.jpg')
        inp = ['-i', cover] if os.path.exists(cover) else ['-ss', '1', '-i', video_path, '-frames:v', '1']
        r = run_low(['ffmpeg', '-y', '-v', 'error', '-threads', '1'] + inp +
                    ['-vf', 'scale=480:-2', '-c:v', 'libwebp', '-quality', '74', cout])
        if r.returncode != 0:
            print('  הכנת התמונה נכשלה:', r.stderr[-300:])


def ski_bridge(it):
    t = it.get('title') or ''
    for words, line in SKI_BRIDGES:
        if any(w in t for w in words):
            return line
    return SKI_BRIDGE


def share_title(it):
    if it['kind'] == 'ski':
        return 'סקי למתחילים · ' + ('טריילר' if it.get('ep') == 0 else f'פרק {it["ep"]}: {it["title"]}')
    return it.get('hook') or it['title']


def make_og(it, base=STDIR):
    """תמונת שיתוף 1200x630: תמונת השיתוף של מימושים, עם הקאבר של הסרטון במקום התמונה."""
    ogdir = os.path.join(base, 'og')
    out = os.path.join(ogdir, it['id'] + '.jpg')
    cover = os.path.join(base, 'c', it['id'] + '.webp')
    if os.path.exists(out) or not os.path.exists(cover):
        return
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageOps
    except ImportError:
        print(f'אזהרה: אין Pillow, לא הוכנה תמונת שיתוף ל-{it["id"]}')
        return
    os.makedirs(ogdir, exist_ok=True)
    base = Image.open(os.path.join(ROOT, 'og-mimushim.jpg')).convert('RGBA')
    S = 2
    W, H, B, R = 436 * S, 466 * S, 11 * S, 26 * S
    cov = Image.open(cover).convert('RGB')
    iw, ih = W - 2 * B, H - 2 * B
    fill = ImageOps.fit(cov, (iw, ih)).filter(ImageFilter.GaussianBlur(18 * S))
    fill = Image.blend(fill, Image.new('RGB', (iw, ih), (40, 20, 70)), 0.45)
    sw = round(cov.width * ih / cov.height)
    fill.paste(cov.resize((sw, ih), Image.LANCZOS), ((iw - sw) // 2, 0))
    d = ImageDraw.Draw(fill)
    r, cx, cy = 36 * S, iw // 2, int(ih * 0.80)
    d.ellipse((cx - r - 6 * S, cy - r - 6 * S, cx + r + 6 * S, cy + r + 6 * S), fill=(255, 255, 255))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 212, 85))
    t = r * 0.42
    d.polygon([(cx - t * 0.7, cy - t), (cx - t * 0.7, cy + t), (cx + t * 1.05, cy)], fill=(86, 46, 140))
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), R, fill=255)
    card.paste(Image.new('RGBA', (W, H), (255, 255, 255, 255)), (0, 0), m)
    m2 = Image.new('L', (iw, ih), 0)
    ImageDraw.Draw(m2).rounded_rectangle((0, 0, iw - 1, ih - 1), R - B, fill=255)
    card.paste(fill.convert('RGBA'), (B, B), m2)
    card = card.rotate(6, resample=Image.BICUBIC, expand=True)
    card = card.resize((card.width // S, card.height // S), Image.LANCZOS)
    x, y = 306 - card.width // 2, 316 - card.height // 2
    sl = Image.new('RGBA', card.size, (20, 8, 40, 255))
    sl.putalpha(card.split()[3].point(lambda v: int(v * 0.35)))
    shadow = Image.new('RGBA', base.size, (0, 0, 0, 0))
    shadow.paste(sl, (x + 6, y + 10), sl)
    base = Image.alpha_composite(base, shadow.filter(ImageFilter.GaussianBlur(10)))
    base.alpha_composite(card, (x, y))
    base.convert('RGB').save(out, quality=86, optimize=True, progressive=True)


def write_share_page(it):
    """דף קצר לכל סרטון (/status/r9): וואטסאפ מציג ממנו תמונה וכותרת, והמבקר עובר מיד לסרטון באתר מימושים."""
    iid = it['id']
    title = share_title(it)
    if it['kind'] == 'ski':
        desc = 'סדרה קצרה של יהודה ממימושים. ' + ski_bridge(it)
    else:
        desc = 'סרטון קצר של מימושים על זכויות מביטוח לאומי. לצפייה, ולבדיקה מה מגיע לכם.'
    url = f'{SITE}/status/{iid}'
    img = f'{SITE}/status/og/{iid}.jpg'
    target = f'/{PAGE}#{iid}'
    html = f'''<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | מימושים</title>
<meta name="robots" content="noindex, follow">
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="he_IL">
<meta property="og:site_name" content="מימושים · כל מה שמגיע לך">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:alt" content="{e(title)} · סרטון של מימושים">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.ico">
<script>location.replace({json.dumps(target)});</script>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#562E8C;font-family:Heebo,Arial,sans-serif;color:#fff;text-align:center}}a{{color:#FFD455;font-weight:700;font-size:20px}}</style>
</head>
<body>
<p><a href="{e(target)}">לצפייה בסרטון באתר מימושים</a></p>
</body>
</html>
'''
    open(os.path.join(ROOT, 'status', iid + '.html'), 'w', encoding='utf8').write(html)


# ---------------------------------------------------------------- 5. הנתונים המצטברים
def load_data():
    if os.path.exists(DATA):
        return json.load(open(DATA, encoding='utf8'))
    return {'items': []}


def save_data(data):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    data['items'].sort(key=sort_key)
    with open(DATA, 'w', encoding='utf8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def sort_key(it):
    if it['kind'] == 'ski':
        return (1, it.get('series') or 1, it.get('ep') if it.get('ep') is not None else 99, '')
    return (0, it.get('date') or '', it.get('time') or '', it['id'])


def rights_sorted(items):
    r = [i for i in items if i['kind'] == 'rights']
    return sorted(r, key=lambda i: ((i.get('date') or ''), (i.get('time') or '')), reverse=True)


def ski_sorted(items):
    s = [i for i in items if i['kind'] == 'ski']
    return sorted(s, key=lambda i: (i.get('series') or 1, i.get('ep') if i.get('ep') is not None else 99))


def load_queue():
    if os.path.exists(QDATA):
        return json.load(open(QDATA, encoding='utf8'))
    return {'items': []}


def save_queue(queue):
    os.makedirs(QDIR, exist_ok=True)
    queue['items'].sort(key=lambda i: (i.get('publishAt') or '', i['id']))
    with open(QDATA, 'w', encoding='utf8') as f:
        json.dump(queue, f, ensure_ascii=False, indent=1)
        f.write('\n')


QFILES = (('v', '.mp4'), ('c', '.webp'), ('og', '.jpg'))


def load_removed():
    """הסרטונים שיהודה ביקש להוריד: מזהה -> שם. כדי להחזיר סרטון, מוחקים את השורה שלו מהקובץ."""
    if not os.path.exists(REMOVED):
        return {}
    return {i['id']: i.get('title', '') for i in json.load(open(REMOVED, encoding='utf8'))['items']}


def drop_removed(data):
    """מוריד מהאתר ומהתור את מה שרשום ב-status_removed.json (רק מהאתר, לא מהמחשב)"""
    removed = load_removed()
    data['items'] = [i for i in data['items'] if i['id'] not in removed]
    for iid in removed:
        drop_from_queue(iid)
        for p in [os.path.join(STDIR, sub, iid + ext) for sub, ext in QFILES] + [os.path.join(STDIR, iid + '.html')]:
            if os.path.exists(p):
                os.remove(p)
                print(f'  הורד מהאתר: {os.path.relpath(p, ROOT)}')


def move_from_queue(iid):
    """מעביר את הקבצים שהוכנו מראש מ-status/queue לתיקיות של האתר"""
    for sub, ext in QFILES:
        src = os.path.join(QDIR, sub, iid + ext)
        if os.path.exists(src):
            dst = os.path.join(STDIR, sub, iid + ext)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.replace(src, dst)


def drop_from_queue(iid):
    """סרטון שיצא מהלוח או זז מעבר ל-7 הימים: הקבצים שהוכנו לו מראש נמחקים מהתור (רק מהאתר, לא מהמחשב)"""
    for sub, ext in QFILES:
        p = os.path.join(QDIR, sub, iid + ext)
        if os.path.exists(p):
            os.remove(p)


def source_stamp(row, src):
    """חתימה של קובצי המקור (גודל ושעת שינוי של הסרטון ושל הקאבר), כדי לדעת אם משהו הוחלף"""
    out = []
    for p in (row['path'] if os.path.exists(row['path']) else src['path'], os.path.join(src['dir'], '3 - קאבר.jpg')):
        if os.path.exists(p):
            st = os.stat(p)
            out += [st.st_size, int(st.st_mtime)]
    return out


def fill_item(it, src, row):
    if src['kind'] == 'ski':
        it['series'], it['ep'] = src['series'], src['ep']
        it['title'] = 'טריילר' if src['ep'] == 0 else src['topic']
    else:
        it['title'] = src['title']
        text, hook = read_post_text(src['dir'])
        if text:
            it['text'], it['hook'] = text, hook
    it['video'] = f'status/v/{it["id"]}.mp4'
    it['cover'] = f'status/c/{it["id"]}.webp'
    video_path = row['path'] if os.path.exists(row['path']) else src['path']
    if not it.get('duration'):
        it['duration'] = duration_of(video_path)
    return video_path


def collect(videos_root, dry):
    now = datetime.datetime.now(TZ)
    today = now.date()
    horizon = now + datetime.timedelta(days=HORIZON_DAYS)
    by_size = index_sources(videos_root)
    sources = all_sources(by_size)
    rows = read_schedule(videos_root, today)
    data = load_data()
    have = {it['id']: it for it in data['items']}
    old_q = {it['id']: it for it in load_queue()['items']}
    new_q = {}
    removed = load_removed()
    added, queued, waiting, problems = [], [], [], []

    for row in sorted(rows, key=lambda r: (r['date'] or datetime.date.min, r['time'] or '')):
        when = None
        if row['date']:
            h, m = (row['time'] or '20:00').split(':')
            when = datetime.datetime(row['date'].year, row['date'].month, row['date'].day, int(h), int(m), tzinfo=TZ)
        posted = row['posted_folder'] or (when is not None and when <= now)
        src, how = match_source(row, by_size, sources)
        if not src:
            problems.append(f'לא נמצא מקור ל: {row["file"]}')
            continue
        if src['kind'] == 'ski':
            iid = f's{src["series"]}-{src["ep"]}'
        else:
            iid = f'r{src["num"]}'
        if iid in removed:   # יהודה ביקש להוריד אותו: לא חוזר לאתר ולא נכנס לתור
            if difflib.SequenceMatcher(None, norm(removed[iid]), norm(src['title'])).ratio() < 0.6:
                problems.append(f'{iid} חסום בשם "{removed[iid]}", אבל עכשיו זה "{src["title"]}". '
                                'אם זה סרטון אחר, צריך לתקן את tools/status_removed.json')
            continue
        if not posted:
            if iid in have or iid in new_q:
                continue
            if when is not None and when <= horizon:
                # מוכן מראש: נכנס לתור, והענן מפרסם אותו בשעת הסטטוס
                it = {'id': iid, 'kind': src['kind'], 'publishAt': when.isoformat(),
                      'date': row['date'].isoformat(), 'time': row['time']}
                # אם הסרטון או הקאבר הוחלפו (גם באותו שם), מכינים אותו מחדש ולא משאירים את הגרסה הישנה
                it['src'] = source_stamp(row, src)
                if old_q.get(iid, {}).get('src') == it['src']:
                    it['duration'] = old_q[iid].get('duration')
                elif not dry:
                    drop_from_queue(iid)
                video_path = fill_item(it, src, row)
                make_web_files(it, src, video_path, dry, base=QDIR)
                if not dry:
                    make_og(it, base=QDIR)
                new_q[iid] = it
                queued.append(f'{iid:6} {when.strftime("%d.%m %H:%M")}  {it.get("hook") or it["title"]}   [{how}]')
            else:
                waiting.append(f'{row["date"].strftime("%d.%m") if row["date"] else "?"} {row["time"] or ""}  {row["label"]}')
            continue

        it = have.get(iid)
        is_new = it is None
        if is_new:
            it = {'id': iid, 'kind': src['kind']}
            have[iid] = it
            data['items'].append(it)
            if not dry:
                if old_q.get(iid, {}).get('src') == source_stamp(row, src):
                    move_from_queue(iid)   # הוכן מראש ולא הוחלף: לא מכינים שוב
                else:
                    drop_from_queue(iid)
        if not it.get('date') and row['date']:
            it['date'] = row['date'].isoformat()
            it['time'] = row['time']
        video_path = fill_item(it, src, row)
        make_web_files(it, src, video_path, dry)
        if is_new:
            it['publishedAt'] = now.isoformat(timespec='minutes')
            added.append(f'{iid:6} {it.get("date") or "(בלי תאריך)":11} {it["title"]}   [{how}]')

    if not dry:
        for iid in list(old_q) + [i['id'] for i in load_queue().get('held', [])]:
            if iid not in new_q and iid not in have:
                drop_from_queue(iid)
    queue = {'items': list(new_q.values())}
    return data, queue, added, queued, waiting, problems


def promote_due(data, queue, now):
    """לענן, בשעת הסטטוס: מעביר מהתור לאתר את מה שהגיע זמנו. בלי ffmpeg ובלי המחשב."""
    have = {it['id'] for it in data['items']}
    removed = load_removed()
    keep, done, problems = [], [], []
    for q in queue['items']:
        if q['id'] in removed:
            drop_from_queue(q['id'])
            continue
        at = datetime.datetime.fromisoformat(q['publishAt'])
        if at > now:
            keep.append(q)
            continue
        if q['id'] in have:          # כבר באתר (למשל נוסף מהמחשב): רק מנקים מהתור
            drop_from_queue(q['id'])
            continue
        qv = os.path.join(QDIR, 'v', q['id'] + '.mp4')
        if not os.path.exists(qv) and not os.path.exists(os.path.join(ROOT, q['video'])):
            problems.append(f'{q["id"]}: אין קובץ וידאו בתור, לא פורסם')
            keep.append(q)
            continue
        move_from_queue(q['id'])
        it = {k: v for k, v in q.items() if k not in ('publishAt', 'src')}
        it['publishedAt'] = now.isoformat(timespec='minutes')
        data['items'].append(it)
        done.append(it)
    changed = len(keep) != len(queue['items'])
    queue['items'] = keep
    return done, problems, changed


# ---------------------------------------------------------------- 6. הדף
def card(it, href_page=''):
    ski = it['kind'] == 'ski'
    if ski:
        label = 'טריילר' if it.get('ep') == 0 else f'פרק {it["ep"]}'
        caption = f'<span class="st-ep">{e(label)}</span><span class="st-hook">{e(it["title"]) if it.get("ep") else "על מה הסדרה"}</span>'
        aria = f'צפייה: סקי למתחילים, {label}' + ('' if it.get('ep') == 0 else f', {it["title"]}')
    else:
        caption = f'<span class="st-hook">{e(it.get("hook") or it["title"])}</span>'
        if it.get('date'):
            caption += f'<time class="st-date" datetime="{e(it["date"])}">עלה ב-{he_date(it["date"])}</time>'
        aria = f'צפייה בסרטון: {it.get("hook") or it["title"]}'
    href = f'{href_page}#{it["id"]}' if href_page else it['video']
    data_attr = '' if href_page else f' data-st="{e(it["id"])}"'
    return f'''      <a class="st-card reveal" href="{e(href)}"{data_attr} aria-label="{e(aria)}">
        <span class="st-thumb"><img src="{e(it['cover'])}" alt="" loading="lazy" width="480" height="853"><span class="st-play">{PLAY}</span><span class="st-dur">{mmss(it.get('duration'))}</span></span>
        {caption}
      </a>'''


def split_home(home):
    head = home[:home.index('</head>')]
    pre = home[home.index('<body>'):home.index('<main id="main">') + len('<main id="main">')]
    post = home[home.index('</main>'):]
    return head, pre, post


def make_head(head):
    title = 'הסטטוס שלנו · סרטונים קצרים על זכויות מביטוח לאומי | מימושים'
    desc = 'כל הסרטונים שעלו לסטטוס של מימושים בוואטסאפ וכל הגיליונות של הניוזלטר השבועי, במקום אחד: זכויות מביטוח לאומי בדקה, ופינה אישית של סקי למתחילים.'
    h = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>\n*', '', head)
    h = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', h)
    for attr in ['name="description"', 'property="og:description"', 'name="twitter:description"']:
        h = re.sub(r'(<meta ' + re.escape(attr) + r' content=")[^"]*', lambda m: m.group(1) + desc, h)
    for attr in ['property="og:title"', 'name="twitter:title"']:
        h = re.sub(r'(<meta ' + re.escape(attr) + r' content=")[^"]*', lambda m: m.group(1) + 'הסטטוס של מימושים · כל הסרטונים במקום אחד', h)
    return h.replace('https://ho-me.org.il/mimushim.html', f'https://ho-me.org.il/{PAGE}')


def read_newsletter():
    """קורא את רשימת הגיליונות מ-newsletter/newsletter-data.js. הארגונית מעדכנת את הקובץ כשגיליון מתפרסם,
    והדף גם טוען אותו בדפדפן, כך שגיליון חדש מופיע מיד, עוד לפני הבנייה הבאה."""
    try:
        s = open(NL_DATA, encoding='utf8').read()
    except OSError:
        return []
    s = s[s.find('NEWSLETTER_ISSUES'):]
    q = r"'((?:[^'\\]|\\.)*)'"
    un = lambda x: re.sub(r'\\(.)', r'\1', x or '')
    out = []
    for m in re.finditer(r'\{\s*n\s*:\s*(\d+)\s*,\s*date\s*:\s*' + q + r'\s*,\s*title\s*:\s*' + q + r'(?:\s*,\s*sub\s*:\s*' + q + r')?', s):
        out.append({'n': int(m.group(1)), 'date': un(m.group(2)), 'title': un(m.group(3)), 'sub': un(m.group(4))})
    return out


def nl_card(it, i):
    """כרטיס של גיליון. אותו מבנה בדיוק נבנה גם ב-JS (nlCard), כשהרשימה מתעדכנת בדפדפן"""
    hidden = ' hidden' if i >= NL_SHOW else ''
    latest = ' st-nl-latest' if i == 0 else ''
    badge = '<span class="st-nl-badge">הגיליון האחרון</span>' if i == 0 else ''
    sub = f'<p class="st-nl-sub">{e(it["sub"])}</p>' if it.get('sub') else ''
    return (f'      <a class="teaser st-nl-card{latest}" href="#nl-{e(it["date"])}" data-nl="{e(it["date"])}"{hidden}>{badge}'
            f'<span class="st-nl-meta">גיליון {it["n"]} · {he_date(it["date"])}</span><h3>{e(it["title"])}</h3>{sub}'
            f'<span class="st-nl-go">לקריאת הגיליון{ico("i-arrow")}</span></a>')


def upcoming_json(data):
    """מה הבא בתור (status/queue), בשביל "הסרטון הבא" בראש הדף. השעה מחושבת בדפדפן, כדי ש"מחר" יהיה תמיד נכון."""
    have = {i['id'] for i in data['items']}
    out = []
    for q in sorted(load_queue()['items'], key=lambda i: (i['publishAt'], i['kind'] != 'rights', i['id'])):
        if q['id'] in have:
            continue
        name = f'סקי: {q["title"]}' if q['kind'] == 'ski' else q['title']
        out.append({'at': q['publishAt'], 'name': name})
    return json.dumps(out, ensure_ascii=False).replace('</', '<\\/')


# "הסרטון הבא": היום / מחר / במוצאי שבת / ביום ראשון, לפי שעון ישראל. בלי תור, או אם הכל עבר, השורה לא מוצגת.
NEXT_JS = r"""(function(){
  var box=document.getElementById('stNext'); if(!box) return;
  var list=JSON.parse(document.getElementById('stNextData').textContent);
  function day(d){ return d.toLocaleDateString('en-CA',{timeZone:'Asia/Jerusalem'}); }
  function show(){
    var now=window.__stNow?new Date(window.__stNow):new Date(), next=null;
    for(var i=0;i<list.length;i++){ if(new Date(list[i].at)>now){ next=list[i]; break; } }
    if(!next){ box.hidden=true; return; }
    var at=new Date(next.at), diff=Math.round((Date.parse(day(at))-Date.parse(day(now)))/864e5);
    var wd=new Date(day(at)+'T12:00:00Z').getUTCDay(), time=at.toLocaleTimeString('en-GB',{timeZone:'Asia/Jerusalem',hour:'2-digit',minute:'2-digit'});
    var when=diff===0?'היום':wd===6?'במוצאי שבת':diff===1?'מחר':'ביום '+['ראשון','שני','שלישי','רביעי','חמישי','שישי'][wd];
    if(diff>6){ var p=day(at).split('-'); when+=', '+(+p[2])+'.'+(+p[1])+','; }
    document.getElementById('stNextWhen').textContent='הסרטון הבא: '+when+' ב-'+time;
    document.getElementById('stNextName').textContent=next.name;
    box.hidden=false;
  }
  show(); setInterval(show,60000);
})();"""


def build_page(data, home):
    head, pre, post = split_home(home)
    issues = read_newsletter()
    nl_cards = '\n'.join(nl_card(it, i) for i, it in enumerate(issues))
    nl_more_hidden = '' if len(issues) > NL_SHOW else ' hidden'
    rights = rights_sorted(data['items'])
    ski = ski_sorted(data['items'])
    rights_cards = '\n'.join(card(i) for i in rights)
    # הכפתור מוצג רק כשיש מה לפתוח: 4 בטלפון, 5 במחשב, 6 בטאבלט
    fold_cls = ''.join(f' le{n}' for n in (5, 6) if len(rights) <= n)
    more = '' if len(rights) <= 4 else f'''
    <div class="center-cta st-foldwrap{fold_cls}"><button class="btn btn-ghost" type="button" id="stMoreBtn" aria-controls="stGrid" aria-expanded="false">לכל הסרטונים ({len(rights)}){ico('i-down')}</button></div>'''

    ski_blocks = ''
    series = sorted({i.get('series') or 1 for i in ski}, reverse=True)
    for sn in series:
        eps = [i for i in ski if (i.get('series') or 1) == sn]
        grid = f'''<div class="st-grid st-grid-ski">
{chr(10).join(card(i) for i in eps)}
      </div>'''
        if sn == series[0]:
            head3 = f'<h3 class="st-series">סדרה {sn}</h3>' if len(series) > 1 else ''
            ski_blocks += f'''
      {head3}
      {grid}'''
        else:
            ski_blocks += f'''
      <details class="st-old"><summary>סדרה {sn} <span>· {len(eps)} סרטונים</span>{ico('i-down')}</summary>
      {grid}</details>'''
    ski_section = ''
    if ski:
        ski_section = f'''
<section class="section st-panel st-panel-ski" id="ski" role="tabpanel" aria-labelledby="tabSki" hidden>
  <div class="wrap">
    <div class="section-head">
      <h2 class="title" id="skiTitle">סקי <em>למתחילים</em></h2>
      <p>הפינה האישית של יהודה: מה כדאי לדעת לפני הפעם הראשונה על השלג.</p>
      <button class="st-pt-link" type="button" data-partner>{HANDS_SVG}<span>שיתוף פעולה, הערות והארות</span></button>
    </div>{ski_blocks}
    <p class="note">״{e(SKI_QUOTE)}״ · יהודה</p>
    <div class="st-bridge-box">
      <p><strong>מה הקשר לזכויות?</strong> גם על השלג וגם מול ביטוח לאומי, לא מוותרים אחרי הנפילה הראשונה. קיבלתם דחייה? קמים וממשיכים.</p>
    </div>
  </div>
</section>
'''
    def row(it):
        d = {k: it.get(k) for k in ('id', 'kind', 'title', 'hook', 'text', 'date', 'video', 'cover', 'series', 'ep')}
        d['share'] = f'{SITE}/status/{it["id"]}'
        if it['kind'] == 'ski':
            d['bridge'] = ski_bridge(it)
        return d
    payload = json.dumps([row(it) for it in rights + ski], ensure_ascii=False).replace('</', '<\\/')

    tab_ski = f'''
    <a role="tab" id="tabSki" href="#ski" aria-controls="ski" aria-selected="false" tabindex="-1">{SKI_SVG}<span>סקי</span></a>''' if ski else ''
    main = f'''
<section class="page-hero on-dark st-hero">
  <div class="blocks" aria-hidden="true"><span class="glow"></span><span class="blk b1"></span><span class="blk c b2"></span><span class="blk b3"></span><span class="blk c b4"></span></div>
  <div class="wrap">
    <nav class="crumbs" aria-label="מיקום בדף"><a href="mimushim.html">מימושים</a><span aria-hidden="true">·</span><span>הסטטוס שלנו</span></nav>
    <h1>סרטוני <em>זכויות וסקי</em></h1>
    <p>סרטונים קצרים לצפייה, להורדה ולשליחה למי שצריך.</p>
    <div class="eyebrow eyebrow-dark st-next" id="stNext" hidden><b id="stNextWhen"></b><span id="stNextName"></span></div>
  </div>
</section>

<div id="stTabsTop"></div>
<div class="st-tabs">
  <div class="st-tabs-in" role="tablist" aria-label="מה מציגים בדף">
    <a role="tab" id="tabRights" href="#rights" aria-controls="rights" aria-selected="true">{ico('i-play')}<span>זכויות</span></a>
    <a role="tab" id="tabNews" href="#newsletter" aria-controls="newsletter" aria-selected="false" tabindex="-1">{ico('i-mail')}<span>ניוזלטר</span></a>{tab_ski}
  </div>
</div>
<noscript><style>.st-panel[hidden]{{display:block!important}}.st-fold .st-card{{display:flex!important}}.st-foldwrap{{display:none}}</style></noscript>

<section class="section st-panel" id="rights" role="tabpanel" aria-labelledby="tabRights">
  <div class="wrap">
    <div class="section-head">
      <h2 class="title" id="rightsTitle">זכויות <em>בדקה</em></h2>
      <p>סרטון קצר על כל זכות. לוחצים וצופים.</p>
      <button class="st-pt-link" type="button" data-partner>{HANDS_SVG}<span>שיתוף פעולה, הערות והארות</span></button>
    </div>
    <div class="st-grid st-fold" id="stGrid">
{rights_cards}
    </div>{more}
    <p class="note">{e(DISCLAIMER)}</p>
  </div>
</section>

<section class="section st-panel" id="newsletter" role="tabpanel" aria-labelledby="tabNews" hidden>
  <div class="wrap">
    <div class="section-head">
      <h2 class="title" id="nlTitle">זכות אחת <em>בכל שבוע</em></h2>
      <p>הניוזלטר של עמותת הורה ומיוחד. קוראים כאן, או מקבלים למייל בחינם.</p>
      <button class="st-pt-link" type="button" data-partner>{HANDS_SVG}<span>שיתוף פעולה, הערות והארות</span></button>
    </div>
    <div class="st-nl-cols">
      <div>
        <div class="st-nl-list" id="nlList">
{nl_cards}
        </div>
        <div class="center-cta st-nl-morewrap" id="nlMoreWrap"{nl_more_hidden}><button class="btn btn-ghost" type="button" id="nlMoreBtn" aria-controls="nlList" aria-expanded="false">לכל הגיליונות ({len(issues)}){ico('i-down')}</button></div>
      </div>
      <div class="st-nl-side" id="signup">
        <div class="form-card">
          <h3>הרשמה לניוזלטר</h3>
          <p class="fc-sub">בחינם, פעם בשבוע, ישר למייל.</p>
          <form id="newsForm" novalidate>
            <label class="field"><span>שם מלא *</span><input type="text" name="news-name" id="newsName" required autocomplete="name"></label>
            <label class="field"><span>אימייל *</span><input type="email" name="news-email" id="newsEmail" required autocomplete="email" inputmode="email" aria-describedby="newsEmailErr"><span class="err" id="newsEmailErr" role="alert">כתובת מייל לא תקינה</span></label>
            <input class="hp" type="text" name="hp_check" tabindex="-1" aria-hidden="true" autocomplete="off">
            <label class="consent"><input type="checkbox" name="news-consent" id="newsConsent" required><span>אני מאשר/ת קבלת הניוזלטר ועדכונים במייל מ"הורה ומיוחד", ומבין/ה שאוכל להסיר את עצמי בכל עת. *</span></label>
            <button type="submit" class="btn btn-purple btn-block">להרשמה{ico('i-arrow')}</button>
          </form>
          <div class="form-ok" id="newsOk" role="status" tabindex="-1">
            <span class="ico-circle">{ico('i-check')}</span>
            <h3>נרשמתם, תודה!</h3>
            <p>נתראה בגיליון הקרוב.</p>
          </div>
        </div>
        <details class="st-old st-nl-what"><summary>מה יש בכל גיליון{ico('i-down')}</summary>
        <ul class="st-nl-perks">
          <li><strong>כתבת השבוע.</strong> נושא אחד בזכויות, מוסבר בעברית פשוטה: למי זה מתאים, מה צריך להכין ואיך מתחילים.</li>
          <li><strong>זכות השבוע.</strong> זכות נוספת שהרבה משפחות לא מכירות, ושכדאי לבדוק.</li>
          <li><strong>לא לפספס.</strong> הדברים הקטנים שעושים את ההבדל: מסמכים, חידושים ומה עושים כשההחלטה לא מתאימה.</li>
          <li><strong>טיפ מהשטח.</strong> עצה מעשית אחת, מהניסיון של משפחות שכבר עברו את הדרך.</li>
        </ul></details>
        <p class="st-nl-org">הניוזלטר נשלח מעמותת הורה ומיוחד, ע״ר 580715282 · <a href="mailto:a@ho-me.org.il">a@ho-me.org.il</a><br>המידע כללי ואינו תחליף לייעוץ אישי.</p>
      </div>
    </div>
  </div>
</section>
{ski_section}
<section class="st-end" aria-label="דברו איתנו">
  <div class="wrap st-duo">
    <div class="cta-band st-duo-a">
      <span class="blk c cb1" aria-hidden="true"></span>
      <div><h2>ראיתם סרטון <em>וחשבתם על עצמכם?</em></h2><p>נבדוק איתכם מה מגיע לכם.</p></div>
      <div class="btns">
        <a class="btn btn-primary" href="#lead">השאירו פרטים</a>
        <a class="btn btn-ghost-dark" href="https://api.whatsapp.com/send?phone=97225023456&text=%D7%94%D7%99%D7%99%2C%20%D7%A8%D7%90%D7%99%D7%AA%D7%99%20%D7%A1%D7%A8%D7%98%D7%95%D7%9F%20%D7%91%D7%A1%D7%98%D7%98%D7%95%D7%A1%20%D7%95%D7%90%D7%A9%D7%9E%D7%97%20%D7%9C%D7%91%D7%93%D7%95%D7%A7%20%D7%9E%D7%94%20%D7%9E%D7%92%D7%99%D7%A2%20%D7%9C%D7%A0%D7%95" target="_blank" rel="noopener">{ico('i-wa')}וואטסאפ</a>
      </div>
    </div>
    <div class="st-duo-b">
      <span class="st-duo-ico">{HANDS_SVG}</span>
      <h2>שיתוף פעולה, הערות והארות</h2>
      <p>חופשה, יום סקי או חסות להורים לילדים מיוחדים? הערה או רעיון? הורה ומיוחד ומימושים ישמחו לשמוע.</p>
      <button class="btn btn-purple" type="button" data-partner>כתבו לנו{ico('i-arrow')}</button>
    </div>
  </div>
</section>

<div class="st-modal pt-modal" id="ptModal" role="dialog" aria-modal="true" aria-labelledby="ptTitle" hidden>
  <div class="pt-box" id="ptBox">
    <button class="st-close" type="button" id="ptClose" aria-label="סגירת החלון">{ico('i-x')}</button>
    <form id="ptForm" novalidate>
      <h3 id="ptTitle">שיתוף פעולה, הערות והארות</h3>
      <p class="fc-sub">עם הורה ומיוחד ומימושים. ממלאים רק מה שמתאים לכם.</p>
      <fieldset><legend>שיתוף פעולה: מה תרצו לתת?</legend>
        <div class="pt-what">
          <label><input type="checkbox" name="what" value="חופשה או נופש"><span>חופשה</span></label>
          <label><input type="checkbox" name="what" value="סקי"><span>סקי</span></label>
          <label><input type="checkbox" name="what" value="חסות או מימון"><span>חסות או מימון</span></label>
          <label><input type="checkbox" name="what" value="רעיון אחר"><span>רעיון אחר</span></label>
        </div>
      </fieldset>
      <label class="field pt-more"><span>הערות והארות</span><textarea name="more" rows="3" maxlength="1500" placeholder="הערה, רעיון או משהו שכדאי לתקן"></textarea></label>
      <div class="pt-two">
        <label class="field"><span>שם</span><input type="text" name="name" autocomplete="name"></label>
        <label class="field"><span>טלפון</span><input type="tel" name="phone" autocomplete="tel" inputmode="tel"></label>
      </div>
      <input class="hp" type="text" name="hp_check" tabindex="-1" aria-hidden="true" autocomplete="off">
      <p class="pt-err" id="ptErr" role="alert"></p>
      <button type="submit" class="btn btn-purple btn-block">שלחו לנו{ico('i-arrow')}</button>
      <p class="pt-wa">מעדיפים וואטסאפ? <a href="https://api.whatsapp.com/send?phone=97225023456&text=%D7%94%D7%99%D7%99%2C%20%D7%90%D7%A0%D7%99%20%D7%A4%D7%95%D7%A0%D7%94%20%D7%9E%D7%93%D7%A3%20%D7%94%D7%A1%D7%98%D7%98%D7%95%D7%A1%20%D7%91%D7%90%D7%AA%D7%A8" target="_blank" rel="noopener">כתבו לנו</a></p>
    </form>
    <div class="pt-ok" id="ptOk" role="status" hidden>
      <span class="ico-circle">{ico('i-check')}</span>
      <h3>קיבלנו, תודה!</h3>
      <p id="ptOkText">נחזור אליכם בהקדם.</p>
      <button class="btn btn-ghost" type="button" id="ptDone">חזרה לדף</button>
    </div>
  </div>
</div>

<div class="st-modal" id="stModal" role="dialog" aria-modal="true" aria-labelledby="stTitle" hidden>
  <div class="st-box">
    <button class="st-close" type="button" id="stClose" aria-label="סגירת הסרטון">{ico('i-x')}</button>
    <div class="st-player"><video id="stVideo" controls playsinline preload="metadata"></video></div>
    <div class="st-info">
      <span class="st-kicker" id="stKicker"></span>
      <h3 id="stTitle"></h3>
      <div class="st-text" id="stText"></div>
      <p class="st-bridge" id="stBridge" hidden></p>
      <div class="st-actions">
        <a class="btn btn-wa" href="https://api.whatsapp.com/send" target="_blank" rel="noopener" id="stShare">{ico('i-wa')}שלחו בוואטסאפ</a>
        <a class="btn btn-primary" href="#lead" id="stLead">נבדוק מה מגיע לכם</a>
      </div>
      <div class="st-tools">
        <a class="st-tool" href="#" id="stDl" download>{DL_SVG}הורדת הסרטון</a>
        <button class="st-tool" type="button" id="stFile" hidden>{SEND_SVG}<span>שליחת הסרטון עצמו</span></button>
        <button class="st-tool" type="button" id="stCopy">{LINK_SVG}<span>העתקת קישור</span></button>
      </div>
      <p class="st-small" id="stSmall"></p>
    </div>
  </div>
</div>

<div class="st-modal nl-modal" id="nlModal" role="dialog" aria-modal="true" aria-labelledby="nlrTitle" hidden>
  <div class="nlr-box">
    <div class="nlr-bar">
      <div class="nlr-head"><span class="st-kicker" id="nlrKicker"></span><h3 id="nlrTitle"></h3></div>
      <button class="st-close" type="button" id="nlrClose" aria-label="סגירת הגיליון">{ico('i-x')}</button>
    </div>
    <div class="nlr-body" id="nlrBody"></div>
    <div class="nlr-foot">
      <a class="btn btn-wa" href="https://api.whatsapp.com/send" target="_blank" rel="noopener" id="nlrShare">{ico('i-wa')}שלחו בוואטסאפ</a>
      <button class="st-tool" type="button" id="nlrCopy">{LINK_SVG}<span>העתקת קישור</span></button>
      <a class="btn btn-primary nlr-lead" href="#lead" id="nlrLead">נבדוק מה מגיע לכם</a>
    </div>
  </div>
</div>

<script type="application/json" id="stData">{payload}</script>
<script type="application/json" id="stNextData">{upcoming_json(data)}</script>
<script>{NEXT_JS}</script>
<script>{TABS_JS}</script>
<script src="newsletter/newsletter-data.js"></script>
<script>
/* הסטטוס שלנו: נגן בחלון, קישור ישיר לכל סרטון, שיתוף, והגיליונות האחרונים של הניוזלטר */
(function(){{
  var items=JSON.parse(document.getElementById('stData').textContent), byId={{}};
  items.forEach(function(v){{ byId[v.id]=v; }});
  var modal=document.getElementById('stModal'), video=document.getElementById('stVideo'),
      tTitle=document.getElementById('stTitle'), tText=document.getElementById('stText'), tKicker=document.getElementById('stKicker'),
      tSmall=document.getElementById('stSmall'), lead=document.getElementById('stLead'), share=document.getElementById('stShare'),
      tBridge=document.getElementById('stBridge'), dl=document.getElementById('stDl'), sendFile=document.getElementById('stFile'), copyBtn=document.getElementById('stCopy'),
      closeBtn=document.getElementById('stClose'), current=null, opener=null, pushed=false;
  var DISC={json.dumps(DISCLAIMER, ensure_ascii=False)}, SKI={json.dumps(SKI_QUOTE, ensure_ascii=False)};
  function fmt(d){{ if(!d) return ''; var p=d.split('-'); return p[2]+'.'+p[1]+'.'+p[0]; }}
  function open(id, push, from){{
    var v=byId[id]; if(!v) return;
    current=v; opener=from||null;
    var ski=v.kind==='ski';
    tKicker.textContent = ski ? ('סקי למתחילים · סדרה '+(v.series||1)+(v.ep?(' · פרק '+v.ep):' · טריילר')) : ('עלה לסטטוס'+(v.date?(' ב-'+fmt(v.date)):''));
    tTitle.textContent = ski ? v.title : (v.hook||v.title);
    var body = ski ? '' : (v.text||'');
    if(body && v.hook && body.indexOf(v.hook)===0){{ body=body.slice(v.hook.length).replace(/^\\s+/,''); }}
    tText.textContent = body; tText.hidden = !body;
    tSmall.textContent = ski ? ('״'+SKI+'״ · יהודה') : DISC;
    tBridge.textContent = ski ? (v.bridge||'') : ''; tBridge.hidden = !ski || !v.bridge;
    share.href='https://api.whatsapp.com/send?text='+encodeURIComponent(shareText(v,true));
    dl.href=v.video; dl.setAttribute('download', fileName(v));
    setLabel(sendFile,'שליחת הסרטון עצמו'); setLabel(copyBtn,'העתקת קישור');
    video.poster=v.cover; video.src=v.video;
    modal.hidden=false; document.body.classList.add('st-open');
    if(push){{ history.pushState({{st:id}},'','#'+id); pushed=true; }} else {{ pushed=false; }}
    closeBtn.focus();
    if(from){{ var p=video.play(); if(p&&p.catch) p.catch(function(){{}}); }}
    if(window.gtag) gtag('event','status_video_open',{{video_id:id}});
  }}
  function shut(){{
    if(modal.hidden) return;
    video.pause(); video.removeAttribute('src'); video.load();
    modal.hidden=true; document.body.classList.remove('st-open');
    if(opener) opener.focus();
    current=null;
  }}
  function close(){{
    if(pushed){{ pushed=false; history.back(); }}
    else {{ shut(); if(location.hash) history.replaceState(null,'',location.pathname+location.search); }}
  }}
  window.addEventListener('popstate',function(){{ if(!modal.hidden && !(history.state&&history.state.st)) shut(); }});
  document.addEventListener('click',function(ev){{
    var a=ev.target.closest?ev.target.closest('[data-st]'):null;
    if(a){{ ev.preventDefault(); open(a.getAttribute('data-st'), true, a); }}
  }});
  closeBtn.addEventListener('click',close);
  modal.addEventListener('click',function(ev){{ if(ev.target===modal) close(); }});
  lead.addEventListener('click',function(){{ close(); }});
  document.addEventListener('keydown',function(ev){{
    if(modal.hidden) return;
    if(ev.key==='Escape'){{ close(); }}
    if(ev.key==='Tab'){{
      var f=[].slice.call(modal.querySelectorAll('button,a[href],video')).filter(function(x){{return !x.hidden && x.offsetParent!==null;}});
      if(!f.length) return; var a=f[0], z=f[f.length-1];
      if(ev.shiftKey && document.activeElement===a){{ ev.preventDefault(); z.focus(); }}
      else if(!ev.shiftKey && document.activeElement===z){{ ev.preventDefault(); a.focus(); }}
    }}
  }});
  /* שיתוף: תמיד עם קישור לסרטון באתר מימושים */
  function shareTitle(v){{ return v.kind==='ski' ? ('סקי למתחילים · '+(v.ep?('פרק '+v.ep+': '+v.title):'טריילר')) : (v.hook||v.title); }}
  function shareText(v,withUrl){{
    var line = v.kind==='ski' ? 'סדרה קצרה של יהודה ממימושים, שעוזרים למשפחות לקבל את מה שמגיע להן מביטוח לאומי:' : 'סרטון קצר של מימושים על זכויות מביטוח לאומי. לצפייה ולבדיקה מה מגיע לכם:';
    return shareTitle(v)+'\\n'+line+(withUrl?('\\n'+v.share):'');
  }}
  function fileName(v){{ var t=v.kind==='ski' ? ('סקי למתחילים - '+(v.ep?('פרק '+v.ep+' - '+v.title):'טריילר')) : ('מימושים - '+(v.hook||v.title)); return t.replace(/[\\\\/:*?"<>|]/g,'').slice(0,90)+'.mp4'; }}
  function setLabel(b,t){{ var s=b.querySelector('span'); if(s) s.textContent=t; }}
  function track(name,how){{ if(window.gtag&&current) gtag('event',name,{{video_id:current.id,method:how}}); }}
  share.addEventListener('click',function(){{ track('status_video_share','whatsapp'); }});
  dl.addEventListener('click',function(){{ track('status_video_download','file'); }});
  var canFiles=false;
  try{{ canFiles=!!(navigator.canShare && navigator.canShare({{files:[new File([''],'a.mp4',{{type:'video/mp4'}})]}})); }}catch(err){{}}
  sendFile.hidden=!canFiles;
  var files={{}};
  sendFile.addEventListener('click',function(){{
    var v=current; if(!v) return;
    function go(f){{
      navigator.share({{files:[f],text:shareText(v,true)}}).then(function(){{ track('status_video_share','file'); setLabel(sendFile,'שליחת הסרטון עצמו'); }})
        .catch(function(err){{ setLabel(sendFile, err&&err.name==='NotAllowedError' ? 'הסרטון מוכן, לחצו שוב לשליחה' : 'שליחת הסרטון עצמו'); }});
    }}
    if(files[v.id]){{ go(files[v.id]); return; }}
    setLabel(sendFile,'מכין את הסרטון...');
    fetch(v.video).then(function(r){{ return r.blob(); }}).then(function(b){{
      files[v.id]=new File([b],fileName(v),{{type:'video/mp4'}}); if(current===v) go(files[v.id]);
    }}).catch(function(){{ setLabel(sendFile,'שליחת הסרטון עצמו'); }});
  }});
  copyBtn.addEventListener('click',function(){{
    var v=current; if(!v) return;
    function done(){{ setLabel(copyBtn,'הקישור הועתק'); track('status_video_share','copy'); setTimeout(function(){{ setLabel(copyBtn,'העתקת קישור'); }},2500); }}
    function old(){{
      var ta=document.createElement('textarea'); ta.value=v.share; ta.setAttribute('readonly',''); ta.style.position='fixed'; ta.style.opacity='0';
      document.body.appendChild(ta); ta.select(); var ok=false; try{{ ok=document.execCommand('copy'); }}catch(err){{}} ta.remove();
      if(ok) done(); else {{ try{{ window.prompt('העתיקו את הקישור:',v.share); }}catch(err){{}} }}
    }}
    if(navigator.clipboard&&navigator.clipboard.writeText){{ navigator.clipboard.writeText(v.share).then(done,old); }}
    else old();
  }});
  function fromHash(){{
    var id=decodeURIComponent((location.hash||'').slice(1));
    if(!byId[id]) return;
    var c=document.querySelector('[data-st="'+id+'"]');
    if(window.stTab) stTab(byId[id].kind==='ski'?'ski':'rights');
    if(c && c.offsetParent===null){{ if(window.stUnfold) stUnfold(); var d=c.closest('details'); if(d) d.open=true; }}
    open(id,false,null); opener=c;
  }}
  fromHash();
  window.addEventListener('hashchange',function(){{ if(modal.hidden) fromHash(); }});
}})();
</script>
<script>{NL_JS.replace('__SITE__', SITE).replace('__SHOW__', str(NL_SHOW))}</script>
'''
    return make_head(head) + '</head>\n' + pre + '\n' + main + '\n' + post


def build_teaser(data):
    rights = rights_sorted(data['items'])[:HOME_COUNT]
    if not rights:
        return '<!--status-teaser:start--><!--status-teaser:end-->'
    cards = '\n'.join(card(i, PAGE) for i in rights)
    return f'''<!--status-teaser:start-->
<!-- ============== זכויות בדקה (נבנה אוטומטית מ-status/status.json) ============== -->
<section class="section" id="status">
  <div class="wrap">
    <div class="section-head reveal">
      <span class="eyebrow">מהסטטוס שלנו בוואטסאפ</span>
      <h2 class="title">זכויות <em>בדקה</em></h2>
      <p>סרטונים קצרים שעלו לסטטוס. הסטטוס נמחק אחרי יום, ואצלנו באתר הכל נשאר.</p>
    </div>
    <div class="st-row">
{cards}
    </div>
    <div class="center-cta reveal"><a class="link-arrow" href="{PAGE}">לכל הסרטונים{ico('i-arrow')}</a></div>
  </div>
</section>
<!--status-teaser:end-->'''


def update_sitemap(last):
    if not os.path.exists(SITEMAP):
        return
    s = open(SITEMAP, encoding='utf8').read()
    entry = f'''  <url>
    <loc>https://ho-me.org.il/{PAGE}</loc>
    <lastmod>{last}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.7</priority>
  </url>
'''
    if PAGE in s:
        s = re.sub(r'(<loc>https://ho-me\.org\.il/' + re.escape(PAGE) + r'</loc>\s*<lastmod>)[^<]*', r'\g<1>' + last, s)
    else:
        s = s.replace('</urlset>', entry + '</urlset>')
    open(SITEMAP, 'w', encoding='utf8').write(s)


# ---------------------------------------------------------------- הרצה
def publish_due(msg_file):
    """מצב הענן (GitHub Actions): בלי תיקיית הסרטונים. מפרסם מהתור רק את מה שהגיע זמנו."""
    now = datetime.datetime.now(TZ)
    data, queue = load_data(), load_queue()
    done, problems, changed = promote_due(data, queue, now)
    for p in problems:
        print('אזהרה: ' + p)
    if not changed:
        print(f'אין מה לפרסם עכשיו ({now.strftime("%d.%m %H:%M")}). בתור: {len(queue["items"])}.')
        return
    save_queue(queue)
    render(data)
    for it in done:
        print(f'פורסם: {it["id"]} · {it.get("hook") or it["title"]}')
    if msg_file:
        names = ', '.join((it.get('hook') or it.get('title') or it['id'])[:40] for it in done)
        if not done:
            title = 'הסטטוס שלנו: ניקוי התור'
        elif len(done) == 1:
            title = f'הסטטוס שלנו: פורסם בשעת הסטטוס: {names}'
        else:
            title = f'הסטטוס שלנו: פורסמו {len(done)} סרטונים בשעת הסטטוס ({names})'
        with open(msg_file, 'w', encoding='utf8') as f:
            f.write(title + '\n\nפורסם אוטומטית מהתור (status/queue) על ידי GitHub Actions, status-publish.yml.\n'
                    'באישור יהודה מ-15.12.2026.\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--videos', default=VIDEOS_DEFAULT)
    ap.add_argument('--pages', action='store_true', help='רק בונה מחדש את הדפים מהנתונים הקיימים (אחרי שינוי עיצוב)')
    ap.add_argument('--publish-due', action='store_true', help='מצב הענן: רק מפרסם מהתור את מה שהגיע זמנו')
    ap.add_argument('--msg-file', default='', help='לאן לכתוב את תיאור השמירה (במצב הענן)')
    a = ap.parse_args()
    if a.publish_due:
        publish_due(a.msg_file)
        return
    if a.pages:
        render(load_data())
        return
    data, queue, added, queued, waiting, problems = collect(a.videos, a.dry)
    print(f'חדשים שנכנסו לאתר ({len(added)}):')
    for x in added:
        print('  ' + x)
    print(f'מוכנים מראש, יתפרסמו לבד בשעת הסטטוס ({len(queued)}):')
    for x in queued:
        print('  ' + x)
    print(f'בלוח, רחוק יותר או בלי תאריך ({len(waiting)}):')
    for x in waiting[:8]:
        print('  ' + x)
    if len(waiting) > 8:
        print(f'  ועוד {len(waiting) - 8}')
    for p in problems:
        print('אזהרה: ' + p)
    if a.dry:
        print('(בדיקה בלבד, לא נכתב כלום)')
        return
    missing = [q['id'] for q in queue['items'] if not os.path.exists(os.path.join(QDIR, 'v', q['id'] + '.mp4'))]
    if missing:
        print('אזהרה: אין קובץ וידאו בתור עבור: ' + ', '.join(missing))
    save_queue(queue)
    render(data)


def render(data):
    drop_removed(data)
    missing = [it['id'] for it in data['items'] if not os.path.exists(os.path.join(ROOT, it['video']))]
    if missing:
        print('אזהרה: אין קובץ וידאו לאתר עבור: ' + ', '.join(missing))
    save_data(data)
    for it in data['items']:
        make_og(it)
        write_share_page(it)
    home = open(HOME, encoding='utf8').read()
    if '<!--status-teaser:start-->' not in home:
        print('חסר הסימון <!--status-teaser:start--> בדף הבית')
        sys.exit(1)
    home = re.sub(r'<!--status-teaser:start-->[\s\S]*?<!--status-teaser:end-->', lambda m: build_teaser(data), home)
    open(HOME, 'w', encoding='utf8').write(home)
    open(OUT, 'w', encoding='utf8').write(build_page(data, home))
    dates = [it['date'] for it in data['items'] if it.get('date')]
    update_sitemap(max(dates) if dates else datetime.date.today().isoformat())
    r = sum(1 for i in data['items'] if i['kind'] == 'rights')
    s = sum(1 for i in data['items'] if i['kind'] == 'ski')
    print(f'נבנה {PAGE}: {r} סרטוני זכויות, {s} פרקי סקי.')


if __name__ == '__main__':
    main()
