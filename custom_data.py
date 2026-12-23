import io
import numpy as np
import pandas as pd
import analytics as a

COLS='session_id customer_id date city channel category first_session arm in_stock view cart checkout purchase revenue variable_cost media_cost'.split()
FLAGS='first_session in_stock view cart checkout purchase'.split()
NUM='revenue variable_cost media_cost'.split()
TEXT='session_id customer_id city channel category'.split()

def read_upload(raw):
    if len(raw)>15*1024*1024: raise ValueError('CSV must be at most 15 MB.')
    d=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False,nrows=100001,encoding='utf-8-sig')
    needed=set(COLS)-{'arm','first_session'}
    missing=needed-set(d.columns)
    if missing: raise ValueError('Missing columns: '+', '.join(sorted(missing)))
    if not 1<=len(d)<=100000: raise ValueError('Provide 1 to 100,000 session rows.')
    # Ignore extra columns and any experiment assignment from uploaded data.
    d=d[[c for c in COLS if c in d.columns and c not in ('arm','first_session')]].copy()
    for c in TEXT:
        d[c]=d[c].str.strip()
        if d[c].eq('').any() or d[c].str.len().gt(120).any(): raise ValueError(c+' must contain nonempty values of at most 120 characters.')
    for c in ('city','channel','category'):
        if d[c].nunique()>100: raise ValueError(c+' must contain at most 100 distinct values.')
    d['date']=pd.to_datetime(d.date,format='%Y-%m-%d',errors='coerce')
    if d.date.isna().any(): raise ValueError('Dates must be valid YYYY-MM-DD values.')
    if (d.date.max()-d.date.min()).days>3660: raise ValueError('Use a date range of no more than ten years.')
    for c in FLAGS[1:]:
        v=d[c].str.strip().str.lower().map({'true':True,'false':False,'1':True,'0':False})
        if v.isna().any(): raise ValueError(c+' must contain True/False or 1/0.')
        d[c]=v.astype(bool)
    for c in NUM:
        v=pd.to_numeric(d[c],errors='coerce')
        if not np.isfinite(v).all() or v.lt(0).any() or v.gt(1e12).any(): raise ValueError(c+' must contain finite nonnegative INR values up to 1 trillion.')
        d[c]=v.astype(float)
    d['arm']='Not enrolled'
    d['first_session']=False
    d.loc[d.sort_values(['date','session_id']).drop_duplicates('customer_id').index,'first_session']=True
    d=d[COLS]
    checks=a.validate(d)
    if not checks.passed.all(): raise ValueError('Failed checks: '+', '.join(checks.loc[~checks.passed,'check']))
    return d
