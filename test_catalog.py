"""Run offline, including a real stdio exchange. No GitHub credentials needed."""
import csv, json, re, subprocess, sys, unittest
from collections import Counter
from build import ROOT, BG, DATA, sha, read, rows, dump, merge
from aaf import call
from test_studios import StudioTests

class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=read(ROOT/'manifest.json')
        cls.records=list(rows())
        cls.overlay=read(BG/'ko-overlay.json')
        cls.feed=read(BG/'bangumi-ko.json')
        from enrich import prepare
        from build import SOURCE
        cls.before=prepare(list(rows(SOURCE)))[0]
        with (ROOT/'data/excluded.tsv').open(encoding='utf8',newline='') as f:
            hidden=list(csv.DictReader(f,delimiter='\t'))
        cls.hidden={r['id']:r for r in hidden}
        if len(hidden)!=len(cls.hidden):raise ValueError('Duplicate exclusion')

    def test_integrity(self):
        m=self.m
        for file,h in m['sha256'].items():
            blob=(ROOT/file).read_bytes()
            self.assertEqual(sha(blob),h)
            self.assertIsNone(re.search(rb'(?i)(github_pat_|gh[pousr]_[0-9a-z]{30}|bearer [0-9a-z._-]{18}|[a-z]:\\+users\\+|[?&](?:token|password|access_token|api_key|secret|signature)=|https?://(?:127\.0\.0\.1|localhost)\b)',blob),file)
        ids={r['id'] for r in self.records}
        self.assertEqual(len(ids),len(self.records))
        self.assertEqual(len(ids),m['rows'])
        self.assertEqual(sum(r['year']>=2000 for r in self.records),m['since2000'])
        self.assertEqual(Counter(str(r['year']) for r in self.records),m['years'])
        for k in ('ko','genres','studios'):
            self.assertEqual(sum(bool(r[k]) for r in self.records),m[k])
        keys=set('aliases committee companies country_status date detail english format genre_codes genres grades id japan_theatrical ko original premiere quarter related_ko related_refs release_status sources studios subgenres themes year'.split())
        keys.update('search_aliases merged_ids other_titles series_id series_basis series_name series_size broadcast_day edition continuing resumed estimated parts windows listing abbreviations'.split())
        for r in self.records:
            self.assertEqual(set(r),keys)
            self.assertEqual(set(r['sources']),set('records work ko credits genres date'.split()))
            self.assertTrue(r['original'].strip())
            self.assertRegex(r['id'],r'^AN-[0-9a-f]{18}$')
            self.assertLessEqual(r['date'] or '',m['as_of'])
            for field,source in [('ko','ko'),('studios','credits'),('genres','genres')]:
                if r[field]:self.assertTrue(r['sources'][source],r['id'])
        with DATA.with_suffix('.csv').open(encoding='utf-8-sig',newline='') as f:
            self.assertEqual([r['작품ID'] for r in csv.DictReader(f)],[r['id'] for r in self.records])

    def test_genre_sources_and_seasons(self):
        from fields import SOURCES
        self.assertNotIn('aaf-review', SOURCES['genres'])
        self.assertFalse(any(r['edition'].get('supplement',{}).get('genres',{}).get('source')=='aaf-review'
                             for r in self.records))
        by_id={r['id']:r for r in self.records}
        self.assertEqual(by_id['AN-33e4fa58e41aa11004']['ko'],'일곱 개의 대죄: 묵시록의 4기사')
        self.assertNotIn(by_id['AN-22b1ed9dd4992bddac']['ko'],by_id['AN-33e4fa58e41aa11004']['aliases'])
        self.assertNotEqual(by_id['AN-33e4fa58e41aa11004']['ko'],by_id['AN-22b1ed9dd4992bddac']['ko'])

    def test_fields(self):
        from fields import coverage,apply_fields
        from copy import deepcopy
        m=self.m
        self.assertEqual(read(ROOT/m['coverage']),coverage(self.records,m['as_of']))
        entries=read(ROOT/'rules/fields.json')['entries']
        index=self.before
        self.assertTrue(entries.keys()<=index.keys())
        original={r['id']:r for r in rows(ROOT/'data/source.jsonl')}
        for row in index.values():
            for k,proof in row['edition'].get('supplement',{}).items():
                item=entries[row['id']]['fields'][k]
                self.assertEqual(proof['urls'],item['urls'])
                self.assertEqual(row['grades'][k],item['grade'])
                self.assertTrue(row[k])
                for wid in [row['id'],*row['merged_ids']]:
                    self.assertFalse(original.get(wid,{}).get(k),wid)
                if k=='studios':
                    self.assertNotRegex(' '.join(row[k]),'委員会|위원회')
                if k=='ko':
                    self.assertRegex(row[k],'[가-힣A-Za-z]')
                    if not re.search('[가-힣]',item['value']):
                        self.assertIn(item['source'],('ko-service','ko-kobis','ko-common','aaf-review',
                                                      'ko-local','ko-institution','ko-lexicon','ko-usage'))
                    if item['value']!=row[k]:
                        self.assertEqual(row['edition']['ko_preference']['previous'],item['value'])
                    self.assertNotRegex(row[k],r'제작위원회|[{}]|\(\)|\(비디오 게임\)')
        wid='AN-0681a4ed1eab16e3d3'
        test=deepcopy(index[wid])
        self.assertEqual(test['ko'],'장송의 프리렌')
        self.assertEqual(test['grades']['ko'],'A')
        test['ko']='승인 표기'
        apply_fields({wid:test},{wid:entries[wid]})
        self.assertEqual(test['ko'],'승인 표기')
        test['date']='2026-01-01'
        self.assertRaises(ValueError,apply_fields,{wid:test},{wid:entries[wid]})
        for wid in ('AN-a5dd897ea4742c60de','AN-fd5da18f27801b833c','AN-4c47a3d3e2b8d28f47'):
            self.assertEqual(index[wid]['studios'],['WIT STUDIO','CloverWorks'])

    def test_local_citations(self):
        from fields import apply_fields
        from copy import deepcopy
        index=self.before
        entries=read(ROOT/'rules/fields.json')['entries']
        for wid,title,grade in [('AN-8d1ebfa83ea695345d','오카이모노 판다!','A'),
                                ('AN-eeb4907ea4d0ec5bc3','무한전기 포트리스','B'),
                                ('AN-f848c146bbb2dac34a','스쿨걸 스트라이커즈 Animation Channel','C')]:
            row=deepcopy(index[wid])
            self.assertEqual((row['ko'],row['grades']['ko']),(title,grade))
            entry=deepcopy(entries[wid])
            e=entry['fields']['ko']
            row['ko']=None
            e['rank']=4
            self.assertRaises(ValueError,apply_fields,{wid:row},{wid:entry})
            e['rank']='ABC'.index(grade)+1
            e['urls']=['https://www.tving.com.example.org/contents/fake']
            self.assertRaises(ValueError,apply_fields,{wid:row},{wid:entry})
        self.assertEqual(index['AN-fb34a99be67b761b5e']['edition']['supplement']['ko']['notation'],'season')

    def test_korean_usage_and_readings(self):
        from fields import apply_proposals,apply_fields,apply_preferences
        from copy import deepcopy
        drafts=read(ROOT/'rules/ko-proposals.json')
        index={r['id']:r for r in self.records}
        with (ROOT/'data/ko-review.csv').open(encoding='utf-8-sig',newline='') as f:
            review=list(csv.DictReader(f))
            self.assertTrue(all(r['확인사항'] for r in review))
            pending=[r['작품ID'] for r in review]
            for r in review:
                if r['원제'].startswith('みんなのうた'):
                    self.assertEqual(r['확인사항'],'프로그램과 개별 곡명')
        self.assertCountEqual(pending,[w for w,r in index.items() if r['year']>=2000 and not r['ko']])
        self.assertEqual(pending,sorted(pending,key=lambda w:index[w]['format']!='TVA'))
        index=self.before
        for w,p in read(ROOT/'rules/ko-preferences.json').items():
            row=deepcopy(index[w])
            if 'ko_preference' in row['edition']:
                self.assertEqual((row['ko'],row['grades']['ko']),(p['value'],'C'))
                self.assertIn(p['previous'],row['aliases'])
                self.assertTrue(set(p['urls'])<=set(row['sources']['ko']))
            row['grades']['ko']='A'
            row['ko']=p['previous']
            apply_preferences({w:row},{w:p})
            self.assertEqual(row['ko'],p['previous'])
        for w,e in drafts.items():
            r=index[w]
            if 'reading_of' in e:
                if r['ko']==e['reading_of']:self.assertIn(e['value'],r['search_aliases'])
            elif not r['ko']:
                self.assertEqual(r['edition']['ko_proposal'],e['value'])
                self.assertFalse(r['grades']['ko'])
            if r['ko']:self.assertNotIn('ko_proposal',r['edition'])
        r=next(r for r in self.records if 'ko_proposal' in r['edition'])
        w=r['id']
        hits=call('search_anime',dict(q=r['edition']['ko_proposal'],year=r['year'],limit=20))
        self.assertTrue(any(h['id']==w and not h['ko'] and h['ko_proposal'] for h in hits['results']))
        self.assertNotIn('ko',[e['field'] for e in call('article_brief',dict(id=w))['evidence']])
        r=deepcopy(r)
        r['edition'].pop('ko_proposal')
        r['ko']='승인명'
        apply_proposals({w:r},{w:drafts[w]})
        self.assertNotIn('ko_proposal',r['edition'])
        r['year']+=1
        self.assertRaises(ValueError,apply_proposals,{w:r},{w:drafts[w]})
        hits=call('search_anime',dict(q='페이트 제로',year=2011))
        self.assertTrue(any(h['original'].startswith('Fate/Zero') for h in hits['results']))
        w=next(w for w,e in drafts.items() if e.get('reading_of')=='PSYCHO-PASS 2')
        entry=read(ROOT/'rules/fields.json')['entries'][w]
        item=deepcopy(index[w])
        self.assertEqual(item['ko'],'PSYCHO-PASS 2')
        entry['fields']['ko']['source']='interwiki'
        self.assertRaises(ValueError,apply_fields,{w:item},{w:entry})

    def test_domestic_editions(self):
        from urllib.parse import urlsplit
        known=set()
        for r in self.records:
            e=r['edition'].get('supplement',{}).get('ko',{})
            if 'basis' not in e:continue
            self.assertEqual((e['source'],e['rank'],r['grades']['ko']),('ko-service',1,'A'))
            self.assertTrue(set(e['urls'])<=set(r['sources']['ko']))
            self.assertNotRegex(r['ko'],r'방송 예정|판매종료| \d+화$|\| TVING|^\[자막\]')
            url=e['urls'][0]
            u=urlsplit(url)
            self.assertEqual(u.scheme,'https')
            if e['basis']=='schedule':
                self.assertIn(u.hostname,('www.aniboxtv.com','www.anionetv.com'))
                self.assertEqual(u.path,'/schedule/weekly/')
                self.assertRegex(u.query,r'^n=\d{4}-\d\d-\d\d$')
                self.assertGreaterEqual(u.query[2:],r['date'])
            elif e['basis']=='program':
                self.assertEqual(u.hostname,'www.animaxtv.co.kr')
                self.assertRegex(u.path,r'^/content/\d+$')
            else:
                self.assertEqual(e['basis'],'service')
                self.assertIn(u.hostname,('www.tving.com','watcha.com','www.netflix.com',
                    'www.disneyplus.com','www.primevideo.com','tv.apple.com','help.laftel.net'))
            token=(url,r['ko'] if e['basis']=='schedule' or u.hostname=='help.laftel.net' else '')
            self.assertNotIn(token,known)
            known.add(token)
        reviewed={(r['ko'],r['format']) for r in self.before.values()}
        for ko,fmt in [('약사의 혼잣말 2기','TVA'),('하이큐!! 재능과 센스','극장판'),
                       ('정글은 언제나 맑음 뒤 흐림 디럭스','OVA'),('프리즘 윤무곡','ONA')]:
            self.assertIn((ko,fmt),reviewed)

    def test_genre_rules(self):
        from fields import genre_values
        self.assertEqual(genre_values(['코메디']),genre_values(['코미디']))
        combined=genre_values(['코미디','로맨스'])
        explicit=genre_values(['러브 코미디'])
        self.assertEqual(explicit['genre_codes'],['ROM','COM'])
        self.assertEqual(combined['genres'],explicit['genres'])
        self.assertEqual(combined['subgenres'],[])
        self.assertEqual(explicit['subgenres'],['러브 코미디'])
        self.assertRaises(ValueError,genre_values,['이세계'])
        self.assertRaises(KeyError,genre_values,['등록되지 않은 분류'])

    def test_indexes(self):
        index={}
        for file in (ROOT/'index/works').glob('*.json'):
            bucket=read(file)
            self.assertTrue(all(k[3:6]==file.stem for k in bucket))
            index.update(bucket)
        redirects=read(ROOT/'data/redirects.json')
        self.assertEqual(len(self.hidden),self.m['excluded'])
        for w,part in read(ROOT/'rules/parts.json').items():
            if part['target'] not in self.hidden:self.assertIn(index.pop(w)['redirect'],index)
        for w,r in self.hidden.items():
            self.assertEqual(index.pop(w),dict(id=w,excluded=r['reason']))
        self.assertEqual(len(index),len(self.records)+len(redirects))
        for old,current in redirects.items():
            self.assertEqual(index.pop(old),dict(id=old,redirect=current))
            self.assertIn(old,index[current]['merged_ids'])
        self.assertEqual(len(redirects),self.m['merged'])
        self.assertEqual(len(index)+len(redirects)+len(self.hidden),self.m['source_rows']+self.m['additions'])
        for row in self.records:self.assertEqual(index[row['id']],row)
        seen=[]
        for file in (ROOT/'index/years').glob('*.tsv'):
            with file.open(encoding='utf8',newline='') as f:
                for row in csv.DictReader(f,delimiter='\t'):
                    seen.append(row['id'])
                    self.assertEqual(str(index[row['id']]['year']),file.stem)
        self.assertCountEqual(seen,index.keys())

    def test_catalog_relationships(self):
        import build
        byid={r['id']:r for r in self.records}
        original={r['id'] for r in rows(build.SOURCE)}
        expected=original|{a['id'] for a in read(ROOT/'rules/reviewed.json')['additions']}
        self.assertEqual(expected,set(byid)|set(read(ROOT/'data/redirects.json'))|set(self.hidden))
        seen=[]
        published=set(build.series_ids())
        live={r['series_id'] for r in self.records}
        for file in (ROOT/'index/series').glob('*.json'):
            for sid,family in read(file).items():
                self.assertEqual(sid[3:5],file.stem)
                published.remove(sid)
                if isinstance(family,dict):
                    self.assertTrue(family.get('excluded') or family['redirect'] in live)
                    continue
                for entry in family:
                    r=byid[entry['id']]
                    self.assertEqual(entry,build.summary(r))
                    self.assertEqual(sid,r['series_id'])
                    self.assertEqual(len(family),r['series_size'])
                    seen.append(r['id'])
        self.assertCountEqual(seen,byid.keys())
        self.assertFalse(published)
        events=set()
        for r in self.records:
            for q,status in build.appearances(r):
                self.assertRegex(q,r'^\d{4}Q[1-4]$')
                if status in ['continuing','estimated','resumed'] and r['quarter']:self.assertGreater(q,r['quarter'])
                self.assertNotIn((r['id'],q),events)
                events.add((r['id'],q))
        for f in (ROOT/'index/quarters').glob('*.tsv'):
            with f.open(encoding='utf8',newline='') as stream:
                for entry in csv.DictReader(stream,delimiter='\t'):
                    r=byid[entry['id']]
                    self.assertEqual(dict(build.appearances(r))[f.stem],entry['status'])
                    events.remove((r['id'],f.stem))
        self.assertFalse(events)

    def test_tva_evidence(self):
        from fields import check_title_evidence
        byid=self.before
        self.assertEqual(next(r['date'] for r in self.records if r['id']=='AN-bb2517625e2fcbcca1'),'2015-03-19')
        self.assertEqual(byid['AN-0ec195b084fe574c1e']['grades']['ko'],'A')
        self.assertIn(byid['AN-d9f6354084d03c9105']['grades']['ko'],('A','B'))
        self.assertEqual(byid['AN-0bbbe00de052328192']['ko'],'RWBY Volume 1-3: The Beginning')
        wid='AN-acf1df52b14822c683'
        checks=call('article_brief',dict(id=wid))['needs_verification']
        if call('get_anime',dict(id=wid))['edition'].get('supplement',{}).get('ko',{}).get('notation')=='season':
            self.assertTrue(any('편집명' in check for check in checks))
        for source,url in [('ko-lexicon','https://anidb.net/search'),
                           ('ko-institution','https://news.seoul.go.kr/search'),
                           ('ko-local','https://watcha.com/search')]:
            with self.assertRaises(ValueError):
                check_title_evidence(wid,dict(source=source,urls=[url]))

    def test_curation(self):
        from curation import automatic,curate
        from aaf import record
        plan=read(ROOT/'rules/curation.json')
        byid={r['id']:r for r in self.records}
        counts=Counter(r['reason'] for w,r in self.hidden.items() if r['source_id']==w)
        self.assertEqual(counts,self.m['excluded_works'])
        for r in self.records:
            self.assertIsNone(automatic(r))
            if r['ko']:self.assertNotIn('ko_proposal',r['edition'])
            for field,proof in r['edition'].get('supplement',{}).items():
                via=proof.get('via',r['id'])
                self.assertIn(via,[r['id'],*r['merged_ids']])
                source=self.before[via]
                actual=r['edition'].get('studio_credits',r[field]) if field=='studios' else r[field]
                self.assertEqual(source[field],actual)
                self.assertEqual(source['grades'][field],r['grades'][field])
                self.assertEqual(source['edition']['supplement'][field]['urls'],proof['urls'])
        for w,code in [('AN-dc5484bf2cf66a52a2','repeat'),('AN-ab519a2afdc7e56e15','joint')]:
            self.assertEqual(self.hidden[w]['reason'],code)
            with self.assertRaisesRegex(ValueError,'excluded.tsv'):record(w)
        self.assertEqual(record('AN-d906dc1c947dda8d1a')['id'],'AN-34bd2db019612894b6')
        self.assertEqual(byid['AN-4493d897698e8b2a30']['format'],'TV 스페셜')
        self.assertEqual(byid['AN-c06630bfa9a45ebe38']['date'],'2021-01-05')
        self.assertEqual(byid['AN-fd655b7827e0d64fe4']['format'],'극장판')
        self.assertEqual(sorted(r['date'] for r in self.records if '黒子のバスケ' in r['original']
                                and 'ウインターカップ総集編' in r['original']),
                         ['2016-09-03','2016-10-08','2016-12-03'])
        for w in ['AN-46b2e3668fb1116f95','AN-eefbb7b090242edb2c','AN-a35a8315875b2bdf96','AN-c4bf746fbfec319138']:
            self.assertIn(w,byid)
        for title,expected in [('みんなのうた「曲」','music'),('みんなのうた♪絵本シアター',None),
                               ('番組（再）','repeat'),('アンコール',None),('新作スペシャル',None)]:
            self.assertEqual(automatic(dict(original=title,format='TVA')),expected)
        plan['identity'][next(iter(plan['identity']))][0]='changed'
        with self.assertRaisesRegex(ValueError,'Recheck edition'):curate(self.before,{},{},[],plan)

    def test_series_search(self):
        for term in ['내청코','역내청','Oregairu','俺ガイル','역시 내 청춘 러브코메디는 잘못됐다']:
            hits=call('search_anime',dict(q=term))
            self.assertGreaterEqual(hits['total'],6)
            self.assertEqual(len({h['series_id'] for h in hits['results']}),1)
        first=call('get_anime',dict(id='AN-fadb73bb03e4ca866a'))
        family=call('get_series',dict(id=first['id']))
        self.assertEqual(family,call('get_series',dict(id='내청코')))
        self.assertEqual(family,call('get_series',dict(id=first['series_id'])))
        reviewed=[r for r in family['results'] if 'order' in r['edition']]
        self.assertEqual([r['edition']['order'] for r in reviewed],list(range(1,7)))
        self.assertEqual([r['date'] for r in reviewed if r['format']=='OVA'],['2013-09-19','2016-10-27','2023-04-27'])
        self.assertEqual(first['broadcast_day'],'2013-04-04')
        self.assertEqual(sum(r['edition']['episodes'] for r in reviewed),41)
        for q in ['어과초','나히아','소아온','강연금','리제로','귀칼','스파패','진격거','프리렌']:
            self.assertGreaterEqual(call('search_anime',dict(q=q))['total'],2)
        self.assertRaises(ValueError,call,'get_series',dict(id='../manifest'))
        self.assertEqual(call('get_anime',dict(id='AN-9e60b003ad3b213cde'))['id'],'AN-724ae94d65388c1c71')

    def test_quarter_search(self):
        options=dict(quarter='2013Q2',format='TVA')
        for q in ['진격거','내청코','발브레이브']:
            self.assertEqual(call('search_anime',dict(q=q,**options))['total'],1)
        self.assertEqual(call('search_anime',dict(q='발브레이브',year=2013))['total'],2)
        self.assertEqual(call('search_anime',dict(q='치하야후루',**options))['total'],0)
        self.assertEqual(call('search_anime',dict(q='치하야후루',status='continuing',**options))['total'],1)
        self.assertGreaterEqual(call('search_anime',options)['total'],60)
        self.assertRaises(ValueError,call,'search_anime',dict(quarter='2013Q5'))
        self.assertRaises(ValueError,call,'search_anime',dict(quarter='2013Q2',year=2024))
        self.assertRaises(ValueError,call,'search_anime',dict(status='continuing'))

    def test_languages(self):
        meta=self.overlay['meta']
        self.assertEqual(meta['upstream'],self.m['upstream'])
        self.assertEqual(meta['exported'],self.m['feed_rows'])
        self.assertEqual(meta['exported'],len(self.feed['items']))
        self.assertEqual(meta['license'],'https://creativecommons.org/licenses/by/4.0/')
        self.assertIn(meta['upstream'],(BG/'README.md').read_text(encoding='utf8'))
        grades=Counter()
        seen=set()
        for row,it in zip(self.overlay['items'],self.feed['items'],strict=True):
            self.assertNotIn(row['sourceRow'],seen);seen.add(row['sourceRow'])
            self.assertEqual(it['lang'],'ja')
            self.assertEqual(it['title'],row['ja'])
            self.assertNotIn('comment',it)
            self.assertTrue(set(it['titleTranslate'])<={'en','ja','ko'})
            self.assertEqual(it['titleTranslate'].get('ko',[]),row['ko'])
            if row['ko']:
                grades[row['grade']]+=1
                self.assertTrue(row['source'].startswith('https://'))
        self.assertEqual(grades,self.m['feed_grades'])
        self.assertEqual(sum(grades.values()),self.m['feed_ko'])

    def test_merge_guard(self):
        from unittest.mock import patch
        old=self.overlay['items'][0].copy()
        old.update(ko=['테스트'],grade='A',source='https://example.org')
        it=self.feed['items'][0]
        new=dict(it,title='Changed name')
        # Reuse the full snapshot size while simulating one colliding identity.
        incoming=[(i,s['key'],str(x['begin'])[:10],x) for i,(s,x) in
                  enumerate(zip(self.overlay['items'],self.feed['items']),1)]
        incoming[0]=(1,old['key'],it['begin'][:10],new)
        copy=dict(self.overlay,items=[old]+self.overlay['items'][1:])
        with patch('build.upstream_rows',return_value=incoming):
            result,side,changes=merge(self.feed,copy,self.feed,list(self.records),self.m['as_of'],'v1.0.0','0'*64)
        self.assertFalse(side['items'][0]['ko'])
        self.assertNotIn('ko',result['items'][0]['titleTranslate'])
        self.assertIn([old['key'],'identity-review',new['title']],changes)

    def test_reviewed_editions(self):
        from aaf import record
        plan=read(ROOT/'rules/editions.json')
        links=read(ROOT/'data/redirects.json')
        for target,group in plan['merges'].items():
            for old in group['ids']:
                self.assertEqual(links[old],target)
                self.assertEqual(record(old)['id'],target)
            self.assertNotIn(target,links)
        for a,b in [('AN-5e0709add417981178','AN-ee4d68785a53f9a5ea'),
                    ('AN-0315b0a0cbd564eef6','AN-9d7e2b25a02bf7f7e3'),
                    ('AN-7d3f081821a472b5d8','AN-de65a48402aac81d70'),
                    ('AN-2e50d656fc8867a7db','AN-bdbd86b0e01e047dcd')]:
            self.assertNotEqual(record(a)['id'],record(b)['id'])
        for old,day in [('AN-749bb3129d9e302b43','2008-05-24'),('AN-a21177f4b9f49b8307','2008-08-16'),
                        ('AN-6cd16648080884ce50','2009-08-08'),('AN-e6a58db426d456a625','2009-08-08')]:
            self.assertEqual(record(old)['date'],day)
        self.assertEqual(record('AN-0f1a1221589f32faed')['id'],'AN-22c146e8b148824fdf')
        self.assertEqual(record('AN-b4f971f76e60569ae9')['format'],'극장판')
        self.assertEqual(record('AN-92068e27b631f98ee3')['id'],'AN-72a090d8faaacda14b')
        self.assertEqual(record('AN-da90725f4076b9e8c5')['listing'],'special')
        self.assertEqual(record('AN-d0ab11aada59b899ea')['year'],2016)
        self.assertNotIn('시즌 2',record('AN-d0ab11aada59b899ea')['ko'])
        self.assertNotIn('얼터너터브',record('AN-bfdfe5f1d377e66f18')['ko'])
        ep=record('AN-d60143c1dea78fa99a')
        self.assertEqual(ep['id'],'AN-d4996cd4edef88fcc8')
        self.assertNotIn('12화',ep['ko'])
        self.assertIn('2015Q4',ep['continuing'])
        self.assertIn('2009Q3',record('AN-f9fe3ff6f1439e1dc5')['continuing'])
        season=record('AN-1406e76884ffbd574b')
        self.assertEqual(len([c for c in season['edition']['components'] if c['role']=='chapter']),5)
        self.assertIn({'name':'SHAFT','ko':'샤프트'},
                      call('article_brief',dict(id=season['id']))['studio_spellings'])

    def test_reviewed_families(self):
        from aaf import record,get_series
        with (ROOT/'rules/families.tsv').open(encoding='utf8',newline='') as f:
            for link in csv.DictReader(f,delimiter='\t'):
                a,b=map(record,(link['anchor'],link['member']))
                self.assertNotEqual(a['id'],b['id'])
                self.assertEqual(a['series_id'],b['series_id'],link)
        for a,b in [('AN-e039fc3eac73e91d8d','AN-525895ab680882e8f7'),
                    ('AN-653e448319447f7110','AN-2e21deaad5d0124564'),
                    ('AN-3bf19cf04ca3314458','AN-f30e9ef3e1cd9abe98')]:
            self.assertNotEqual(record(a)['series_id'],record(b)['series_id'])
        for old,work in [('AS-4f97f769cbbce638a4','AN-b1331ce2b947f24c99'),
                         ('AS-698bcaa5563261499a','AN-b1331ce2b947f24c99'),
                         ('AS-0ecc632d0ca112c9e3','AN-9878c2b650367df748')]:
            self.assertEqual(get_series(old),get_series(work))
        for w in ('AN-0e2b4bad4b1baad51f','AN-08705db2bcd1afb6df','AN-d5a4df837eef610a0a','AN-283a6516e0a6e3e3e7'):
            self.assertTrue(record(w)['original'].startswith('食戟のソーマ '))
            self.assertEqual(record(w)['series_id'],record('AN-c61137d9ac40628b54')['series_id'])

    def test_future_season_match(self):
        from families import season_root,link_families
        from unittest.mock import patch
        from io import StringIO
        titles=['未知の物語 第1期','未知の物語（第三期）','未知の物語 Season 4','未知の物語2',
                '未知の物語ファンタジー','未知の物語（OVA）','別の作品名','別の作品名','別の作品名 第2期']
        records={str(i):dict(id=str(i),original=t,format='TVA',year=2025,date=None,ko=None)
                 for i,t in enumerate(titles)}
        assigned={'0':('madb/A','madb'),'1':('wd/B','wd')}
        with patch('pathlib.Path.open',return_value=StringIO('anchor\tmember\n')):
            link_families(records,assigned,{})
        for i in ['1','2']:self.assertEqual(assigned[i][0],assigned['0'][0])
        for i in ['3','4','5','8']:self.assertNotIn(i,assigned)
        self.assertNotEqual(season_root('ABC+ 第2期')[0],season_root('ABC 第1期')[0])

    def test_titles(self):
        from edit import titles
        byid={r['id']:r for r in self.records}
        redirects=read(ROOT/'data/redirects.json')
        for e in titles():
            self.assertTrue(e['id'] in byid or e['id'] in redirects or e['id'] in self.hidden,e['id'])
            if e['id'] in byid:self.assertEqual((byid[e['id']]['ko'],byid[e['id']]['edition']['ko_edit']),(e['ko'],e['link']))

    def test_search(self):
        result=call('search_anime',dict(q='Frieren',year=2023))
        self.assertTrue(any(r['id']=='AN-0681a4ed1eab16e3d3' for r in result['results']))
        self.assertEqual(call('search_anime',dict(q='슬레 이어즈',year=1995))['results'][0]['original'],'スレイヤーズ')
        self.assertEqual(call('search_anime',dict(genre='코메디'))['total'],call('search_anime',dict(genre='코미디'))['total'])
        self.assertRaises(ValueError,call,'search_anime',dict(q='a',limit=999))
        self.assertRaises(ValueError,call,'get_anime',dict(id='../manifest.json'))

    def test_mcp(self):
        def req(i,method,**params):return dict(jsonrpc='2.0',id=i,method=method,params=params)
        args=dict(id='AN-0681a4ed1eab16e3d3')
        msgs=[req(1,'initialize',protocolVersion='2025-06-18'),dict(jsonrpc='2.0',method='notifications/initialized'),
              req(2,'tools/list'),req(3,'tools/call',name='search_anime',arguments=dict(q='장송의 프리렌',year=2023)),
              req(4,'tools/call',name='get_anime',arguments=args),req(5,'tools/call',name='article_brief',arguments=args),
              req(6,'tools/call',name='get_series',arguments=args),
              req(7,'tools/call',name='search_anime',arguments=dict(q='내청코',quarter='2013Q2')),
              req(8,'tools/call',name='get_anime',arguments=dict(id='bad'))]
        proc=subprocess.run([sys.executable,str(ROOT/'aaf.py'),'mcp'],input=''.join(dump(m)+'\n' for m in msgs).encode(),
                            stdout=subprocess.PIPE,timeout=60,check=True)
        replies=[json.loads(line)['result'] for line in proc.stdout.splitlines()]
        self.assertEqual(len(replies),8)
        self.assertEqual(len(replies[1]['tools']),4)
        self.assertGreaterEqual(json.loads(replies[5]['content'][0]['text'])['total'],2)
        self.assertEqual(json.loads(replies[6]['content'][0]['text'])['total'],1)
        search,row,brief=[json.loads(r['content'][0]['text']) for r in replies[2:5]]
        self.assertEqual(search['results'][0]['id'],args['id'])
        self.assertEqual(row['original'],'葬送のフリーレン 第1期')
        self.assertTrue(brief['evidence'])
        self.assertTrue(replies[-1]['isError'])

if __name__=='__main__':unittest.main(verbosity=2)
