"""Produce one work per edition, with reversible links to its inputs."""
from collections import defaultdict,Counter
from datetime import date,datetime,timedelta,timezone
import hashlib,json,re,unicodedata
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RULE=ROOT/'rules'
def read(p):return json.loads(p.read_bytes())
def key(x):return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',x or '').casefold())
def seq(values):return list(dict.fromkeys(x for x in values if x))
def quarter(s):
    if not s or len(s)<7:return None
    day=date.fromisoformat(s[:7]+'-01')
    return f'{day.year}Q{(day.month-1)//3+1}'
def serial(q):return int(q[:4])*4+int(q[-1])-1
def period(n):return f'{n//4}Q{n%4+1}'
def month(s):return int(s[:4])*12+int(s[5:7])
def digest(label):return hashlib.sha256(label.encode()).hexdigest()[:18]
def first(r):return (r['date'] or str(r['year']))+'~'+r['id']
def family_title(t):
    base=unicodedata.normalize('NFKC',t).casefold()
    base=re.sub(r'^(?:劇場版|映画|ova|oad|オリジナルアニメーション)\s*','',base)
    base=re.sub(r'[\s\[【(]*(?:(?:第?\d+(?:期|シリーズ|シーズン)|(?:season|part|series)\s*\d+|\d+(?:st|nd|rd|th)\s*(?:season|シーズン)|ova|oad|tvスペシャル|特別編|第\d+クール|第\d+話)[\s\]】)]*)+$','',base)
    return key(base) or key(t)
def rank(r):
    return (r['release_status'] in ('공개 확인','발매 확인'),r['grades']['ko']=='A',len(r['sources']['records']),bool(r['studios']),bool(r['ko']),r['id'])
def grade(v):
    return {'고정':5,'개별 대조':4,'A':4,'B':3,'C':2}.get(v,0)

def season(t):
    v=key(t)
    m=re.search(r'(?:第?(\d+)(?:期|シリーズ|シーズン)|season(\d+)|(\d+)(?:st|nd|rd|th)(?:season|シーズン))$',v)
    return (v[:m.start()],int(next(n for n in m.groups() if n))) if m else (v,None)

def short_name(s):
    words=re.findall('[가-힣]+',s or '')
    return ''.join(w[0] for w in words) if 3<=len(words)<=7 and sum(map(len,words))>=8 else ''

def combine(primary,other):
    primary['merged_ids'].append(other['id'])
    primary['other_titles']=seq(primary['other_titles']+[other['original']]+other['other_titles'])
    for k in ('english','related_ko','related_refs','search_aliases'):
        primary[k]=seq(primary[k]+other[k])
    names=seq([primary['ko'],*primary['aliases'],other['ko'],*other['aliases']])
    for k in ('ko','genres','companies'):
        if other[k] and (not primary[k] or grade(other['grades'][k])>grade(primary['grades'][k])):
            primary[k]=other[k]
            primary['grades'][k]=other['grades'][k]
            if k=='genres':
                for v in ('genre_codes','subgenres','themes'):primary[v]=other[v]
    primary['aliases']=[a for a in names if a!=primary['ko']]
    for k in ('studios','committee'):
        if not primary[k]:primary[k]=other[k]
    for k in ('work','records','ko','credits','genres'):
        primary['sources'][k]=seq(primary['sources'][k]+other['sources'][k])

