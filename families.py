"""Reviewed franchise links and conservative, whole-title season matching."""
import csv,re,unicodedata
from collections import defaultdict
from enrich import RULE, first

# Retain meaningful punctuation (e.g. '+' and '!'). Never strip a bare number:
# a name ending in '2' can be an unrelated title or the start of a longer word.
_NUM=r'(?:[1-9][0-9]?|[一二三四五六七八九十壱弐参]+)'
_SEASON=re.compile(r'[\[【(]?(?:第?'+_NUM+r'(?:期|シリーズ|シーズン)|(?:シーズン|season)'+_NUM+
                   r'|[1-9][0-9]?(?:st|nd|rd|th)(?:season|シーズン))[\]】)]?$')

def season_root(title):
    title=''.join(unicodedata.normalize('NFKC',title).casefold().split())
    m=_SEASON.search(title)
    return (title[:m.start()],True) if m else (title,False)

def link_families(records,assigned,labels):
    """Join complete source groups, keeping hand-reviewed names ahead of inferred names."""
    def token(w):return assigned.get(w,('single/'+w,'single'))[0]
    parent={}
    def head(k):
        while k in parent:k=parent[k]
        return k
    def link(a,b):
        a,b=head(a),head(b)
        if a!=b:parent[b]=a
    names={};synonyms=defaultdict(list)
    with (RULE/'families.tsv').open(encoding='utf8',newline='') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            a,b=row['anchor'],row['member']
            if a not in records or b not in records or a==b or not row['basis']:
                raise ValueError('Recheck series link '+a+' '+b)
            if (records[a]['original'],records[b]['original'])!=(row['title'],row['other_title']):
                raise ValueError('Recheck series titles '+a+' '+b)
            link(token(a),token(b))
            if row['name']:names[token(a)]=row['name']
            if row['aliases']:synonyms[token(a)].extend(row['aliases'].split('|'))
    # Only a unique group with an unnumbered or first-season title is an anchor.
    bases=defaultdict(set);later=[]
    for w,r in records.items():
        if r['format']!='TVA':continue
        base,marked=season_root(r['original'])
        if len(base)<4:continue
        t=head(token(w))
        if not marked or re.fullmatch(r'[\[【(]?(?:第?[1一壱](?:期|シリーズ|シーズン)|(?:season|シーズン)1|1stseason)[\]】)]?',
                                     ''.join(unicodedata.normalize('NFKC',r['original']).casefold().split())[len(base):]):
            bases[base].add(t)
        if marked:later.append((base,t))
    choices=defaultdict(set)
    for base,t in later:
        if len(bases[base])==1:choices[t].update(bases[base])
    # A source group proposing two different families cannot decide either link.
    for t,options in sorted(choices.items()):
        if len(options)==1:
            dest=next(iter(options))
            if dest!=t and not t.startswith('rule/') and choices.get(dest,{dest})=={dest}:
                link(dest,t)
    touched={head(k) for k in parent}
    for t,name in names.items():
        root=head(t)
        if root not in labels:labels[root]=(name,[])
        elif not root.startswith('rule/'):
            old,aliases=labels[root]
            labels[root]=(name,list(dict.fromkeys([*aliases,old])))
    for t,extra in synonyms.items():
        root=head(t)
        name,aliases=labels[root]
        labels[root]=(name,list(dict.fromkeys([*aliases,*extra])))
    for w in sorted(records,key=lambda w:first(records[w])):
        t=token(w);root=head(t)
        if root in touched:
            if root not in labels:labels[root]=(records[w]['ko'] or records[w]['original'],[])
            if t!=root:
                name,aliases=labels[root]
                if t in labels:
                    old,more=labels[t]
                    labels[root]=(name,list(dict.fromkeys([*aliases,old,*more])))
                assigned[w]=(root,'family')
