# -*- coding: utf-8 -*-
"""
הכנה מראש של "הסטטוס שלנו" באתר מימושים (רץ במחשב, כשהוא דלוק).
באישור יהודה (15.12.2026): "כן, כל לילה", ואחר כך: "בשעה 11:30 בלילה המחשב לא הולך להיות דלוק...
להעלות את זה באופן אוטומטי בשעה 8 בערב כשזה עולה גם לסטטוס".

החלוקה:
- כאן, במחשב: מכינים מראש את הסרטונים של 7 הימים הקרובים (ffmpeg, קאבר, טקסט) לתוך status/queue,
  ומעלים ל-GitHub. התור לא מופיע באתר.
- בענן של GitHub (.github/workflows/status-publish.yml), כל רבע שעה: מה שהגיע זמנו עובר מהתור לאתר,
  בשעת הסטטוס, גם כשהמחשב כבוי.
אם המחשב דלוק אחרי שעת הסטטוס, גם הריצה כאן מכניסה לאתר את מה שכבר עלה (כמו קודם).

הרצה:  python tools/prepare_status.py          (הכנה מלאה, כולל העלאה ל-GitHub)
        python tools/prepare_status.py --dry    (רק מראה מה נמצא, בלי לשמור ובלי להעלות)

מה הסקריפט עושה, לפי הסדר:
1. מכין עותק עבודה נפרד של האתר (git worktree) בתיקייה .claude/nightly, מהגרסה החיה (origin/main).
   כך ההכנה לא נוגעת בתיקייה הרגילה של האתר, גם אם יש בה עבודה באמצע.
2. מריץ שם את tools/build_status.py (ffmpeg על ליבה אחת ובעדיפות נמוכה).
3. אם לא השתנה כלום, עוצר.
4. בודק שהשתנו רק קבצים של הסטטוס. אם השתנה משהו אחר, עוצר בלי לשמור.
5. שומר (commit) בשם g025023456-bot ודוחף ל-main. Vercel מעלה לבד.
   אם הדחיפה נדחתה (למשל הענן פרסם בדיוק עכשיו), מתחיל מחדש מהגרסה העדכנית, עד 3 פעמים.
6. מחכה שהבנייה ב-Vercel תסתיים, ובודק שסרטונים שנכנסו עכשיו לאתר מופיעים באתר החי.
כל הרצה נרשמת ביומן .claude/nightly-log.txt.
"""
import json, os, subprocess, sys, time, datetime, urllib.request, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WT = os.path.join(ROOT, '.claude', 'nightly')
LOG = os.path.join(ROOT, '.claude', 'nightly-log.txt')
REPO_API = 'https://api.github.com/repos/g025023456-bot/WEBSITE'
SITE = 'https://www.ho-me.org.il'
BOT = ['-c', 'user.name=g025023456-bot', '-c', 'user.email=g025023456@gmail.com']
ALLOWED_FILES = {'mimushim-status.html', 'mimushim.html', 'sitemap.xml'}
ALLOWED_DIRS = ('status/',)
ENV = dict(os.environ, PYTHONIOENCODING='utf-8')

lines = []


def say(msg):
    print(msg, flush=True)
    lines.append(msg)


def git(*args, cwd=None, check=True):
    r = subprocess.run(['git'] + list(args), cwd=cwd or ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=ENV)
    if check and r.returncode != 0:
        raise RuntimeError('git ' + ' '.join(args[:3]) + ' נכשל: ' + (r.stderr or r.stdout).strip()[-600:])
    return r


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'prepare-status', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def write_log(ok):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    stamp = datetime.datetime.now().strftime('%d.%m.%Y %H:%M')
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'\n===== {stamp} · הכנה מראש · {"הצליח" if ok else "נכשל"} =====\n' + '\n'.join(lines) + '\n')


def prepare_worktree():
    git('fetch', 'origin', 'main')
    if not os.path.exists(os.path.join(WT, '.git')):
        git('worktree', 'prune')
        git('worktree', 'add', '--detach', WT, 'origin/main')
        say('הוכן עותק עבודה חדש.')
    else:
        git('reset', '--hard', 'origin/main', cwd=WT)
        git('clean', '-fd', cwd=WT)
    return git('rev-parse', '--short', 'HEAD', cwd=WT).stdout.strip()


def changed_paths():
    out = git('status', '--porcelain', '-z', '-uall', cwd=WT).stdout
    return [p[3:] for p in out.split('\0') if len(p) > 3]


def items_of(text):
    try:
        return {it['id']: it for it in json.loads(text).get('items', [])}
    except Exception:
        return {}


def read_wt(rel):
    p = os.path.join(WT, *rel.split('/'))
    return open(p, encoding='utf-8').read() if os.path.exists(p) else ''