def duplicates(rows,manual):
    redirects={};reason={};review=[]
    def collapse(ids,kind):
        keep,*rest=ids
        if keep in redirects:raise ValueError('Chain of manual links')
        for old in rest:
            if old in redirects or old==keep:raise ValueError('Repeated duplicate')
            if (rows[old]['format'],rows[old]['year'])!=(rows[keep]['format'],rows[keep]['year']):raise ValueError('Edition mismatch')
            redirects[old]=keep;reason[old]=kind
            combine(rows[keep],rows[old])
    for group in manual:collapse(group,'reviewed')
    groups=defaultdict(list)
    for w,r in rows.items():
        if w in redirects or not r['date'] or len(r['date'])!=10:continue
        title=season(r['original'])[0] if r['format']=='TVA' else key(r['original'])
        if not title:continue
        # Remove only a leading movie marker for theatrical releases.
        if r['format']=='극장판':title=re.sub('^(劇場版|映画)','',title)
        groups[title,r['format']].append(r)
    for (title,fmt),items in groups.items():
        if len(items)<2:continue
        bydate=defaultdict(list)
        for r in items:bydate[r['date']].append(r)
        for day,batch in bydate.items():
            if len(batch)<2:continue
            ids=[r['id'] for r in sorted(batch,key=rank,reverse=True)]
            # Do not auto-merge multiple IDs from the same source, packages or ambiguous titles.
            providers=[{t.split(':')[0] for t in r['sources']['records']} for r in batch]
            conflict=any(a & b for i,a in enumerate(providers) for b in providers[i+1:])
            units={season(r['original'])[1] for r in batch}-{None}
            if len(units)>1:conflict=True
            if fmt in ('TVA','극장판','ONA','TV 스페셜') and len(title)>=3 and not conflict and len({r['ko'] for r in batch if r['grades']['ko']=='A'})<=1:
                collapse(ids,'day-title-season' if units else 'exact-day-title-format')
            else:review.append([day,fmt,batch[0]['original'],'same-day',*ids])
        distinct=sorted((r for r in items if r['id'] not in redirects),key=first)
        for a,b in zip(distinct,distinct[1:]):
            delta=(date.fromisoformat(b['date'])-date.fromisoformat(a['date'])).days
            if delta==1:
                # The feed often encodes a calendar date as 16:00 UTC.
                bg=lambda r:any(t.startswith('BG:') for t in r['sources']['records'])
                if fmt=='극장판' and len(title)>=5 and bg(b) and not bg(a) and b['sources']['date']=='BG' and a['sources']['date'] in ('MADB','ANI') and not set(z.split(':')[0] for z in a['sources']['records']) & set(z.split(':')[0] for z in b['sources']['records']):
                    collapse([a['id'],b['id']],'movie-day-boundary')
                else:review.append([a['date'],fmt,a['original'],'near-day',a['id'],b['id']])
    # An adjacent-day decision cannot leave a chain for an older public ID.
    for old,current in list(redirects.items()):
        while current in redirects:current=redirects[current]
        if redirects[old]!=current:
            redirects[old]=current
            rows[current]['merged_ids'].append(old)
    return {w:r for w,r in rows.items() if w not in redirects},redirects,reason,review

def series(records,facts,anchors=None,redirects={},known={}):
    """Group editions. anchors maps every published series ID to one work that keeps it."""
    anchors={} if anchors is None else anchors
    now=lambda w:redirects.get(w,w)
    holder={}
    for n,(sid,w) in enumerate(anchors.items()):
        if now(w) not in records:
            # That work was excluded, so another work of the series takes over.
            home=known.get(w,sid)
            w=anchors[sid]=next((x for x,s in known.items() if s==home and now(x) in records),w)
        holder.setdefault(now(w),(n,sid))
    rules={}
    for line in (RULE/'names.txt').read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):continue
        ko,match,aliases=line.split('|')
        for matchword in match.split(','):
            name=key(matchword)
            if not name:raise ValueError('Empty alias rule')
            rules[name]=(ko,aliases.split(','))
    pattern=re.compile('|'.join(map(re.escape,sorted(rules,key=len,reverse=True))))
    signals=defaultdict(set);owners=defaultdict(set);labels={};assigned={}
    for w,r in records.items():
        title=r['original']
        base=family_title(title)
        if len(base)>=4:signals[w].add('title/'+base)
        match=pattern.match(base)
        if match and (len(match[0])>=4 or base==match[0] or match[0] in {'銀魂','犬夜叉','けいおん','氷菓','呪術廻戦','鬼滅の刃','推しの子','ハイキュー','とらドラ','薬屋のひとりごと','葬送のフリーレン','転スラ','キメツ学園','原神','キングダム','傷物語','猫物語','化物語','終物語','暦物語','偽物語','恋物語','鬼物語','傾物語','囮物語','憑物語','花物語'}):
            name,aliases=rules[match[0]]
            anchor='rule/'+name
            labels[anchor]=(name,aliases)
            assigned[w]=(anchor,'dictionary')
        for ref in r['sources']['records']:
            item=facts.get(ref,{})
            if 'alias' in item:r['search_aliases']=seq(r['search_aliases']+item['alias'])
            if item.get('parent') and item['parent']!='C5204':signals[w].add('madb/'+item['parent'])
            for prop,q,j,k in item.get('parents',[]):
                if prop=='P527':continue
                if q in ('Q11626296','Q104830727','Q12294798') or not j or any(t in j for t in ('放送枠','アニメ劇場','映画作品','作品一覧','短編映画','作品集')):continue
                if len(key(j))>=3 and key(j) in key(title):
                    token='wd/'+q
                    signals[w].add(token)
                    labels[token]=(k or j,[j])
        for token in signals[w]:owners[token].add(w)
    # A unique editorial match may extend to a shared source entity, never via a chain.
    seeds=dict(assigned)
    for w,r in records.items():
        if w in assigned:continue
        votes={seeds[x][0] for t in signals[w] for x in owners[t] if x in seeds}
        if len(votes)==1:assigned[w]=(next(iter(votes)),'linked')
        else:
            keys=[t for t in signals[w] if len(owners[t])>1 and not any(x in seeds for x in owners[t])]
            if keys:
                token=min(keys,key=lambda t:(-len(owners[t]),t))
                assigned[w]=(token,token.split('/')[0])
    from families import link_families
    link_families(records,assigned,labels)
    groups=defaultdict(list)
    for w,r in records.items():
        token,method=assigned.get(w,('single/'+w,'single'))
        groups[token].append(r)
    for token,items in groups.items():
        items.sort(key=first)
        sid=min((holder[r['id']] for r in items if r['id'] in holder),default=(0,'AS-'+digest('single/'+items[0]['id'])))[1]
        anchors.setdefault(sid,items[0]['id'])
        label,aliases=labels.get(token,(items[0]['ko'] or items[0]['original'],[]))
        common=seq([label,*aliases]) if token in labels else []
        for r in items:
            method=assigned.get(r['id'],(None,'single'))[1]
            r['series_id']=sid
            r['series_name']=label
            r['series_basis']=method+'/'+token if method in ('linked','family') else token
            r['series_size']=len(items)
            r['search_aliases']=seq(r['search_aliases']+common)
            r['abbreviations']=seq(short_name(n) for n in [r['ko'],*r['aliases'],*r['related_ko'],*common])
    return groups

