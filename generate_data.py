"""Reproducible synthetic beauty ecommerce sessions; no external company data."""
from pathlib import Path
import numpy as np
import pandas as pd

def generate(seed=11560, n=15000):
    rng=np.random.default_rng(seed)
    cities=['Bengaluru','Chennai','Hyderabad','Kochi','Kolkata']
    channels=['Paid Search','Paid Social','Organic Search','Direct','Referral']
    cats=['Skincare','Haircare','Makeup','Fragrance','Personal Care']
    base=pd.Timestamp('2025-01-01'); end=pd.Timestamp('2025-12-31')
    city=rng.choice(cities,n,p=[.30,.20,.22,.10,.18]); acquisition=rng.choice(channels,n,p=[.24,.30,.23,.15,.08]); start=rng.integers(0,365,n)
    rows=[]
    for i in range(n):
        # Heterogeneous engagement and a truncated observation window.
        extra=rng.poisson(4.4*(365-start[i])/365)
        days=np.r_[start[i], np.sort(start[i]+rng.integers(0,365-start[i],extra))]
        for j,day in enumerate(days):
            ch=acquisition[i] if j==0 else rng.choice(channels,p=[.12,.13,.22,.43,.10])
            cat=rng.choice(cats,p=[.32,.23,.22,.09,.14]); rows.append((f'U{i+1:05}',base+pd.Timedelta(days=int(day)),city[i],ch,cat,j==0))
    d=pd.DataFrame(rows,columns=['customer_id','date','city','channel','category','first_session'])
    d.insert(0,'session_id',[f'S{x+1:06}' for x in range(len(d))]); m=len(d)
    # Explicit randomized experiment: one eligible session per customer, first session only.
    eligible=d.first_session & d.date.between('2025-06-01','2025-10-31')
    d['arm']='Not enrolled'; d.loc[eligible,'arm']=rng.choice(['Control','Treatment'],eligible.sum())
    avail=np.where((d.city=='Kochi')&(d.category=='Skincare'),.78,np.where((d.city=='Kolkata')&(d.category=='Makeup'),.83,.96))
    d['in_stock']=rng.random(m)<avail
    pview=d.channel.map({'Paid Search':.81,'Paid Social':.67,'Organic Search':.79,'Direct':.82,'Referral':.78}).to_numpy()
    d['view']=rng.random(m)<pview
    pcart=np.where(d.category=='Fragrance',.27,.39)+np.where(d.first_session,-.035,.035)
    d['cart']=d.view & d.in_stock & (rng.random(m)<pcart)
    pcheckout=np.where(d.city.isin(['Chennai','Kochi']),.61,.73)
    d['checkout']=d.cart & (rng.random(m)<pcheckout)
    ppurchase=np.where(d.city=='Kolkata',.57,.72)+np.where(d.arm=='Treatment',.13,0)
    d['purchase']=d.checkout & (rng.random(m)<ppurchase)
    aov=d.category.map({'Skincare':850,'Haircare':650,'Makeup':760,'Fragrance':1150,'Personal Care':450}).to_numpy()
    d['revenue']=np.where(d.purchase,np.round(aov*rng.lognormal(0,.35,m),2),0.)
    d['variable_cost']=np.where(d.purchase,np.round(d.revenue*rng.uniform(.53,.72,m)+rng.uniform(40,85,m),2),0.)
    cost=d.channel.map({'Paid Search':22,'Paid Social':17,'Organic Search':0,'Direct':0,'Referral':0}).to_numpy()
    d['media_cost']=np.round(cost*rng.uniform(.8,1.2,m),2)
    d['date']=d.date.dt.strftime('%Y-%m-%d')
    return d
if __name__=='__main__':
    d=generate(); path=Path(__file__).parent/'sessions.csv'; d.to_csv(path,index=False); print(len(d), path)
