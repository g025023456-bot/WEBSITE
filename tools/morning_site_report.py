# -*- coding: utf-8 -*-
"""
הודעת הבוקר של האתר (בקשת יהודה, 15.12.2026: "כל בוקר לשלוח הודעה קצרה, ומה שנכנס לאתר בלילה,
פלוס לידים חדשים שהגיעו מהאתר").

הסקריפט מכין את החלק של האתר. את הלידים קוראת המשימה המתוזמנת "site-morning-report" בדפדפן,
משני הגיליונות (לידים מהאתר · פניות עמותה וניוזלטר), מאותה שעה שהסקריפט מדפיס בשורה SINCE_SHEETS.

הרצה:  python tools/morning_site_report.py          מדפיס את הדוח. לא משנה כלום.
        python tools/morning_site_report.py --done   אחרי שההודעה נשלחה: הבוקר הבא יספור מעכשיו.

קורא רק: את הגרסה החיה ב-GitHub (origin/main), את האתר החי, ואת רשימת ההרצות של הפרסום בענן.
"""
import json, os, subprocess, datetime, urllib.request, urllib.parse, argparse
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, '.claude', 'morning-report.json')
REPO_API = 'https://api.github.com/repos/g025023456-bot/WEBSITE'
SITE = 'https://www.ho-me.org.il'
TZ = ZoneInfo('Asia/Jerusalem')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8')
QUIET = ('הסטטוס שלנו: ',)   # שמירות אוטומטיות של הסטטוס מדווחות בנפרד, לא ברשימת "עוד עדכונים"


def git(*args):
    r = subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=ENV)
    return r.stdout if r.returncode == 0 else ''


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'morning-site-report', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def items(text):
    try:
        return json.loads(text).get('items', [])
    except Exception:
        return []


def when(iso):
    return datetime.datetime.fromisoformat(iso).astimezone(TZ)


def short(it, n=60):
    t = it.get('hook') or it.get('title') or it['id']
    if it.get('kind') == 'ski':
        t = 'סקי למתחילים, ' + ('טריילר' if it.get('ep') == 0 else f'פרק {it.get("ep")}: {it.get("title")}')
    return t if len(t) <= n else t[:n - 1] + '…'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--done', action='store_true')
    a = ap.parse_args()
    now = datetime.datetime.now(TZ)
    if a.done:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump({'last': now.isoformat(timespec='seconds')}, open(STATE, 'w', encoding='utf-8'))
        print('נשמר: הבוקר הבא יספור מ-' + now.strftime('%d.%m %H:%M'))
        return

    since = now - datetime.timedelta(hours=24)
    if os.path.exists(STATE):
        try:
            since = when(json.load(open(STATE, encoding='utf-8'))['last'])
        except Exception:
            pass
    print(f'SINCE={since.isoformat(timespec="seconds")}')
    print(f'SINCE_SHEETS={since.strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'מאז: {since.strftime("%d.%m %H:%M")}')

    git('fetch', '-q', 'origin', 'main')
    data = items(git('show', 'origin/main:status/status.json'))
    qtext = git('show', 'origin/main:status/queue/queue.json')
    queue = items(qtext)
    try:
        paused = json.loads(qtext).get('paused', '')
    except Exception:
        paused = ''
    try:
        live = {i['id'] for i in items(json.dumps(get_json(f'{SITE}/status/status.json?n={int(now.timestamp())}')))}
    except Exception:
        live = None

    # 1. סרטונים שנכנסו לאתר
    new = [i for i in data if i.get('publishedAt') and when(i['publishedAt']) >= since]
    new.sort(key=lambda i: i['publishedAt'])
    print(f'\n[סרטונים שנכנסו לאתר: {len(new)}]')
    for i in new:
        mark = '' if live is None else (' ✓ באתר' if i['id'] in live else ' ⚠ עוד לא באתר החי')
        print(f'- {when(i["publishedAt"]).strftime("%d.%m %H:%M")} · {short(i)} · {SITE}/status/{i["id"]}{mark}')

    # 2. עדכונים אחרים באתר (שמירות ל-main, בלי השמירות האוטומטיות של הסטטוס)
    log = git('log', 'origin/main', f'--since={since.isoformat()}', '--no-merges', '--format=%an\t%s')
    other = [l.split('\t', 1) for l in log.splitlines() if '\t' in l]
    other = [(an, s) for an, s in other if not s.startswith(QUIET)]
    nl = [s for an, s in other if 'ניוזלטר' in s or 'גיליון' in s]
    print(f'\n[עוד עדכונים באתר: {len(other)}]')
    for an, s in other[:6]:
        print(f'- {s[:90]}')
    if nl:
        print(f'(מתוכם {len(nl)} של הניוזלטר)')

    # 3. התור: מה יעלה בהמשך, ועד מתי מוכן
    if paused and not queue:
        print('\n[ההעלאה האוטומטית עצורה לבקשת יהודה, עד שהסרטונים יסודרו]')
    else:
        print(f'\n[מוכנים מראש, יעלו לבד בשעת הסטטוס: {len(queue)}]')
    late = [q for q in queue if when(q['publishAt']) < now - datetime.timedelta(minutes=45)]
    for q in late:
        print(f'- ⚠ היה אמור לעלות ב-{when(q["publishAt"]).strftime("%d.%m %H:%M")} ועוד לא עלה: {short(q)}')
    upcoming = [q for q in queue if q not in late]
    for q in upcoming[:3]:
        print(f'- {when(q["publishAt"]).strftime("%d.%m %H:%M")} · {short(q)}')
    if queue:
        last = max(when(q['publishAt']) for q in queue)
        days = (last.date() - now.date()).days
        print(f'מוכן עד {last.strftime("%d.%m")}' + (' · ⚠ פחות מיומיים קדימה: המחשב צריך להיות דלוק כדי להכין עוד' if days < 2 else ''))
    elif not paused:
        print('⚠ התור ריק: אין סרטון שמוכן לעלות לבד')

    # 4. הפרסום בענן: האם רץ בלי תקלות
    try:
        runs = get_json(f'{REPO_API}/actions/workflows/status-publish.yml/runs?per_page=100'
                        '&created=' + urllib.parse.quote('>=' + since.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
        rs = runs.get('workflow_runs', [])
        bad = [r for r in rs if r.get('conclusion') not in (None, 'success', 'skipped', 'cancelled')]
        print(f'\n[הפרסום בענן: {len(rs)} בדיקות' + (f', ⚠ {len(bad)} נכשלו' if bad else ', בלי תקלות') + ']')
        for r in bad[:3]:
            print(f'- נכשל: {r.get("html_url")}')
    except Exception as ex:
        print(f'\n[הפרסום בענן: לא הצלחתי לבדוק ({ex})]')


if __name__ == '__main__':
    main()
