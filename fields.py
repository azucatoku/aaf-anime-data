"""Apply evidence for one identified edition. Only empty fields may be filled."""
from collections import Counter,defaultdict
import csv,json,re
from pathlib import Path
from urllib.parse import urlsplit

RULE=Path(__file__).resolve().parent/'rules'
ORDER='ACT ADV ROM COM DRA FAN SF MYS THR HOR CRI SLI SPO HIS WAR MUS MCL SUP SUS PSY DOC WES DIS'.split()
with (RULE/'genre-aliases.csv').open(encoding='utf-8-sig') as f:
    ALIAS={row['입력']:row for row in csv.DictReader(f)}
SOURCES={
    'ko':{'ko-anime','interwiki','aaf-review','ko-service','ko-film','ko-common','ko-kobis',
          'ko-local','ko-institution','ko-usage','ko-lexicon'},
    'studios':{'madb','syoboi','ja-credit','en-credit','official-staff'},
    'genres':{'ko-genre','ja-genre','ja-anime-category','aaf-review','en-genre','ko-service'}
}
LOCAL_SITES={
    'programs.sbs.co.kr':'/enter/',
    'www.tving.com':'/contents/', 'watcha.com':'/ko/contents/', 'www.netflix.com':'/kr/',
    'tv.apple.com':'/kr/', 'www.disneyplus.com':'/ko-kr/', 'play.google.com':'/store/movies/',
    'about.ebs.co.kr':'/', 'primary.ebs.co.kr':'/book/', 'www.animaxtv.co.kr':'/content/',
    'www.skbroadband.com':'/newsroom/', 'pokemonkorea.co.kr':'/animation/',
    'www.pokemonkorea.co.kr':'/animation/', 'new.pokemonkorea.co.kr':'/animation/',
}
INSTITUTIONS={'welcon.kocca.kr','www.kocca.kr','www.fbc.or.kr','world.kbs.co.kr','news.seoul.go.kr'}
LEXICONS={'zetawiki.com','seiyuu.fandom.com','anidb.net','gaonwiki.com','www.gaonwiki.com'}

def check_title_evidence(wid,e):
    """Check the primary citation and distinguish normalized labels from quoted titles."""
    name=e['source']
    url=urlsplit(e['urls'][0])
    host=url.netloc
    if (not host or (url.path in ('','/') and not url.query) or
        (name=='ko-local' and (host not in LOCAL_SITES or not url.path.startswith(LOCAL_SITES[host]))) or
        (name=='ko-institution' and host not in INSTITUTIONS) or
        (host=='news.seoul.go.kr' and not url.path.startswith('/welfare/archives/')) or
        (host=='anidb.net' and not re.fullmatch(r'/anime/[1-9][0-9]*',url.path)) or
        (name=='ko-lexicon' and host not in LEXICONS)):
        raise ValueError('Check Korean title citation '+wid)
    if 'notation' in e and (e['grade']!='C' or e['notation'] not in ('season','song','edition')):
        raise ValueError('Check editorial notation '+wid)

def genre_values(tokens):
    tags={}
    sub=[];themes=[]
    for token in tokens:
        row=ALIAS[token]
        if row['분류검토']:raise ValueError('Genre needs review')
        if row['장르코드']:
            tags.update(zip(row['장르코드'].split(' | '),row['표준장르'].split(' | '),strict=True))
        for dest,field in [(sub,'세부장르'),(themes,'소재태그')]:
            if row[field]:dest.extend(row[field].split(' | '))
    codes=sorted(tags,key=ORDER.index)
    if not codes:raise ValueError('Missing explicit genre')
    return dict(genre_codes=codes,genres=[tags[c] for c in codes],
                subgenres=list(dict.fromkeys(sub)),themes=list(dict.fromkeys(themes)))

def apply_fields(records,entries=None):
    if entries is None:entries=json.loads((RULE/'fields.json').read_bytes())['entries']
    for wid,entry in entries.items():
        r=records.get(wid)
        if r is None or entry['identity']!=[r[k] for k in ['original','year','format','date']]:
            raise ValueError('Check changed edition '+wid)
        for field,e in entry['fields'].items():
            name=e['source']
            expected={'ko-service':1 if field=='ko' else 2,'official-staff':2,'ko-kobis':2,
                      'ko-local':1,'ko-institution':2}.get(name,3)
            grade='B' if name in ('ko-kobis','ko-institution') else ('A' if expected<3 else 'C')
            if name not in SOURCES[field] or e['rank']!=expected or e['grade']!=grade:
                raise ValueError('Check priority '+wid)
            value=e['value']
            if not value or not e['urls'] or not all(u.startswith('https://') for u in e['urls']):
                raise ValueError('Missing evidence '+wid)
            if r[field] and field!='ko':continue
            if field=='ko':
                check_title_evidence(wid,e)
                if not re.search('[가-힣]',value):
                    if name not in {'ko-service','ko-kobis','ko-common','aaf-review','ko-local','ko-institution',
                                    'ko-usage','ko-lexicon'} or not re.search('[a-zA-Z]',value):
                        raise ValueError('Need Korean usage evidence '+wid)
                if name=='ko-common' and not e['urls'][0].startswith('https://namu.wiki/w/'):
                    raise ValueError('Missing Korean community citation '+wid)
                if name=='ko-kobis' and not re.fullmatch(r'https://www\.kobis\.or\.kr/kobis/business/mast/mvie/searchMovieDtl\.do\?code=[0-9A-Z]+',e['urls'][0]):
                    raise ValueError('Check movie code '+wid)
                if r[field]:continue
                r[field]=value
            elif field=='studios':
                if not e.get('role') or not isinstance(value,list) or any('위원회' in s or '委員会' in s for s in value):
                    raise ValueError('Check animation role '+wid)
                r[field]=value
            else:
                tags=genre_values(value)
                for k in ('subgenres','themes'):
                    tags[k]=list(dict.fromkeys(r[k]+tags[k]))
                r.update(tags)
            r['grades'][field]=e['grade']
            link='credits' if field=='studios' else field
            r['sources'][link]=list(dict.fromkeys(e['urls']+r['sources'][link]))
            evidence={k:e[k] for k in ('source','rank','urls','basis','notation') if k in e}
            if 'basis' in e:
                if (field!='ko' or name!='ko-service' or
                    e['basis'] not in ('program','schedule','service')):
                    raise ValueError('Check Korean release evidence '+wid)
            r['edition'].setdefault('supplement',{})[field]=evidence

