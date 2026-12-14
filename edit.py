"""Add one work or correct one Korean title, then rebuild and test. Used by `python aaf.py add` and `title`."""
import csv,json,re,subprocess,sys
from datetime import datetime
from urllib.parse import urlsplit
import build
from build import ROOT,JST,norm,read,rows,sha
from fields import INSTITUTIONS,LOCAL_SITES

WORKS=ROOT/'rules/reviewed.json'
TITLES=ROOT/'rules/titles.tsv'
COLUMNS=['id','ko','grade','link']
FORMATS=['TVA','극장판','OVA','ONA','TV 스페셜']
OFFICIAL={**LOCAL_SITES,'watcha.com':'/','www.netflix.com':'/','laftel.net':'/','help.laftel.net':'/','www.primevideo.com':'/',
          'www.aniboxtv.com':'/','www.anionetv.com':'/'}

def check_link(link):
    if not re.fullmatch(r'https?://[^\s|]+\.[^\s|]+',link or ''):raise ValueError('https://로 시작하는 근거 링크를 적으세요: '+str(link))
    return link

def grade(link):
    """A: Korean broadcaster or licensed service. B: public institution. C: everything else."""
    url=urlsplit(link)
    if url.path.startswith(OFFICIAL.get(url.netloc,'\n')):return 'A'
    return 'B' if url.netloc in INSTITUTIONS|{'www.kobis.or.kr'} else 'C'

def titles():
    with TITLES.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))

def set_title(id,ko,link):
    ko=ko.strip()
    if not ko or re.search(r'[\t\n|]',ko):raise ValueError('한국어 제목을 확인하세요')
    entries={r['id']:r for r in titles()}
    entries[id]=dict(id=id,ko=ko,grade=grade(check_link(link)),link=link)
    build.write(TITLES,'\n'.join('\t'.join(r[k] for k in COLUMNS) for r in [dict(zip(COLUMNS,COLUMNS)),*(entries[w] for w in sorted(entries))])+'\n')

def rebuild(id,changed):
    """Rebuild and test. On any failure put the rule files back, so a mistake leaves nothing behind."""
    today=max(datetime.now(JST).date().isoformat(),read(ROOT/'manifest.json')['as_of'])
    before=read(ROOT/'manifest.json')['as_of']
    try:
        build.index(today)
        r=next((r for r in rows() if r['id']==id),None)
        if not r:raise ValueError('이미 있는 작품과 같은 것으로 합쳐집니다: '+read(ROOT/'data/redirects.json').get(id,id))
        test=subprocess.run([sys.executable,'-X','utf8','test_catalog.py'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
        if test.returncode:raise ValueError('검사에서 막혔습니다\n'+test.stderr[-1500:])
        return r
    except BaseException:
        for path,text in changed.items():build.write(path,text)
        build.index(before)
        print('고치기 전으로 되돌렸습니다.',file=sys.stderr)
        raise

def title(id,ko,link):
    from aaf import record
    old=record(id)
    saved={TITLES:TITLES.read_text(encoding='utf8')}
    set_title(old['id'],ko,link)
    r=rebuild(old['id'],saved)
    return f"{r['id']} {r['original']}\n{old['ko'] or '(비어 있음)'} → {r['ko']} (등급 {r['grades']['ko']})"

def add(original,date,format,link,ko=None,ko_link=None):
    original=original.strip()
    if not original:raise ValueError('일본어 원제를 적으세요')
    if format not in FORMATS:raise ValueError('format은 다음 중 하나입니다: '+', '.join(FORMATS))
    if not re.fullmatch(r'\d{4}-\d\d(-\d\d)?',date):raise ValueError('date는 2026-11-20 또는 2026-11처럼 적으세요')
    datetime.strptime(date+'-01' if len(date)==7 else date,'%Y-%m-%d')
    if date>datetime.now(JST).date().isoformat():raise ValueError('아직 공개 전인 작품입니다. TV 작품은 공개 뒤 자동으로 들어옵니다')
    same=[r for r in rows() if norm(original) in map(norm,[r['original'],*r['other_titles']]) and r['year']==int(date[:4])]
    if same:raise ValueError('이미 있습니다: '+', '.join(f"{r['id']} {r['ko'] or r['original']} ({r['format']})" for r in same))
    id='AN-'+sha(f'AAF/{norm(original)}/{format}/{date}'.encode())[:18]
    saved={p:p.read_text(encoding='utf8') for p in (WORKS,TITLES)}
    rules=read(WORKS)
    rules['additions'].append(dict(date=date,format=format,id=id,original=original,refs=[check_link(link)]))
    if ko:set_title(id,ko,ko_link or link)
    build.write(WORKS,json.dumps(rules,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    r=rebuild(id,saved)
    return f"{r['id']} {r['original']}\n{r['ko'] or '(한국어 제목 없음)'} · {r['format']} · {r['date']} · {r['quarter']}"