def broadcast(records,lookup,feed,sides,parts,redirects,asof):
    cal=defaultdict(list)
    for tid,(title,start,end) in lookup['calendar'].items():
        if end:cal[key(title)].append((start,end,'SY:'+tid))
    bg=defaultdict(list)
    for item,side in zip(feed['items'],sides['items'],strict=True):
        if item['type']!='tv' or not item.get('end'):continue
        st,en=[datetime.fromisoformat(item[k]).astimezone(timezone(timedelta(hours=9))).date() for k in ['begin','end']]
        if 0<=(en-st).days<=400:
            bg[side['work']].append((st.isoformat(),en.isoformat(),'BG:'+side['key']))
    for w,part in parts.items():
        dest=records[redirects.get(part['target'],part['target'])]
        dest['parts'].append(dict(part,id=w))
    def interval(r,start,values):
        if not start or len(start)<7:return None
        valid=[]
        for a,b,ref in values:
            if not a or not b or len(a)<7 or len(b)<7:continue
            if ref.startswith('SY:') and a==b and a!=start[:7]:continue
            try:
                if abs(month(a)-month(start))>1 or b[:7]<start[:7] or not quarter(b) or not quarter(a):continue
                if len(a)==len(start)==10 and abs((date.fromisoformat(a)-date.fromisoformat(start)).days)>10:continue
            except (ValueError,TypeError):continue
            valid.append((['MADB','SY','ANI','BG'].index(ref.split(':')[0]),a,b,ref))
        if not valid:return None
        valid.sort()
        _,a,b,ref=valid[0]
        conflict=len({quarter(t[2]) for t in valid if t[0]<3})>1
        return dict(start=start,end=b,source=ref,quality='conflict' if conflict else 'schedule' if ref.startswith('BG:') else 'record')
    for w,r in records.items():
        if r['format']!='TVA' or r['listing']=='review':continue
        candidates=[]
        for ref in r['sources']['records']:
            d=lookup['records'].get(ref,{})
            if d.get('endDate'):candidates.append((d.get('startDate'),d['endDate'],ref))
        for title in [r['original'],*r['other_titles']]:candidates.extend(cal.get(key(title),[]))
        for ref in r['sources']['credits']:
            tid=ref.rsplit('/',1)[-1]
            if 'cal.syoboi.jp/tid/' in ref and tid in lookup['calendar']:
                _,a,b=lookup['calendar'][tid];candidates.append((a,b,'SY:'+tid))
        for wid in [w,*r['merged_ids']]:candidates.extend(bg.get(wid,[]))
        events=[(r['date'],candidates)]+[(p['date'],bg.get(p['id'],[])+cal.get(key(p['title']),[])) for p in r['parts']]
        for i,(start,values) in enumerate(events):
            q=quarter(start)
            if not q or start>asof:continue
            if i:r['resumed'].append(q)
            window=interval(r,start,values)
            if not window:continue
            r['windows'].append(window)
            if window['quality']=='conflict':continue
            target='estimated' if window['quality']=='schedule' else 'continuing'
            for n in range(serial(q)+1,serial(min(quarter(asof),quarter(window['end'])))+1):
                if i==0 and any(q<quarter(p['date'])<=period(n) for p in r['parts'] if quarter(p['date'])):break
                r[target].append(period(n))
        r['resumed']=sorted(set(r['resumed'])-{r['quarter']})
        r['continuing']=sorted(set(r['continuing'])-{r['quarter'],*r['resumed']})
        r['estimated']=sorted(set(r['estimated'])-{r['quarter'],*r['resumed'],*r['continuing']})