def apply_preferences(records,entries=None):
    """Only switch a specifically reviewed C spelling with two local attestations."""
    if entries is None:entries=json.loads((RULE/'ko-preferences.json').read_bytes())
    for wid,e in entries.items():
        r=records.get(wid)
        if r is None or e['identity']!=[r[k] for k in ('original','year','format','date')]:
            raise ValueError('Check preferred spelling '+wid)
        v=e['value']
        if (not re.search('[A-Za-z]',v) or re.search('[가-힣]',v)
            or not any(u.startswith('https://namu.wiki/w/') for u in e['urls'])
            or not any(u.startswith('https://azunyaa.tistory.com/') for u in e['urls'])):
            raise ValueError('Check local use of Latin title '+wid)
        if r['grades']['ko']!='C' or r['ko']!=e['previous']:continue
        r['aliases']=list(dict.fromkeys([r['ko']]+[a for a in r['aliases'] if a!=v]))
        r['ko']=v
        r['edition']['ko_preference']=dict(previous=e['previous'],urls=e['urls'],rank=3)
        r['sources']['ko']=list(dict.fromkeys(e['urls']+r['sources']['ko']))

def apply_proposals(records,entries=None):
    """Apply searchable editorial readings after the evidence and series passes."""
    if entries is None:entries=json.loads((RULE/'ko-proposals.json').read_bytes())
    for wid,e in entries.items():
        r=records.get(wid)
        if r is None or e['identity']!=[r[k] for k in ('original','year','format','date')]:
            raise ValueError('Check proposed reading '+wid)
        v=e['value']
        if not re.search('[가-힣]',v) or re.search(r'[\t\n\r|{}]|https?://',v):
            raise ValueError('Check Korean reading '+wid)
        if r['ko']:
            if e.get('reading_of')==r['ko'] and v not in r['search_aliases']:
                r['search_aliases'].append(v)
        elif not e.get('reading_of'):
            r['edition']['ko_proposal']=v

def coverage(records,asof):
    def group(items):
        data={'rows':len(items)}
        for field in SOURCES:
            filled=[r for r in items if r[field]]
            new=Counter(e[field]['source'] for r in filled if field in (e:=r['edition'].get('supplement',{})))
            data[field]=dict(filled=len(filled),missing=len(items)-len(filled),added=sum(new.values()),
                             sources=dict(new),grades=dict(Counter(r['grades'].get(field) or 'ungraded' for r in filled)))
        data['ko']['domestic_archive']=dict(Counter(
            proof['basis'] for r in items
            if 'basis' in (proof:=r['edition'].get('supplement',{}).get('ko',{}))))
        data['ko']['notation']=dict(Counter(
            proof['notation'] for r in items
            if 'notation' in (proof:=r['edition'].get('supplement',{}).get('ko',{}))))
        proposals=sum(bool(r['edition'].get('ko_proposal')) for r in items)
        data['ko'].update(proposals=proposals,with_proposals=data['ko']['filled']+proposals,
                          preferred_latin=sum('ko_preference' in r['edition'] for r in items),
                          latin_only=sum(not re.search('[가-힣]',r['ko']) and bool(re.search('[a-zA-Z]',r['ko']))
                                         for r in items if r['ko']))
        data['all_three']=sum(all(r[f] for f in SOURCES) for r in items)
        return data
    byyear=defaultdict(list);byformat=defaultdict(list)
    for r in records:
        byyear[str(r['year'])].append(r)
        if r['year']>=2000:byformat[r['format']].append(r)
    return dict(as_of=asof,total=group(records),since2000=group([r for r in records if r['year']>=2000]),
                before2000=group([r for r in records if r['year']<2000]),
                years={y:group(rows) for y,rows in byyear.items()},
                since2000_by_format={f:group(rows) for f,rows in byformat.items()})
