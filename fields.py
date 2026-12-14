"""Apply evidence for one identified edition. Only empty fields may be filled."""
from collections import Counter,defaultdict
import csv,json,re
from pathlib import Path

RULE=Path(__file__).resolve().parent/'rules'
ORDER='ACT ADV ROM COM DRA FAN SF MYS THR HOR CRI SLI SPO HIS WAR MUS MCL SUP SUS PSY DOC WES DIS'.split()
with (RULE/'genre-aliases.csv').open(encoding='utf-8-sig') as f:
    ALIAS={row['입력']:row for row in csv.DictReader(f)}
SOURCES={
    'ko':{'ko-anime','interwiki','aaf-review','ko-service','ko-film'},
    'studios':{'madb','syoboi','ja-credit','en-credit','official-staff'},
    'genres':{'ko-genre','ja-genre','ja-anime-category','aaf-review','en-genre','ko-service'}
}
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
            expected={'ko-service':1 if field=='ko' else 2,'official-staff':2}.get(name,3)
            if name not in SOURCES[field] or e['rank']!=expected or e['grade']!=('A' if expected<3 else 'C'):
                raise ValueError('Check priority '+wid)
            value=e['value']
            if not value or not e['urls'] or not all(u.startswith('https://') for u in e['urls']):
                raise ValueError('Missing evidence '+wid)
            if r[field]:continue
            if field=='ko':
                if not re.search('[가-힣]',value):raise ValueError(wid)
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
            evidence={k:e[k] for k in ('source','rank','urls','basis') if k in e}
            if 'basis' in e:
                if (field!='ko' or name!='ko-service' or
                    e['basis'] not in ('program','schedule','service')):
                    raise ValueError('Check Korean release evidence '+wid)
            r['edition'].setdefault('supplement',{})[field]=evidence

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
