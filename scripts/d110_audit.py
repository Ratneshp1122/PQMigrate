"""Publish aggregate evidence without repository source or identifiers of reviewers."""
import csv, json, sys
from collections import Counter
from d110_results import read, sites, manifest, work, STUDY, ROOT, SECTORS, summarize, save, validate


def audit():
    data=[]
    issues=Counter()
    for r in manifest():
        n=103+SECTORS.index(r['sector'])
        with (STUDY/f'D{n}_BASELINE.csv').open() as f:
            baseline=next(x for x in csv.DictReader(f) if x['repository']==r['repository'])
        folder=work(r)
        row=summarize(r)
        assert {k:str(v) for k,v in row.items()}==baseline, r['repository']
        series='native' if row['runtime']=='local' else 'baseline'
        if row['status'] in ('failed','timeout'):
            log=(folder/(series+'.log')).read_text(errors='replace')
            reason='snapshot limit' if 'Snapshot acquisition limit exceeded' in log else row['status']
            issues[r['repository'],reason]+=1
            if (folder/'scoped/success').exists():
                row=summarize(r,'scoped')
                series='scoped'
                assert row['status']=='partial'
        if row['snapshot']:
            report=read(folder/series/'report.json')
            for error in report['errors']:
                issues[r['repository'],'syntax' if 'syntax' in str(error).lower() else 'other analyzer error']+=1
            for x in sites(report).values():
                if x['role']=='unknown':
                    issues[r['repository'],'unanswered '+x['operation']]+=1
            if row['excluded']:
                issues[r['repository'],'non-Go or generated or oversized' if series=='scoped' else 'oversized']+=row['excluded']
            if row['skipped']:
                issues[r['repository'],'scanner skipped']+=row['skipped']
        data.append(dict(**row,scope=series,first_attempt=baseline['status']))
    for sector in SECTORS:
        validate([x for x in data if x['sector']==sector])
    assert len({r['engine'] for r in data if r['engine']})==1
    save(STUDY/'D106_RESULTS.csv',data)
    save(STUDY/'D106_ISSUES.csv',[dict(repository=k[0],issue=k[1],count=v) for k,v in sorted(issues.items())])
    return data


def compare(before,after):
    old,new=sites(before),sites(after)
    if any(k not in new or (x['role']!='unknown' and new[k]['role']!=x['role']) for k,x in old.items()):
        raise ValueError('missing site or changed answer')
    return len(new)-len(old),sum(v['role']!='unknown' for v in new.values())-sum(v['role']!='unknown' for v in old.values())


def replay():
    rows=[]
    for r in manifest():
        folder=work(r)
        if not (folder/'local-replay/success').exists():
            continue
        before,after=[summarize(r,x) for x in ('baseline' if not (folder/'native/success').exists() else 'native','local-replay')]
        assert before['snapshot']==after['snapshot'] and before['engine']!=after['engine']
        assert before['files']==after['files'] and before['errors']>=after['errors']
        extra,answers=compare(*(read(folder/x/'report.json') for x in ('baseline' if not (folder/'native/success').exists() else 'native','local-replay')))
        rows.append(dict(repository=r['repository'],snapshot=before['snapshot'],old_engine=before['engine'],
            new_engine=after['engine'],operations=before['operations'],answered=before['answered'],added_sites=extra,added_answers=answers))
    assert len(rows)>=3 and {r['sector'] for r in manifest() if r['repository'] in {x['repository'] for x in rows}}==set(SECTORS)
    save(STUDY/'D108_REGRESSION.csv',rows)
    return rows


def publish(data):
    keys=['files','operations','answered','unknown','errors','excluded','leads','candidates','skipped']
    summaries=[]
    for sector in SECTORS:
        subset=[r for r in data if r['sector']==sector]
        summaries.append(dict(sector=sector,complete=sum(r['status']=='complete' for r in subset),
            **{k:sum(r[k] for r in subset) for k in keys}))
    result={'sectors':summaries,'projects':data}
    (ROOT/'frontend/src/study110.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    html=(ROOT/'scripts/d110_dashboard.html').read_text(encoding='utf8')
    (STUDY/'D110_DASHBOARD.html').write_text(html.replace('__STUDY__',json.dumps(data).replace('<',r'\u003c')),encoding='utf8')
    return summaries


if __name__=='__main__':
    if sys.argv[1]=='audit':
        audit()
    elif sys.argv[1]=='replay':
        print(replay())
    elif sys.argv[1]=='publish':
        print(publish(audit()))
