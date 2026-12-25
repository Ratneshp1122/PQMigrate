"""Portable release checks. No downloaded source trees or live services required."""
import csv, hashlib, json
from pathlib import Path
from d110 import STUDY, ROOT, manifest, SECTORS

def records(path):
    with (STUDY/path).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def verify():
    pins={r['repository']:r['commit'] for r in manifest()}
    data=records('D106_RESULTS.csv')
    base=[r for n in range(103,106) for r in records(f'D{n}_BASELINE.csv')]
    for rows in (base,data):
        assert len(rows)==54 and {r['repository']:r['commit'] for r in rows}==pins
        assert len({r['engine'] for r in rows if r['engine']})==1
        for r in rows:
            assert int(r['operations'])==int(r['answered'])+int(r['unknown'])
            assert r['status'] in ('complete','partial','no_analyzed_files','failed','timeout')
            assert (r['status'] in ('failed','timeout'))==(not r['snapshot'])
    ui=json.loads((ROOT/'frontend/src/study110.json').read_text(encoding='utf8'))
    assert data==[{k:str(v) for k,v in r.items()} for r in ui['projects']]
    offline=(STUDY/'D110_DASHBOARD.html').read_text(encoding='utf8')
    assert json.dumps(ui['projects']) in offline
    for r,b in zip(data,base):
        assert r['repository']==b['repository'] and r['first_attempt']==b['status']
        assert r['archive']==b['archive']
        if r['scope']=='scoped':
            assert b['status'] in ('failed','timeout') and r['status']=='partial'
        else:
            assert all(r[k]==v for k,v in b.items())
    replay=records('D108_REGRESSION.csv')
    index={x['repository']:x for x in data}
    assert set(SECTORS)=={index[x['repository']]['sector'] for x in replay}
    for r in replay:
        original=index[r['repository']]
        assert r['old_engine']==original['engine']!=r['new_engine']
        assert r['snapshot']==original['snapshot']
        assert min(int(r['added_sites']),int(r['added_answers']))>=0
    print('Verified 54 revisions, baseline, scoped retries, regression sample and dashboard parity.')

if __name__=='__main__':
    verify()
    paths=sorted(p for p in STUDY.glob('D1[01][0-9]_*') if p.name.startswith(('D101_','D103_','D104_','D105_','D106_','D108_','D110_DASHBOARD')))
    paths.append(ROOT/'frontend/src/study110.json')
    (STUDY/'D110_SHA256.txt').write_text(''.join(
        hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()+'  '+p.relative_to(ROOT).as_posix()+'\n'
        for p in paths),encoding='utf8')
