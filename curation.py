"""Publication decisions on reconciled IDs. Preserve source rows for re-review."""
import re,unicodedata
from enrich import combine,grade,quarter,seq

CODES={'music','promo','repeat','regional','joint','selection','slot','recap','import-review','conflict'}

def automatic(row):
    title=unicodedata.normalize('NFKC',row['original']).strip()
    if row['format']=='MV' or re.match(r'^みんなのうた\s*「',title):return 'music'
    if row['format']=='CM':return 'promo'
    if row['format'] in ('TVA','TV 스페셜') and re.search(r'\[再放送\]|\(再\)|\[再放映版\]',title):return 'repeat'

def absorb(main,other):
    # Match combine's field choice, including the provenance of the selected value.
    e=main['edition']
    for k in ('ko','genres','studios'):
        if not other[k] or (main[k] and grade(other['grades'].get(k))<=grade(main['grades'].get(k))):continue
        if k=='studios':
            main[k]=other[k]
            main['grades'][k]=other['grades'].get(k)
        if k=='ko':
            e.pop('ko_preference',None)
            if 'ko_preference' in other['edition']:e['ko_preference']=other['edition']['ko_preference']
        e.get('supplement',{}).pop(k,None)
        proof=other['edition'].get('supplement',{}).get(k)
        if proof:e.setdefault('supplement',{})[k]=dict(proof,via=other['id'])
    combine(main,other)
    main['merged_ids'].extend(other['merged_ids'])
    main['continuing']=seq(main['continuing']+other['continuing'])
    if main['ko']:e.pop('ko_proposal',None)
    if not e.get('supplement'):e.pop('supplement',None)

def curate(records,redirects,reason,review,plan):
    groups=plan['merges']
    old=[w for g in groups.values() for w in g['ids']]
    touched=set(old)|set(groups)
    if (plan['schema']!=1 or len(touched)!=len(old)+len(groups)
        or set(plan['identity'])!=touched|set(plan['excluded'])|set(plan['dates'])|set(plan.get('changes',{}))
        or not plan['films'].keys()<=plan['dates'].keys()
        or not plan['references'].keys()<=plan['identity'].keys()):
        raise ValueError('Overlapping or incomplete curation rules')
    for w,expected in plan['identity'].items():
        if w not in records or [records[w][k] for k in ('original','year','format','date')]!=expected:
            raise ValueError('Recheck edition '+w)
    hidden=dict(plan['excluded'])
    for w,r in records.items():
        code=automatic(r)
        if code:hidden.setdefault(w,code)
    if (not set(hidden.values())<=CODES or set(hidden)&(touched|set(plan['dates']))
        or any(records[w]['edition'].get('part') for w in touched|set(hidden))):
        raise ValueError('Unsafe curation target')
    for w,url in plan['references'].items():
        src=records[w]['sources']
        src['work']=seq([url,*src['work']])
    excluded={}
    for w,code in hidden.items():
        r=records.pop(w)
        for wid in [w,*r['merged_ids']]:
            if wid!=w:
                del redirects[wid],reason[wid]
            excluded[wid]=dict(id=wid,reason=code,source_id=w,year=r['year'],date=r['date'],
                               format=r['format'],original=r['original'],ko=r['ko'],refs=r['sources']['work'])
    for w,g in groups.items():
        main=records[w]
        names={records[i]['ko'] for i in [w,*g['ids']] if grade(records[i]['grades']['ko'])>=grade('B')}
        if len(names)>1:raise ValueError('Recheck conflicting domestic titles '+w)
        for wid in g['ids']:
            other=records.pop(wid)
            absorb(main,other)
            reason[wid]='reviewed:'+','.join(g['basis'])
            for alias in [wid,*other['merged_ids']]:redirects[alias]=w
    for w,(day,url) in plan['dates'].items():
        r=records[w]
        r.update(date=day,year=int(day[:4]),quarter=quarter(day))
        r['sources'].update(date=url,work=seq([url,*r['sources']['work']]))
        if w in plan['films']:
            r['other_titles']=seq([r['original'],*r['other_titles']])
            r.update(original=plan['films'][w],format='극장판',japan_theatrical=day,release_status='공개 확인')
            r['grades']['format']='개별 대조'
            r['edition'].pop('ko_proposal',None)
    pending=[]
    for v in review:
        ids=seq(redirects.get(w,w) for w in v[4:] if w not in excluded)
        if len(ids)>1:pending.append(v[:4]+ids)
    return excluded,pending