def wait_for_vercel(sha):
    """מחכה עד 10 דקות שכל הבניות של Vercel על השמירה יסתיימו (יש שני פרויקטים: website ו-website-fd67)"""
    for _ in range(40):
        time.sleep(15)
        try:
            st = get_json(f'{REPO_API}/commits/{sha}/statuses')
        except Exception:
            continue
        latest = {}
        for s in st:  # הרשימה מהחדש לישן: הראשון לכל פרויקט הוא המצב העדכני
            ctx = s.get('context') or ''
            if 'vercel' in ctx.lower() and ctx not in latest:
                latest[ctx] = s.get('state')
        if not latest or 'pending' in latest.values():
            continue
        bad = [c for c, v in latest.items() if v != 'success']
        if bad:
            say('בנייה שלא הצליחה: ' + ', '.join(f'{c} ({latest[c]})' for c in bad))
        return 'success' if any(v == 'success' for v in latest.values()) else 'failure'
    return 'timeout'


def build_once(dry):
    """ריצה אחת על עותק נקי מהגרסה החיה. מחזיר (מצב, חדשים באתר, התור אחרי)"""
    base = prepare_worktree()
    say(f'הגרסה החיה: {base}')
    before = items_of(git('show', 'HEAD:status/status.json', cwd=WT, check=False).stdout)
    cmd = [sys.executable, os.path.join(WT, 'tools', 'build_status.py')] + (['--dry'] if dry else [])
    r = subprocess.run(cmd, cwd=WT, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
    for ln in (r.stdout or '').strip().splitlines():
        say('  ' + ln)
    if r.returncode != 0:
        say('הכלי build_status.py נכשל: ' + (r.stderr or '').strip()[-800:])
        return 'fail', [], []
    if dry:
        return 'dry', [], []
    paths = changed_paths()
    if not paths:
        return 'same', [], []
    bad = [p for p in paths if p not in ALLOWED_FILES and not p.startswith(ALLOWED_DIRS)]
    if bad:
        say('עצרתי בלי לשמור: השתנו קבצים שלא שייכים לסטטוס: ' + ', '.join(bad[:10]))
        return 'fail', [], []
    after = items_of(read_wt('status/status.json'))
    queue = list(items_of(read_wt('status/queue/queue.json')).values())
    new = [after[i] for i in after if i not in before]
    names = ', '.join((it.get('hook') or it.get('title') or it['id'])[:40] for it in new)
    parts = []
    if new:
        parts.append(f'{len(new)} סרטונים חדשים באתר ({names})')
    parts.append(f'{len(queue)} מוכנים מראש לשעת הסטטוס')
    title = 'הסטטוס שלנו: ' + ', '.join(parts)
    msg = (title + '\n\nנבנה אוטומטית על ידי tools/prepare_status.py. הפרסום עצמו בשעת הסטטוס: '
           '.github/workflows/status-publish.yml.\nבאישור יהודה מ-15.12.2026.\n\n'
           'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
    git(*BOT, 'add', '-A', '--', 'status', 'mimushim-status.html', 'mimushim.html', 'sitemap.xml', cwd=WT)
    git(*BOT, 'commit', '-q', '-m', msg, cwd=WT)
    push = git('-c', 'http.postBuffer=157286400', 'push', 'origin', 'HEAD:main', cwd=WT, check=False)
    if push.returncode != 0:
        say('הדחיפה נדחתה (כנראה הענן פרסם בדיוק עכשיו). מתחיל מחדש מהגרסה העדכנית.')
        return 'retry', [], []
    say('נשמר ונדחף ל-main: ' + git('rev-parse', '--short', 'HEAD', cwd=WT).stdout.strip() + '. ' + title)
    return 'pushed', new, queue


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    for _ in range(3):
        state, new, queue = build_once(a.dry)
        if state != 'retry':
            break
    if state == 'dry':
        say('בדיקה בלבד: לא נשמר ולא הועלה כלום.')
        return True
    if state == 'same':
        say('לא השתנה כלום: התור כבר מוכן, ואין סרטון חדש.')
        return True
    if state != 'pushed':
        return False

    sha = git('rev-parse', 'HEAD', cwd=WT).stdout.strip()
    vstate = wait_for_vercel(sha)
    if vstate != 'success':
        say(f'הבנייה ב-Vercel לא הצליחה (מצב: {vstate}). האתר החי נשאר בגרסה הקודמת.')
        return False
    say('הבנייה ב-Vercel הצליחה.')
    if queue:
        last = max(q['publishAt'] for q in queue)[:16].replace('T', ' ')
        say(f'התור מוכן עד {last}. מה שבתור יתפרסם לבד בשעת הסטטוס, גם כשהמחשב כבוי.')

    live = {}
    for _ in range(8):
        try:
            live = items_of(json.dumps(get_json(f'{SITE}/status/status.json?n={int(time.time())}')))
        except Exception:
            live = {}
        if all(it['id'] in live for it in new):
            break
        time.sleep(15)
    missing = [it['id'] for it in new if it['id'] not in live]
    if missing:
        say('אזהרה: באתר החי עוד לא מופיעים: ' + ', '.join(missing))
        return False
    for it in new:
        say(f'באתר החי: {SITE}/status/{it["id"]} · ' + (it.get('hook') or it.get('title') or '')[:60])
    git('fetch', 'origin', check=False)
    return True


if __name__ == '__main__':
    ok = False
    try:
        ok = main()
    except Exception as ex:
        say('שגיאה: ' + str(ex))
    write_log(ok)
    sys.exit(0 if ok else 1)
