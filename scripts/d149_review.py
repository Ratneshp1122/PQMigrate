"""Gate real evaluation independently of development coverage."""
from pathlib import Path
import csv,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab100.evaluation import evaluate,research_gate

def assessment(cases,expected_ids,additional_exposures):
    if not cases:return research_gate(None,443/623)
    study=ROOT/'docs/research/study44'
    excluded=set(additional_exposures)
    for path in [study/'D101_CANDIDATES.csv',study/'D80_REPLAY.csv',study/'D100R_PUBLIC.csv',
                 ROOT/'experiments/study44/versions/v2/repositories.csv']:
        with path.open() as f:
            excluded.update(x['repository'].replace('__','/').lower() for x in csv.DictReader(f))
    if any(r['repository'].lower() in excluded for r in cases):
        raise ValueError('development repository')
    return research_gate(evaluate(cases,excluded,expected_ids),443/623)
