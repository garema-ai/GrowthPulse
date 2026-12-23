from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from scipy.stats import binomtest, norm
from scipy.stats import ttest_ind

CUTOFF=pd.Timestamp('2025-12-31')
STAGES=['Sessions','Product view','Add to cart','Checkout','Purchase']

def load(path=None):
    d=pd.read_csv(path or Path(__file__).parent/'sessions.csv',parse_dates=['date']); return d

def validate(d):
    checks={'Unique sessions':d.session_id.is_unique,'Unique first session per customer':d.groupby('customer_id').first_session.sum().eq(1).all(),'Nested funnel':((~d.purchase|d.checkout)&(~d.checkout|d.cart)&(~d.cart|d.view)).all(),'No unavailable purchases':(~d.purchase|d.in_stock).all(),'Nonnegative financial fields':d[['revenue','variable_cost','media_cost']].ge(0).all().all(),'Revenue only on purchase':((d.revenue>0)==d.purchase).all(),'One experiment session per customer':d[d.arm!='Not enrolled'].customer_id.is_unique,'No missing fields':not d.isna().any().any(),'One city per customer':d.groupby('customer_id').city.nunique().eq(1).all()}
    return pd.DataFrame({'check':list(checks),'passed':list(checks.values())})

def sql_diagnostics(d):
    with sqlite3.connect(':memory:') as con:
        d.to_sql('sessions',con,index=False)
        return pd.read_sql_query('''SELECT city, COUNT(*) AS sessions, SUM(view) AS views, SUM(cart) AS carts, SUM(checkout) AS checkouts, SUM(purchase) AS orders, ROUND(100.0*SUM(purchase)/COUNT(*),2) AS conversion_pct, ROUND(SUM(revenue),2) AS revenue, ROUND(100.0*AVG(in_stock),2) AS availability_pct FROM sessions GROUP BY city ORDER BY conversion_pct ASC''',con)

def funnel(d):
    counts=np.array([len(d),d.view.sum(),d.cart.sum(),d.checkout.sum(),d.purchase.sum()]); prev=np.r_[counts[0],counts[:-1]]
    rates=np.divide(counts,prev,out=np.full(5,np.nan),where=prev>0)
    return pd.DataFrame({'stage':STAGES,'sessions':counts,'step_conversion_pct':100*rates,'dropoffs':prev-counts})

def first_orders(d):
    # First observed purchase, not verified lifetime first order.
    return d[d.purchase].sort_values(['date','session_id']).drop_duplicates('customer_id')[['customer_id','date','city','channel']].rename(columns={'date':'first_order','channel':'first_order_channel'})

def acquisition(d):
    # First-session source within full history; spend includes all paid sessions.
    first=d[d.first_session][['customer_id','channel']].rename(columns={'channel':'first_touch'})
    buyers=first_orders(d).merge(first,on='customer_id',how='left')
    g=d.groupby('channel').agg(sessions=('session_id','size'),orders=('purchase','sum'),session_revenue=('revenue','sum'),spend=('media_cost','sum'))
    g['first_observed_buyers']=buyers.groupby('first_touch').size().reindex(g.index,fill_value=0)
    g['conversion_pct']=100*g.orders/g.sessions
    g['media_cac']=g.spend.div(g.first_observed_buyers.replace(0,np.nan)).where(g.spend>0)
    g['session_roas']=g.session_revenue.div(g.spend.replace(0,np.nan))
    return g.reset_index()

def retention(d, cutoff=CUTOFF):
    f=first_orders(d); o=d[d.purchase][['customer_id','date']].merge(f[['customer_id','first_order']],on='customer_id')
    o['cohort']=o.first_order.dt.to_period('M'); o['age']=(o.date.dt.year-o.first_order.dt.year)*12+o.date.dt.month-o.first_order.dt.month
    size=f.groupby(f.first_order.dt.to_period('M')).size(); counts=o.groupby(['cohort','age']).customer_id.nunique().unstack(fill_value=0).reindex(index=size.index,columns=range(12),fill_value=0)
    result=counts.div(size,axis=0)*100
    for month in result.index:
        for age in result.columns:
            if month+age>cutoff.to_period('M'): result.loc[month,age]=np.nan
    result.index=result.index.astype(str); result.columns=[f'M{x}' for x in result.columns]; return result,size

