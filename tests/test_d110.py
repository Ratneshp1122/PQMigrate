import io,tarfile,pytest
from scripts.d110 import manifest,unpack

def test_d102(tmp_path):
    assert len(manifest())==54
    for path in ['bad/file.py','repo-abc/../bad.py','repo-abc/a.py']:
        with tarfile.open(tmp_path/'x','w:gz') as t:
            m=tarfile.TarInfo(path)
            m.size=2
            t.addfile(m,io.BytesIO(b'ok'))
        if path.endswith('/a.py'):
            unpack(tmp_path/'x',tmp_path,'abc')
            assert (tmp_path/'a.py').read_bytes()==b'ok'
        else:
            with pytest.raises(ValueError):
                unpack(tmp_path/'x',tmp_path,'abc')

import csv
from pathlib import Path

STUDY=Path(__file__).resolve().parents[1]/'docs/research/study44'


def read_csv(name):
    with (STUDY/name).open() as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize('day,sector',[(103,'cryptography'),(104,'banking-payments'),(105,'certificates')])
def test_study_cohorts(day,sector):
    rows=read_csv(f'D{day}_BASELINE.csv')
    pins={r['repository']:r['commit'] for r in manifest() if r['sector']==sector}
    assert len(rows)==18 and {r['repository']:r['commit'] for r in rows}==pins
    for x in rows:
        assert x['status']!='missing'
        assert int(x['answered'])+int(x['unknown'])==int(x['operations'])
        assert len(x['archive'])==64


def test_d106_preserve_retries():
    rows=read_csv('D106_RESULTS.csv')
    assert len(rows)==len(set(r['repository'] for r in rows))==54
    original={x['repository']:x for d in (103,104,105) for x in read_csv(f'D{d}_BASELINE.csv')}
    for x in rows:
        assert x['first_attempt']==original[x['repository']]['status']
        if x['scope']=='scoped':
            assert x['status']=='partial' and int(x['excluded'])>0
        if x['status']=='complete':
            assert not any(int(x[k]) for k in ('excluded','skipped','errors'))


@pytest.mark.parametrize('name,expected',[('Ed448','signature'),('X448','key_establishment'),
    ('ED25519','signature'),('X25519','key_establishment'),('RSA','unknown'),('EC','unknown')])
def test_d107(name,expected):
    from pqc_migration_tool.scanner.platform_calls import java_calls, Parser, Language, tree_sitter_java
    def scan(algorithm,package='java.security'):
        code='import '+package+'.KeyPairGenerator; class Demo {void f() { KeyPairGenerator g=KeyPairGenerator.getInstance('+algorithm+'); KeyPair pair=g.generateKeyPair(); }}'
        tree=Parser(Language(tree_sitter_java.language())).parse(code.encode())
        return [r[4] for r in java_calls(tree.root_node) if r[3]=='generate']
    assert scan('"'+name+'"')==[expected]
    assert scan('dynamicName')==['unknown']
    assert not scan('"'+name+'"','fake')


def test_d108():
    rows=read_csv('D108_REGRESSION.csv')
    assert len(rows)>=3
    for x in rows:
        assert x['old_engine']!=x['new_engine']
        assert int(x['added_sites'])>=0 and int(x['added_answers'])>=0


def test_d109():
    import json
    ui=json.loads((STUDY.parents[2]/'frontend/src/study110.json').read_text())
    rows=read_csv('D106_RESULTS.csv')
    assert [{k:str(v) for k,v in x.items()} for x in ui['projects']]==rows
    for group in ui['sectors']:
        batch=[x for x in rows if x['sector']==group['sector']]
        assert len(batch)==18
        assert group['complete']==sum(x['status']=='complete' for x in batch)
        for k in ('files','operations','answered','unknown','errors','excluded','leads','candidates','skipped'):
            assert group[k]==sum(int(x[k]) for x in batch)
