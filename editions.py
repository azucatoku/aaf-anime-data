"""Reviewed decisions after baseline curation and before editorial Korean titles."""
from datetime import date
import re
from urllib.parse import urlsplit
from enrich import RULE,read,seq
from curation import curate

def reconcile(records,redirects,reason,review):
    plan=read(RULE/'editions.json')
    notes=plan['decisions']
    ids={w for g in plan['merges'].values() for w in g['ids']}
    if set(notes)!=ids or plan['excluded'] or not plan['changes'].keys()<=plan['identity'].keys():
        raise ValueError('Incomplete edition decisions')
    for w,expected in plan['identity'].items():
        if w not in records or [records[w][k] for k in ('original','year','format','date')]!=expected:
            raise ValueError('Recheck edition '+w)
    for url in [*plan['references'].values(),*(v[1] for v in plan['dates'].values())]:
        if urlsplit(url).scheme!='https' or not urlsplit(url).hostname:
            raise ValueError('Check edition reference '+url)
    for w,(day,_) in plan['dates'].items():
        date.fromisoformat(day)
    for w,why in notes.items():
        if not why.strip():raise ValueError('Missing review '+w)
    for w,change in plan['changes'].items():
        if not change or change.keys()-{'original','listing','note','observed'}:raise ValueError('Check changes '+w)
        if change.get('listing','new') not in {'new','special','review'}:raise ValueError('Check listing '+w)
    for target,g in plan['merges'].items():
        main=records[target]
        for w in g['ids']:
            other=records[w]
            role=plan['components'].get(w)
            if role:
                # A chapter's own title, broadcast window or episode grade never wins
                # over the title, date or credits of the complete season.
                if role not in ('chapter','episode','repeat','schedule') or other['format']!='TVA' or main['format']!='TVA':
                    raise ValueError('Check component '+w)
                main['edition'].setdefault('components',[]).append(dict(
                    id=w,role=role,original=other['original'],ko=other['ko'],date=other['date'],
                    grade=other['grades']['ko'],refs=seq([plan['references'][w],*other['sources']['ko']])))
                if role in ('episode','chapter'):
                    main['search_aliases']=seq([*main['search_aliases'],other['ko']])
                for field in ('ko','studios','genres','companies','committee'):
                    other[field]=[] if field!='ko' else None
                for field in ('ko','credits','genres'):other['sources'][field]=[]
                other['grades']['ko']=None
                other['aliases']=[];other['continuing']=[]
            if w in plan['invalid_ko']:
                if other['ko']!=plan['invalid_ko'][w]:raise ValueError('Check conflicting title '+w)
                other['ko']=None;other['grades']['ko']=None;other['sources']['ko']=[]
    if not (plan['components'].keys()|plan['invalid_ko'].keys())<=ids:
        raise ValueError('Unlinked edition qualifier')
    _,review=curate(records,redirects,reason,review,plan)
    for w,change in plan['changes'].items():
        r=records[w]
        if 'original' in change:
            r['other_titles']=seq([r['original'],*r['other_titles']])
            r['original']=change['original']
        if 'listing' in change:r['listing']=change['listing']
        if 'note' in change:r['edition']['review_note']=change['note']
        for q in change.get('observed',[]):
            if (r['format']!='TVA' or not re.fullmatch(r'[0-9]{4}Q[1-4]',q)
                    or not r['quarter'] or r['quarter']>=q or w not in plan['references']):
                raise ValueError('Check broadcast quarter '+w)
            r['continuing'].append(q)
    for w in plan['dates']:
        r=records[w]
        if r['format']=='극장판':r['japan_theatrical']=r['date']
    return review,plan['rejected_aliases']
