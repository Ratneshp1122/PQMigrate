"""Aggregate local reports without publishing source snippets."""
import csv,json,hashlib,re,sys
from collections import Counter
from pathlib import Path
from d110 import ROOT,BASE,STUDY,manifest,work,SECTORS
from compare_d41 import sites,save


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def summarize(r,series='baseline'):
    folder = work(r)
    if series=='baseline' and (folder/'native.exit').exists():
        series='native'
    a = folder/(r['commit']+'.tgz')
    out = folder/series
    result = dict(runtime='local' if series in ('native','local-replay') else 'docker',sector=r['sector'],repository=r['repository'],commit=r['commit'],language=r['language'],
        status='missing',files=0,leads=0,candidates=0,operations=0,answered=0,unknown=0,
        errors=0,excluded=0,skipped=0,snapshot='',engine='',archive=digest(a) if a.exists() else '')
    if not (out/'success').exists():
        code = folder/(series+'.exit')
        if code.exists():
            result['status']='timeout' if code.read_text()=='124' else 'failed'
        return result
    prov=read(out/'provenance.json')
    assert prov['source_commit']==r['commit']
    report=read(out/'report.json')
    counts=Counter(x['finding']['detection_type'] for x in report['records'])
    operations=sites(report)
    unknown=sum(v['role']=='unknown' for v in operations.values())
    skipped=report['skipped_files']
    result.update(files=report['files_scanned'],leads=counts['import_lead'],candidates=counts['operation_candidate'],
        operations=len(operations),unknown=unknown,answered=len(operations)-unknown,errors=len(report['errors']),
        excluded=len(read(out/'skips.json')),skipped=skipped if isinstance(skipped,int) else len(skipped),
        snapshot=prov['snapshot_sha256'],engine=prov['analyzer_tree_sha256'])
    result['status']='partial' if any(result[k] for k in ['errors','excluded','skipped']) else 'complete'
    if not result['files']:
        result['status']='no_analyzed_files'
    return result


def validate(rows):
    assert len(rows)==18 and len({x['repository'] for x in rows})==18
    for x in rows:
        assert x['status']!='missing', x['repository']
        assert x['answered']+x['unknown']==x['operations']
        if x['status'] not in ['failed','timeout']:
            assert len(x['snapshot'])==len(x['engine'])==len(x['archive'])==64
    print(rows[0]['sector'],Counter(x['status'] for x in rows),sum(x['operations'] for x in rows),flush=True)


if __name__=='__main__':
    n=int(sys.argv[1])
    group=SECTORS[n-103]
    rows=[summarize(r) for r in manifest() if r['sector']==group]
    validate(rows)
    save(STUDY/f'D{n}_BASELINE.csv',rows)