def prepare(raw):
    from build import new_candidate
    rules=read(RULE/'reviewed.json')
    records={r['id']:r for r in raw}
    if len(records)!=len(raw):raise ValueError('Duplicate input ID')
    for a in rules['additions']:
        if a['id'] in records:raise ValueError('Reconcile addition with incoming record')
        d=a['date']
        r=new_candidate(a['id'],dict(type='ova',title=a['original'],titleTranslate={}),d,'')
        r['format']=a['format']
        r['sources'].update(work=a['refs'],records=['AAF:'+r['id']],date=a['refs'][0])
        records[r['id']]=r
    for w,r in records.items():
        e=rules['edits'].get(w,{})
        is_special=r['format']=='TV 스페셜' or (r['format']=='TVA' and any(v in r['original'] for v in ('総集編','リマスター','（再）','[再放送]')))
        r.update(merged_ids=[],other_titles=[],search_aliases=seq([e.get('hint')]),parts=[],windows=[],
                 continuing=e.get('observed',[])[:],resumed=[],estimated=[],listing=e.get('status','special' if is_special else 'new'),
                 broadcast_day=e.get('broadcast_day'),edition={k:e[k] for k in ['part','order','episodes','episode_ja','note','refs'] if k in e})
        if e.get('date'):
            r.update(date=e['date'],year=int(e['date'][:4]),quarter=quarter(e['date']))
            r['sources']['date']=e['refs'][0]
        if e.get('part'):
            r['ko']=e['ko'];r['grades']['ko']=e['grade'];r['sources']['ko']=e['refs']
            r['sources']['work']=seq(e['refs']+r['sources']['work'])
            r['release_status']='발매 확인' if r['format']=='OVA' else '공개 확인'
            r.update(genres=['로맨스','코미디'],genre_codes=['ROM','COM'],subgenres=['러브 코미디'])
            r['grades']['genres']='C'
            r['sources']['genres']=['https://www.tbs.co.jp/tbs-ch/item/a0182/','https://www.animaxtv.co.kr/content/77']
    if not rules['edits'].keys()<=records.keys():raise ValueError('Missing reviewed ID')
    records,redirects,reason,review=duplicates(records,rules['merges'])
    from fields import apply_fields,apply_preferences,apply_proposals
    apply_fields(records)
    apply_preferences(records)
    apply_proposals(records)
    return records,redirects,reason,review

def apply_titles(records,redirects):
    """Titles the editor decided. They come last, so no automatic source can replace them."""
    from edit import titles
    # After a merge the current work's own title wins over the one kept under an old ID.
    for e in sorted(titles(),key=lambda e:e['id'] not in redirects):
        r=records.get(redirects.get(e['id'],e['id']))
        if not r:continue
        r['aliases']=seq(a for a in [r['ko'],*r['aliases']] if a!=e['ko'])
        r['ko']=e['ko'];r['grades']['ko']=e['grade'];r['sources']['ko']=seq([e['link'],*r['sources']['ko']])
        for k in ('ko_preference','ko_proposal'):r['edition'].pop(k,None)
        if 'supplement' in r['edition']:
            r['edition']['supplement'].pop('ko',None)
            if not r['edition']['supplement']:del r['edition']['supplement']
        r['edition']['ko_edit']=e['link']

def enrich(raw,feed,sides,asof,anchors=None,known={}):
    from curation import curate
    lookup=read(RULE/'lookup.json')
    records,redirects,reason,review=prepare(raw)
    excluded,review=curate(records,redirects,reason,review,read(RULE/'curation.json'))
    from editions import reconcile
    review,rejected=reconcile(records,redirects,reason,review)
    apply_titles(records,redirects)
    # A misattributed season number or a typo must not survive as an exact alias.
    for wid,wrong in rejected.items():
        row=records[redirects.get(wid,wid)]
        row['aliases']=[v for v in row['aliases'] if v!=wrong]
    groups=series(records,lookup['records'],anchors,redirects,known)
    broadcast(records,lookup,feed,sides,read(RULE/'parts.json'),redirects,asof)
    return sorted(records.values(),key=lambda r:(r['year'],r['id'])),redirects,reason,review,groups,excluded
