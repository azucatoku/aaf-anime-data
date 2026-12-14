"""Build public indexes and check the quarterly feed. Python 3.11+, standard library."""
import argparse,csv,hashlib,json,os,re,unicodedata
from pathlib import Path
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta,timezone
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data/catalog.jsonl'
SOURCE=ROOT/'data/source.jsonl'
SERIES=ROOT/'data/series-ids.tsv'
BG=ROOT/'bangumi'
REPO='https://github.com/bangumi-data/bangumi-data'
RAW='https://raw.githubusercontent.com/azucatoku/aaf-anime-data/main'
FORMAT={'tv':'TVA','web':'ONA','movie':'극장판','ova':'OVA'}
JST=timezone(timedelta(hours=9))
def read(path):return json.loads(path.read_bytes())
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(t):return re.sub(r'\s+','',unicodedata.normalize('NFKC',t).casefold())
def review_hint(r):
    """Research hints based on title tokens, never a format or identity decision."""
    title=norm(r['original'])
    if title.startswith('みんなのうた'):return '프로그램과 개별 곡명'
    if re.search(r'総集|特別|スペシャル|セレクション|ダイジェスト|special|[\[「(]sp\b',title):
        return '본편과 특별 편성 구분'
    if re.search(r'第?\d+(?:期|シリーズ|シーズン)|season\d+|シーズン\d+',title):
        return '원판과 국내 기수 대조'
    if r['listing']=='review' or not r['date']:return '판본과 공개 시점'
    return '판본별 국내 사용례'
def version(t):
    if not re.fullmatch(r'v\d+\.\d+\.\d+',t):raise ValueError('Missing or unexpected upstream version')
    return tuple(map(int,t[1:].split('.')))
def write(p,text):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.part')
    tmp.write_text(text,encoding='utf-8',newline='\n')
    tmp.replace(p)
def table(p,fields,values,sep=','):
    p.parent.mkdir(parents=True,exist_ok=True)
    def safe(t):
        value=' | '.join(t) if isinstance(t,list) else str(t or '')
        return "'"+value if value.lstrip().startswith(('=','+','@','-')) else value
    with p.open('w',encoding='utf-8-sig' if sep==',' else 'utf-8',newline='') as out:
        w=csv.writer(out,delimiter=sep,lineterminator='\n')
        w.writerow(fields)
        for row in values:w.writerow([safe(v) for v in row])
def rows(path=DATA):
    with path.open(encoding='utf8') as stream:
        for line in stream:yield json.loads(line)

def appearances(r):
    if r['quarter']:yield r['quarter'],r['listing']
    for mode in ('continuing','resumed','estimated'):
        for q in r[mode]:yield q,mode

def summary(r):
    return {k:r[k] for k in ('id','year','date','format','ko','original','series_id','series_name','listing')}

def series_ids():
    """Every series ID ever published and the work that keeps it. Rows are only added."""
    with SERIES.open(encoding='utf8',newline='') as f:return {r['id']:r['work'] for r in csv.DictReader(f,delimiter='\t')}

