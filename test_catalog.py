"""Run offline, including a real stdio exchange. No GitHub credentials needed."""
import csv, json, re, subprocess, sys, unittest
from collections import Counter
from build import ROOT, BG, DATA, sha, read, rows, dump, merge
from aaf import call

class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=read(ROOT/'manifest.json')
        cls.records=list(rows())
        cls.overlay=read(BG/'ko-overlay.json')
        cls.feed=read(BG/'bangumi-ko.json')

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

    def test_indexes(self):
        index={}
        for file in (ROOT/'index/works').glob('*.json'):
            bucket=read(file)
            self.assertTrue(all(k[3:6]==file.stem for k in bucket))
            index.update(bucket)
        self.assertEqual(len(index),len(self.records))
        for row in self.records:self.assertEqual(index[row['id']],row)
        seen=[]
        for file in (ROOT/'index/years').glob('*.tsv'):
            with file.open(encoding='utf8',newline='') as f:
                for row in csv.DictReader(f,delimiter='\t'):
                    seen.append(row['id'])
                    self.assertEqual(str(index[row['id']]['year']),file.stem)
        self.assertCountEqual(seen,index.keys())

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
              req(6,'tools/call',name='get_anime',arguments=dict(id='bad'))]
        proc=subprocess.run([sys.executable,str(ROOT/'aaf.py'),'mcp'],input=''.join(dump(m)+'\n' for m in msgs).encode(),
                            stdout=subprocess.PIPE,timeout=60,check=True)
        replies=[json.loads(line)['result'] for line in proc.stdout.splitlines()]
        self.assertEqual(len(replies),6)
        self.assertEqual(len(replies[1]['tools']),3)
        search,row,brief=[json.loads(r['content'][0]['text']) for r in replies[2:5]]
        self.assertEqual(search['results'][0]['id'],args['id'])
        self.assertEqual(row['original'],'葬送のフリーレン 第1期')
        self.assertTrue(brief['evidence'])
        self.assertTrue(replies[-1]['isError'])

if __name__=='__main__':unittest.main(verbosity=2)