def value90(d, cutoff=CUTOFF):
    f=first_orders(d); f=f[f.first_order+pd.Timedelta(days=89)<=cutoff]
    o=d[d.purchase].merge(f[['customer_id','first_order']],on='customer_id'); o=o[(o.date-o.first_order).dt.days.between(0,89)].copy(); o['margin']=o.revenue-o.variable_cost
    g=o.groupby('customer_id').agg(orders=('session_id','size'),revenue=('revenue','sum'),contribution=('margin','sum')).join(f.set_index('customer_id')[['city']]); g['repeat']=g.orders>1
    return g.reset_index()

def rfm(d, cutoff=CUTOFF):
    o=d[d.purchase].groupby('customer_id').agg(last_order=('date','max'),frequency=('session_id','size'),monetary=('revenue','sum')); o['recency']=(cutoff-o.last_order).dt.days
    o['segment']=np.select([(o.recency<=60)&(o.frequency>=3),(o.recency<=60)&(o.frequency==1),(o.recency>90)&(o.frequency>=2),o.recency>90],['Loyal active','Recent first-time','Lapsed repeat','Lapsed one-time'],default='Developing'); return o.reset_index()

def experiment(d):
    e=d[d.arm.isin(['Control','Treatment'])].copy(); e['contribution']=e.revenue-e.variable_cost
    g=e.groupby('arm').agg(n=('session_id','size'),orders=('purchase','sum'),contribution=('contribution','mean')); g['conversion_pct']=100*g.orders/g.n
    a,b=g.loc['Control'],g.loc['Treatment']; p1=a.orders/a.n; p2=b.orders/b.n; delta=p2-p1
    se=np.sqrt(p1*(1-p1)/a.n+p2*(1-p2)/b.n); pool=(a.orders+b.orders)/(a.n+b.n); se0=np.sqrt(pool*(1-pool)*(1/a.n+1/b.n)); p=2*norm.sf(abs(delta/se0))
    margin_p=ttest_ind(e.loc[e.arm=='Treatment','contribution'],e.loc[e.arm=='Control','contribution'],equal_var=False).pvalue
    return g.reset_index(),{'lift_pp':100*delta,'ci_low_pp':100*(delta-1.96*se),'ci_high_pp':100*(delta+1.96*se),'p_value':p,'srm_p':binomtest(int(b.n),int(a.n+b.n),.5).pvalue,'contribution_delta':b.contribution-a.contribution,'contribution_p':margin_p}

def category(d):
    g=d.groupby(['city','category']).agg(sessions=('session_id','size'),availability=('in_stock','mean'),orders=('purchase','sum'),revenue=('revenue','sum')).reset_index(); g['conversion_pct']=100*g.orders/g.sessions; g['availability_pct']=100*g.availability; return g.drop(columns='availability')

def regional(d):
    rows=[]
    for city,g in d.groupby('city'):
        f=funnel(g); a=category(g).sort_values('availability_pct').iloc[0]; rates=f.iloc[1:].set_index('stage').step_conversion_pct
        # Compare against network stage benchmarks, rather than biggest raw dropoff.
        bench=funnel(d).set_index('stage').step_conversion_pct; gaps=(bench-rates).dropna(); stage=gaps.idxmax(); gap=gaps.max()
        rows.append({'city':city,'conversion_pct':100*g.purchase.mean(),'revenue':g.revenue.sum(),'weakest_relative_stage':stage if gap>0 else 'No below-network stage','gap_pp':max(0,gap),'lowest_availability_category':a.category,'availability_pct':a.availability_pct})
    return pd.DataFrame(rows)