def index(asof):
    date.fromisoformat(asof)
    from enrich import enrich
    raw=list(rows(SOURCE))
    known={w:r['series_id'] for r in rows() for w in (r['id'],*r['merged_ids'])}
    anchors=series_ids()
    records,redirects,why,review,groups,excluded=enrich(raw,read(BG/'bangumi-ko.json'),read(BG/'ko-overlay.json'),asof,anchors,known)
    from studios import normalize_studios
    normalize_studios(records)
    columns='id reason source_id year date format original ko refs'.split()
    table(ROOT/'data/excluded.tsv',columns,([excluded[w][k] for k in columns] for w in sorted(excluded)),'\t')
    write(DATA,''.join(dump(r)+'\n' for r in records))
    write(ROOT/'data/redirects.json',dump(redirects)+'\n')
    table(SERIES,['id','work'],anchors.items(),'\t')
    table(ROOT/'data/merges.tsv',['old_id','canonical_id','basis'],([a,b,why[a]] for a,b in sorted(redirects.items())),'\t')
    table(ROOT/'data/review.tsv',['date','format','title','reason','ids'],(v[:4]+[v[4:]] for v in review),'\t')
    quarters=defaultdict(list)
    families=defaultdict(dict)
    aliases=[]
    for group in groups.values():
        sid=group[0]['series_id']
        if sid in families[sid[3:5]]:raise ValueError('Two series share '+sid)
        families[sid[3:5]][sid]=[summary(r) for r in group]
        terms=sorted({term for r in group for term in r['search_aliases']})
        if terms:aliases.append([sid,group[0]['series_name'],len(group),terms])
    current={r['id']:r['series_id'] for r in records}
    for sid,w in anchors.items():
        target=current.get(redirects.get(w,w))
        if target!=sid:families[sid[3:5]][sid]=dict(id=sid,redirect=target) if target else dict(id=sid,excluded=excluded[w]['reason'])
    table(ROOT/'index/aliases.tsv',['series_id','series_name','works','search_aliases'],sorted(aliases),'\t')
    for prefix in (f'{i:02x}' for i in range(256)):
        write(ROOT/f'index/series/{prefix}.json',dump(families[prefix])+'\n')
    for r in records:
        for q,status in appearances(r):
            quarters[q].append([status,r['format'],r['id'],r['ko'],r['original'],r['series_name'],r['search_aliases'],r['edition'].get('ko_proposal')])
    for q,items in quarters.items():
        table(ROOT/f'index/quarters/{q}.tsv',['status','format','id','ko','original','series_name','search_aliases','ko_proposal'],items,'\t')
    byyear=defaultdict(list);buckets=defaultdict(list)
    for r in records:
        if not re.fullmatch(r'AN-[a-f0-9]{18}',r['id']) or not 1800<=r['year']<=int(asof[:4]):raise ValueError('Bad identifier/year')
        byyear[r['year']].append(r)
        buckets[r['id'][3:6]].append(r)
    # One small object per prefix, so an assistant can fetch a work without the whole catalog.
    for old,target in redirects.items():
        buckets[old[3:6]].append(dict(id=old,redirect=target))
    for w,part in read(ROOT/'rules/parts.json').items():
        target=redirects.get(part['target'],part['target'])
        if target in current:buckets[w[3:6]].append(dict(id=w,redirect=target))
    for w,item in excluded.items():
        buckets[w[3:6]].append(dict(id=w,excluded=item['reason']))
    for prefix,items in buckets.items():
        write(ROOT/f'index/works/{prefix}.json',dump({r['id']:r for r in items})+'\n')
    for year,items in byyear.items():
        fields='id format ko original aliases related_ko english series_id series_name search_aliases other_titles'.split()
        table(ROOT/f'index/years/{year}.tsv',fields+['ko_proposal'],([r[f] for f in fields]+[r['edition'].get('ko_proposal')] for r in items),'\t')
    for folder,expected in [('works',buckets),('years',byyear),('quarters',quarters)]:
        allowed={str(v) for v in expected}
        for p in (ROOT/'index'/folder).iterdir():
            if p.stem not in allowed and p.suffix==('.json' if folder=='works' else '.tsv'):p.unlink()
    keys=['id','year','date','format','detail','ko','aliases','original','english','studios','committee','companies','genres','subgenres','themes','release_status','country_status']
    keys+='series_id series_name series_size search_aliases merged_ids quarter listing broadcast_day continuing resumed estimated'.split()
    table(DATA.with_suffix('.csv'),'작품ID 연도 기준일자 형식 세부유형 한국어명 한국어별칭 원제 영어명 애니메이션제작 제작위원회 제작관련사 장르 세부장르 소재 공개상태 제작국판정 시리즈ID 시리즈검색명 시리즈작품수 검색별칭 통합된ID 시작분기 분류 방송사편성일 계속방영분기 재개분기 편성추정분기 한국어근거등급 원자료 한국어근거 제작근거 장르근거 애니메이션제작근거등급 장르근거등급 한국어임시안'.split(),
          ([r[k] for k in keys]+[r['grades']['ko']]+[r['sources'][k] for k in ('work','ko','credits','genres')]
           +[r['grades'].get('studios'),r['grades'].get('genres'),r['edition'].get('ko_proposal')] for r in records))
    meta=read(BG/'ko-overlay.json')['meta']
    files=['data/catalog.jsonl','data/catalog.csv','bangumi/bangumi-ko.json','bangumi/ko-overlay.json']
    files+=['data/source.jsonl','data/redirects.json','data/series-ids.tsv','data/merges.tsv','data/review.tsv','rules/lookup.json','rules/names.txt','rules/reviewed.json','rules/parts.json','index/aliases.tsv']
    from fields import coverage
    pending=sorted((r for r in records if r['year']>=2000 and not r['ko']),
                   key=lambda r:(r['format']!='TVA',-r['year'],r['format'],r['date'] or '',r['id']))
    table(ROOT/'data/ko-review.csv','작품ID 연도 기준일자 형식 원제 한국어임시안 영문명 원자료ID 원자료 제작국판정 공개상태 확인사항'.split(),
          ([r['id'],r['year'],r['date'],r['format'],r['original'],r['edition'].get('ko_proposal'),
            r['english'],r['sources']['records'],r['sources']['work'],r['country_status'],r['release_status'],
            review_hint(r)] for r in pending))
    files.append('data/ko-review.csv')
    write(ROOT/'data/coverage.json',json.dumps(coverage(records,asof),indent=2,ensure_ascii=False,sort_keys=True)+'\n')
    files+=['rules/ko-proposals.json','rules/ko-preferences.json','data/coverage.json','rules/fields.json','rules/genre-aliases.csv','rules/source-priority.csv']
    files+=['rules/curation.json','rules/titles.tsv','data/excluded.tsv']
    files+=['rules/families.tsv','rules/editions.json','rules/studios.tsv']
    report=dict(schema='2.8',coverage='data/coverage.json',brand='A.A.F',as_of=asof,upstream=meta['upstream'],
        source_rows=len(raw),additions=len(records)+len(redirects)+len(excluded)-len(raw),
        excluded=len(excluded),excluded_works=dict(Counter(r['reason'] for w,r in excluded.items() if w==r['source_id'])),
        merged=len(redirects),needs_review=len(review),
        families=sum(len(g)>1 for g in groups.values()),linked=sum(len(g) for g in groups.values() if len(g)>1),
        alias_rules=sum(bool(x) and not x.startswith('#') for x in (ROOT/'rules/names.txt').read_text(encoding='utf8').splitlines()),
        alias_records=sum(bool(r['search_aliases']) for r in records),parts=sum(len(r['parts']) for r in records),
        tv_periods=dict(Counter(w['quality'] for r in records for w in r['windows'])),
        series_index='index/series/{first_2_hex_after_AS-}.json',quarter_index='index/quarters/{YYYYQn}.tsv',
        quarters={q:dict(Counter(i[0] for i in items)) for q,items in quarters.items()},
        rows=len(records),years={str(k):len(v) for k,v in byyear.items()},
        since2000=sum(r['year']>=2000 for r in records),ko=sum(bool(r['ko']) for r in records),
        studios=sum(bool(r['studios']) for r in records),genres=sum(bool(r['genres']) for r in records),
        feed_rows=meta['exported'],feed_ko=meta['translated'],feed_grades=meta['grades'],
        raw=RAW,guide='AI.md',year_index='index/years/{year}.tsv',work_index='index/works/{first_3_hex_after_AN-}.json',
        sha256={f:sha((ROOT/f).read_bytes()) for f in files})
    write(ROOT/'manifest.json',json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
    print(asof,report['upstream'],report['rows'],report['ko'])

def upstream_rows(source):
    base=[]
    for it in source['items']:
        title=it['title']
        if not title.strip() or it['type'] not in FORMAT:raise ValueError('Review upstream format')
        stamp=datetime.fromisoformat(it['begin'])
        if not stamp.tzinfo:raise ValueError('Naive upstream date')
        day=stamp.astimezone(JST).date().isoformat()
        key='title:'+sha(norm(title).encode())[:18]
        for p in ('bangumi','mal','anidb','aniList'):
            ids=sorted({str(s['id']) for s in it['sites'] if s['site']==p})
            if ids:
                key=p+':'+','.join(ids)
                break
        base.append((key,day,it))
    counts=Counter(k for k,day,it in base)
    for n,(k,day,it) in enumerate(base,1):
        if it['lang']!='ja':continue
        if counts[k]>1:
            k+=':'+sha((norm(it['title'])+FORMAT[it['type']]+day+it['lang']).encode())[:16]
        yield n,k,day,it

def clean(it,ko):
    base={k:it[k] for k in ('title','type','lang','begin','end','officialSite','broadcast') if k in it}
    base['sites']=[{k:v for k,v in s.items() if k in ('site','id','url','begin','broadcast')} for s in it['sites']]
    tr=base['titleTranslate']={k:v for k,v in it['titleTranslate'].items() if k in ('ja','en')}
    if ko:tr['ko']=ko
    return base

def new_candidate(w,entry,day,key):
    site=entry.get('officialSite','')
    return dict(id=w,year=int(day[:4]),date=day,quarter=day[:4]+'Q'+str((int(day[5:7])-1)//3+1),
        format=FORMAT[entry['type']],detail=None,original=entry['title'],english=entry['titleTranslate'].get('en',[]),
        ko=None,aliases=[],related_ko=[],related_refs=[],country_status='확인 필요',release_status='공개 확인 필요',
        studios=[],committee=[],companies=[],genres=[],genre_codes=[],subgenres=[],themes=[],
        sources=dict(records=['BG:'+key],work=[site] if site.startswith(('http://','https://')) else [],
            ko=[],genres=[],credits=[],date='BG'),
        grades=dict(ko=None,format='C',genres='미확인',companies='미확인'),premiere=None,japan_theatrical=None)

def merge(source,old,previous,records,asof,tag,digest):
    """Do not propagate a name across an identity, medium or year conflict."""
    sides=old['items']
    before={s['key']:(s,i) for s,i in zip(sides,previous['items'],strict=True)}
    latest=list(upstream_rows(source))
    newkeys={k for _,k,_,_ in latest}
    missing=before.keys()-newkeys
    if len({(k,day,it['title'],it['type']) for _,k,day,it in latest})!=len(newkeys):
        raise ValueError('Conflicting identities for one key')
    if len(missing)>len(before)*.05 or len(latest)<8000 or len(latest)>len(sides)*1.25:
        raise ValueError('Unexpected upstream churn')
    active={r['id']:r for r in records}
    known=defaultdict(set)
    for r in records:known[norm(r['original']),r['year'],r['format']].add(r['id'])
    manual={}
    for r in read(ROOT/'rules/reviewed.json')['additions']:
        known[norm(r['original']),int(r['date'][:4]),r['format']].add(r['id'])
        manual[norm(r['original']),r['date'],r['format']]=r['id']
    changes=[[k,'missing',before[k][0]['ja']] for k in sorted(missing)]
    overlay=[];items=[];grades=Counter()
    for n,key,day,it in latest:
        oldrow,olditem=before.get(key,({},{}))
        w=oldrow.get('work') or 'AN-'+sha(('BG/'+key).encode())[:18]
        if w not in active:w=manual.get((norm(it['title']),day,FORMAT[it['type']]),w)
        ko=oldrow.get('ko',[])
        if olditem:
            past=datetime.fromisoformat(olditem['begin']).astimezone(JST).date().isoformat()
            if (norm(olditem['title']),olditem['type'],past[:4])!=(norm(it['title']),it['type'],day[:4]):
                changes.append([key,'identity-review',it['title']])
                ko=[]
            elif past!=day:changes.append([key,'date-review',it['title']])
        else:
            past=None
            changes.append([key,'new',it['title']])
        if day<=asof and w not in active and w not in manual.values() and (not olditem or past>old['meta'].get('as_of','9999')):
            identity=norm(it['title']),int(day[:4]),FORMAT[it['type']]
            if known[identity]:
                changes.append([key,'possible-duplicate',it['title']])
            else:
                row=new_candidate(w,it,day,key)
                if ko:
                    row.update(ko=ko[0],aliases=ko[1:])
                    row['grades']['ko']=oldrow['grade'];row['sources']['ko']=re.findall(r'https?://[^\s|]+',oldrow['source'])
                records.append(row);active[w]=row;known[identity].add(w)
        if ko:grades[oldrow['grade']]+=1
        overlay.append(dict(sourceRow=n,key=key,work=w,ja=it['title'],ko=ko,
                            grade=oldrow.get('grade') if ko else None,source=oldrow.get('source') if ko else None))
        items.append(clean(it,ko))
    if sum(grades.values())<old['meta']['translated']*.97:raise ValueError('Unexpected loss of Korean titles')
    meta=dict(old['meta'],upstream=tag,source=REPO+'/tree/'+tag,sha256LF=digest,
        sourceRows=len(source['items']),exported=len(items),translated=sum(grades.values()),grades=dict(grades))
    sites={k:{field:value for field,value in v.items() if field in ('title','type','urlTemplate','regions')} for k,v in source['siteMeta'].items()}
    for k,v in sites.items():
        if re.search('[一-龥]',v['title']):v['title']=k.replace('_',' ')
    return dict(siteMeta=sites,items=items),dict(meta=meta,items=overlay),changes

def fetch(url):
    headers={'User-Agent':'aaf-anime-data/1.0'}
    if url.startswith('https://api.github.com/') and os.getenv('GITHUB_TOKEN'):
        headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    with urlopen(Request(url,headers=headers),timeout=60) as response:
        return response.read()

def update(asof):
    manifest=read(ROOT/'manifest.json')
    if asof<manifest['as_of']:raise ValueError('Refusing older date')
    tag=json.loads(fetch('https://api.github.com/repos/bangumi-data/bangumi-data/releases/latest'))['tag_name']
    prior=manifest['upstream']
    if version(tag)<version(prior):raise ValueError('Refusing older upstream release')
    base='https://raw.githubusercontent.com/bangumi-data/bangumi-data/'+tag
    notice=fetch(base+'/README.md').decode()
    if 'CC BY 4.0' not in notice or 'creativecommons.org/licenses/by/4.0' not in notice:
        raise ValueError('Review license')
    blob=fetch(base+'/dist/data.json')
    digest=sha(blob.replace(b'\r\n',b'\n'))
    old=read(BG/'ko-overlay.json')
    if prior==tag and digest!=old['meta']['sha256LF']:raise ValueError('Same tag changed')
    # Manual edits move manifest as_of. New broadcasts are counted from the last upstream check.
    old['meta']['as_of']=read(ROOT/'upstream.json')['checked']
    records=list(rows(SOURCE))
    output,overlay,changes=merge(json.loads(blob),old,read(BG/'bangumi-ko.json'),records,asof,tag,digest)
    overlay['meta'].pop('as_of',None)
    write(SOURCE,''.join(dump(r)+'\n' for r in sorted(records,key=lambda r:(r['year'],r['id']))))
    write(BG/'bangumi-ko.json',dump(output)+'\n')
    write(BG/'ko-overlay.json',dump(overlay)+'\n')
    write(BG/'README.md',(BG/'README.md').read_text(encoding='utf8').replace(prior,tag))
    if changes:table(ROOT/f'changes/{asof}-{tag}.tsv',['key','status','title'],changes,'\t')
    index(asof)
    write(ROOT/'upstream.json',dump(dict(checked=asof,latest=tag,license='CC BY 4.0',applied=read(ROOT/'manifest.json')['upstream']))+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=('index','update'))
    parser.add_argument('--as-of',default=datetime.now(JST).date().isoformat())
    a=parser.parse_args()
    date.fromisoformat(a.as_of)
    if a.command=='index':index(a.as_of)
    else:update(a.as_of)
