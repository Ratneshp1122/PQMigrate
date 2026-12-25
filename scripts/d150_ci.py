"""Offline regression policy for same-revision replay rows."""
def regressions(rows):
    errors=[]
    for r in rows:
        for key in ('lost','changed','new_errors','missing_sites'):
            if r[key]:errors.append([r['repository'],key])
        if not r['matched']:errors.append([r['repository'],'snapshot mismatch'])
    return errors
