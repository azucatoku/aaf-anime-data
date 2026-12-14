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
# Pages about one work on Korean services. A search page or a front page proves nothing.
OFFICIAL={**LOCAL_SITES,'watcha.com':('/contents/','/ko/contents/'),'www.netflix.com':('/title/','/kr/title/'),'laftel.net':'/item/',
          'help.laftel.net':'/hc/','www.primevideo.com':'/detail/','www.aniboxtv.com':'/schedule/','www.anionetv.com':'/schedule/',
          'www.megabox.co.kr':'/movie-detail','www.cgv.co.kr':('/movies/','/cnm/'),'cgv.co.kr':('/movies/','/cnm/'),'www.lottecinema.co.kr':'/NLCHS/Movie/'}

def check_link(link):
    if not re.fullmatch(r'https?://[^\s/|]+\.[^\s/|]+(/[^\s|]*)?',link or ''):raise ValueError('https://로 시작하는 근거 링크를 적으세요: '+str(link))
    return link

def grade(link):
    """A: Korean broadcaster or licensed service. B: public institution. C: everything else."""
    url=urlsplit(link)
    if url.path.startswith(OFFICIAL.get(url.netloc,'\n')):return 'A'
    return 'B' if url.netloc in INSTITUTIONS|{'www.kobis.or.kr'} else 'C'

def titles():
    with TITLES.open(encoding='utf8',newline='') as f:entries=list(csv.DictReader(f,delimiter='\t'))
    for n,r in enumerate(entries,2):
        if (list(r)!=COLUMNS or None in r.values() or not re.fullmatch('AN-[a-f0-9]{18}',r['id']) or not r['ko'].strip()
            or r['grade'] not in ('A','B','C')):
            raise ValueError(f'rules/titles.tsv {n}번째 줄이 잘못됐습니다')
        check_link(r['link'])
    if len({r['id'] for r in entries})!=len(entries):raise ValueError('rules/titles.tsv에 같은 작품이 두 번 있습니다')
    return entries

def set_title(id,ko,link):
    ko=ko.strip()
    if not ko or re.search(r'[\t\n|]',ko):raise ValueError('한국어 제목을 확인하세요')
    entries={r['id']:r for r in titles()}
    entries[id]=dict(id=id,ko=ko,grade=grade(check_link(link)),link=link)
    with TITLES.open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,COLUMNS,delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(entries[w] for w in sorted(entries))

def rebuild(id,change):
    """Change the rules, rebuild and test. On any failure every file goes back to what it was."""
    before=read(ROOT/'manifest.json')['as_of']
    saved={p:p.read_bytes() for p in (WORKS,TITLES,build.DATA,build.SERIES)}
    try:
        change()
        build.index(max(datetime.now(JST).date().isoformat(),before))
        r=next((r for r in rows() if r['id']==id),None)
        if not r:raise ValueError('이미 있는 작품과 같은 것으로 합쳐집니다: '+read(ROOT/'data/redirects.json').get(id,id))
        test=subprocess.run([sys.executable,'-X','utf8','test_catalog.py'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
        if test.returncode:raise ValueError('검사에서 막혔습니다\n'+test.stderr[-1500:])
        return r
    except BaseException:
        for path,blob in saved.items():path.write_bytes(blob)
        build.index(before)
        print('고치기 전으로 되돌렸습니다.',file=sys.stderr)
        raise

def title(id,ko,link):
    from aaf import record
    old=record(id)
    r=rebuild(old['id'],lambda:set_title(old['id'],ko,link))
    return f"{r['id']} {r['original']}\n{old['ko'] or '(비어 있음)'} → {r['ko']} (등급 {r['grades']['ko']})"

def add(original,date,format,link,ko=None,ko_link=None,new=False):
    original=original.strip()
    if not original:raise ValueError('일본어 원제를 적으세요')
    if format not in FORMATS:raise ValueError('format은 다음 중 하나입니다: '+', '.join(FORMATS))
    if not re.fullmatch(r'\d{4}-\d\d(-\d\d)?',date):raise ValueError('date는 2026-11-20 또는 2026-11처럼 적으세요')
    datetime.strptime(date+'-01' if len(date)==7 else date,'%Y-%m-%d')
    if date>datetime.now(JST).date().isoformat():raise ValueError('아직 공개 전인 작품입니다. TV 작품은 공개 뒤 자동으로 들어옵니다')
    check_link(link)
    if bool(ko)!=bool(ko_link):raise ValueError('--ko와 --ko-link는 함께 적으세요. 제목을 확인한 주소가 없으면 둘 다 빼세요')
    with (ROOT/'data/excluded.tsv').open(encoding='utf8',newline='') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if (norm(r['original']),r['year'],r['format'])==(norm(original),date[:4],format):raise ValueError(f"목록에서 일부러 뺀 작품입니다: {r['id']} ({r['reason']})")
    same=[r for r in rows() if norm(original) in map(norm,[r['original'],*r['other_titles']]) and r['year']==int(date[:4])]
    names=', '.join(f"{r['id']} {r['ko'] or r['original']} ({r['format']})" for r in same)
    if not new and any(r['format']==format or r['format'] not in FORMATS for r in same):
        raise ValueError(f'이미 있습니다: {names}\n같은 작품이 아니라면 --new를 붙여 다시 하세요')
    checked=read(ROOT/'upstream.json')['checked']
    if any(norm(original)==norm(i['title']) and build.FORMAT[i['type']]==format and i['begin'][:4]==date[:4] and i['begin'][:10]>=checked for i in read(build.BG/'bangumi-ko.json')['items']):
        raise ValueError('넣지 않아도 됩니다. 다음 자동 갱신 때 들어오는 작품입니다')
    id='AN-'+sha(f'AAF/{norm(original)}/{format}/{date}'.encode())[:18]
    def change():
        rules=read(WORKS)
        rules['additions'].append(dict(date=date,format=format,id=id,original=original,refs=[link]))
        build.write(WORKS,json.dumps(rules,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
        if ko:set_title(id,ko,ko_link)
    r=rebuild(id,change)
    return (f"{r['id']} {r['original']}\n{r['ko'] or '(한국어 제목 없음)'} · {r['format']} · {r['date']} · {r['quarter']}"
            +(f'\n제목이 같은 다른 작품도 있습니다: {names}' if same else ''))
