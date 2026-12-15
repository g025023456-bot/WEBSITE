# -*- coding: utf-8 -*-
"""
עדכון לילי של "הסטטוס שלנו" באתר מימושים.
באישור יהודה (15.12.2026, "כן, כל לילה"): פעם בלילה מוסיפים לאתר החי את הסרטונים שעלו לסטטוס.

הרצה:  python tools/nightly_status.py          (עדכון מלא, כולל העלאה לאתר החי)
        python tools/nightly_status.py --dry    (רק מראה מה נמצא, בלי לשמור ובלי להעלות)

מה הסקריפט עושה, לפי הסדר:
1. מכין עותק עבודה נפרד של האתר (git worktree) בתיקייה .claude/nightly, מהגרסה החיה (origin/main).
   כך העבודה הלילית לא נוגעת בתיקייה הרגילה של האתר, גם אם יש בה עבודה באמצע.
2. מריץ שם את tools/build_status.py (ffmpeg על ליבה אחת ובעדיפות נמוכה).
3. אם אין סרטון חדש, עוצר.
4. בודק שהשתנו רק קבצים של הסטטוס. אם השתנה משהו אחר, עוצר בלי לשמור.
5. שומר (commit) בשם g025023456-bot ודוחף ל-main. Vercel מעלה לבד.
6. מחכה שהבנייה ב-Vercel תסתיים, ובודק שהסרטונים החדשים מופיעים באתר החי.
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
    req = urllib.request.Request(url, headers={'User-Agent': 'nightly-status', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def write_log(ok):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    stamp = datetime.datetime.now().strftime('%d.%m.%Y %H:%M')
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'\n===== {stamp} · {"הצליח" if ok else "נכשל"} =====\n' + '\n'.join(lines) + '\n')


def prepare_worktree():
    git('fetch', 'origin', 'main')
    if not os.path.exists(os.path.join(WT, '.git')):
        git('worktree', 'prune')
        git('worktree', 'add', '--detach', WT, 'origin/main')
        say('הוכן עותק עבודה לילי חדש.')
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    base = prepare_worktree()
    say(f'הגרסה החיה לפני העדכון: {base}')
    before = items_of(git('show', 'HEAD:status/status.json', cwd=WT, check=False).stdout)

    cmd = [sys.executable, os.path.join(WT, 'tools', 'build_status.py')] + (['--dry'] if a.dry else [])
    r = subprocess.run(cmd, cwd=WT, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
    for ln in (r.stdout or '').strip().splitlines():
        say('  ' + ln)
    if r.returncode != 0:
        say('הכלי build_status.py נכשל: ' + (r.stderr or '').strip()[-800:])
        return False
    if a.dry:
        say('בדיקה בלבד: לא נשמר ולא הועלה כלום.')
        return True

    paths = changed_paths()
    if not paths:
        say('אין סרטונים חדשים. האתר לא השתנה.')
        return True
    bad = [p for p in paths if p not in ALLOWED_FILES and not p.startswith(ALLOWED_DIRS)]
    if bad:
        say('עצרתי בלי לשמור: השתנו קבצים שלא שייכים לסטטוס: ' + ', '.join(bad[:10]))
        return False

    after = items_of(open(os.path.join(WT, 'status', 'status.json'), encoding='utf-8').read())
    new = [after[i] for i in after if i not in before]
    if not new:
        say('השתנו רק קבצי עיצוב של הדף, בלי סרטון חדש. שומר בכל זאת.')
    names = ', '.join((it.get('hook') or it.get('title') or it['id'])[:40] for it in new)
    title = f'הסטטוס שלנו: עדכון לילי, {len(new)} סרטונים חדשים' + (f' ({names})' if names else '')
    msg = title + '\n\nנבנה אוטומטית על ידי tools/nightly_status.py, באישור יהודה מ-15.12.2026.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'
    git(*BOT, 'add', '-A', '--', 'status', 'mimushim-status.html', 'mimushim.html', 'sitemap.xml', cwd=WT)
    git(*BOT, 'commit', '-q', '-m', msg, cwd=WT)

    push = git('-c', 'http.postBuffer=157286400', 'push', 'origin', 'HEAD:main', cwd=WT, check=False)
    if push.returncode != 0:
        say('הדחיפה נדחתה (כנראה מישהו שמר בינתיים). מנסה שוב על הגרסה העדכנית.')
        git('fetch', 'origin', 'main', cwd=WT)
        rb = git(*BOT, 'rebase', 'origin/main', cwd=WT, check=False)
        if rb.returncode != 0:
            git('rebase', '--abort', cwd=WT, check=False)
            say('לא הצלחתי לחבר את העדכון לגרסה החדשה. לא הועלה כלום.')
            return False
        git('-c', 'http.postBuffer=157286400', 'push', 'origin', 'HEAD:main', cwd=WT)
    sha = git('rev-parse', 'HEAD', cwd=WT).stdout.strip()
    say(f'נשמר ונדחף ל-main: {sha[:7]}. {title}')

    state = wait_for_vercel(sha)
    if state != 'success':
        say(f'הבנייה ב-Vercel לא הצליחה (מצב: {state}). האתר החי נשאר בגרסה הקודמת.')
        return False
    say('הבנייה ב-Vercel הצליחה.')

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
