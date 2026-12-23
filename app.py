import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import analytics as a

st.set_page_config(page_title='GrowthPulse | Growth Intelligence',layout='wide')
st.markdown('''<style>div[data-testid="stMetric"] {background:#f1edf8;border:1px solid #dfd5ed;border-radius:12px;padding:16px;} div[data-testid="stMetricValue"]{font-size:1.65rem;} </style>''',unsafe_allow_html=True)
@st.cache_data
def data(): return a.load()
d=data()
if not a.validate(d).passed.all(): st.error('Data validation failed.'); st.stop()
st.sidebar.title('GROWTHPULSE')
st.sidebar.caption('Beauty ecommerce | 2025')
page=st.sidebar.radio('Workspace',['Executive overview','Acquisition & funnel','Retention & customer value','Growth experiments','Regional & category playbook','Methodology'])
st.sidebar.divider(); st.sidebar.caption('Independent portfolio case study by Garema Dogra. Fully synthetic; no affiliation with Purplle.')
st.title('GROWTHPULSE'); st.caption('E-commerce growth and retention intelligence | Synthetic data')
st.header(page)

def chart(fig):
    fig.update_layout(template='plotly_white',margin=dict(l=12,r=12,t=35,b=15)); st.plotly_chart(fig,use_container_width=True)
def table(x): st.dataframe(x.round(2),hide_index=True,use_container_width=True)
def metrics(items):
    for col,(label,value) in zip(st.columns(len(items)),items): col.metric(label,value)
def cityfilter():
    cities=st.multiselect('Market',sorted(d.city.unique()),default=sorted(d.city.unique()))
    if not cities: st.info('Choose at least one market.'); st.stop()
    return d[d.city.isin(cities)]

if page=='Executive overview':
    x=cityfilter(); orders=int(x.purchase.sum()); buyers=a.first_orders(x); v=a.value90(x)
    metrics([('Sessions',f'{len(x):,}'),('Purchases',f'{orders:,}'),('Conversion',f'{100*x.purchase.mean():.2f}%')]); metrics([('Revenue (INR)',f'{x.revenue.sum():,.0f}'),('Observed buyers',f'{len(buyers):,}'),('90-day repeat rate',f'{100*v.repeat.mean():.2f}%')])
    x=x.assign(month=x.date.dt.to_period('M').astype(str)); trend=x.groupby('month').agg(revenue=('revenue','sum'),orders=('purchase','sum'),sessions=('session_id','size')).reset_index(); trend['conversion_pct']=100*trend.orders/trend.sessions
    chart(px.line(trend,x='month',y='revenue',markers=True,title='Monthly sales revenue',color_discrete_sequence=['#7441ad']))
    f=a.funnel(x); chart(px.funnel(f,x='sessions',y='stage',title='Session-level conversion funnel',color_discrete_sequence=['#7441ad'])); table(f)
elif page=='Acquisition & funnel':
    x=cityfilter(); channels=st.multiselect('Funnel channels',sorted(x.channel.unique()),default=sorted(x.channel.unique())); z=x[x.channel.isin(channels)]
    if z.empty: st.info('Select channels with sessions.'); st.stop()
    f=a.funnel(z); chart(px.funnel(f,x='sessions',y='stage',title='Funnel by selected market and session channel',color_discrete_sequence=['#7441ad'])); table(f)
    st.subheader('Acquisition channel economics'); st.caption('All channels in selected markets. First-touch buyers use full customer history; ROAS uses session-channel revenue. Media CAC is spend per first-touch observed buyer, not incremental CAC. Organic CAC/ROAS are not estimated.')
    ac=a.acquisition(x); table(ac); chart(px.bar(ac,x='channel',y='conversion_pct',title='Session purchase conversion by channel',color_discrete_sequence=['#7441ad']))
    st.download_button('Download channel analysis',ac.to_csv(index=False),'acquisition.csv','text/csv')
elif page=='Retention & customer value':
    x=cityfilter(); matrix,sizes=a.retention(x); v=a.value90(x)
    metrics([('90-day mature buyers',f'{len(v):,}'),('90-day repeat rate',f'{100*v.repeat.mean():.2f}%'),('90-day contribution / buyer',f'INR {v.contribution.mean():,.2f}')]); st.caption('Observed 90-day contribution value proxy, not predicted lifetime value. Excludes acquisition costs. Only customers with full 90-day follow-up.')
    st.subheader('Monthly purchase retention cohorts'); st.caption('M0 is the first observed purchase month. M1+ shows unique buyers purchasing in that calendar month as a share of cohort size. Unobserved future periods are blank.')
    fig=go.Figure(go.Heatmap(z=matrix.values,x=matrix.columns,y=matrix.index,colorscale='Purples',zmin=0,zmax=100,hoverongaps=False,colorbar=dict(title='%'),hovertemplate='%{y} / %{x}: %{z:.1f}%<extra></extra>')); fig.update_yaxes(autorange='reversed'); chart(fig); st.dataframe(matrix.round(1),use_container_width=True)
    st.caption('Cohort sizes: '+', '.join(f'{k}: {n}' for k,n in sizes.items()))
    r=a.rfm(x); seg=r.groupby('segment').agg(customers=('customer_id','size'),avg_revenue=('monetary','mean')).reset_index(); chart(px.bar(seg,x='segment',y='customers',title='Rule-based RFM segments',color_discrete_sequence=['#7441ad'])); table(seg)
    st.download_button('Download cohort analysis',matrix.to_csv(),'retention.csv','text/csv')
elif page=='Growth experiments':
    st.caption('All enrolled markets combined. One randomized first session per customer, June to October 2025. Treatment simulates a simplified checkout. Primary outcome: purchase per assigned session. Guardrail: contribution per assigned session.')
    g,s=a.experiment(d); metrics([('Conversion lift',f'{s["lift_pp"]:+.2f} pp'),('95% confidence interval',f'{s["ci_low_pp"]:.2f} to {s["ci_high_pp"]:.2f} pp'),('Two-sided p-value',f'{s["p_value"]:.4f}')]); table(g); chart(px.bar(g,x='arm',y='conversion_pct',text_auto='.2f',color_discrete_sequence=['#7441ad']))
    metrics([('Sample ratio check p',f'{s["srm_p"]:.3f}'),('Contribution lift / session',f'INR {s["contribution_delta"]:+.2f}'),('Contribution p-value',f'{s["contribution_p"]:.4f}')]); st.info('In the synthetic experiment, treatment improves conversion and contribution. Recommend a real randomized replication with pre-registered success metrics, refund and delivery guardrails before rollout. Synthetic evidence is not evidence of real business impact.')
elif page=='Regional & category playbook':
    r=a.regional(d); table(r); chart(px.bar(r,x='city',y='conversion_pct',title='Regional purchase conversion',color_discrete_sequence=['#7441ad']))
    c=a.category(d); chart(px.bar(c,x='category',y='availability_pct',color='city',barmode='group',title='Category availability at session level')); table(c)
    st.subheader('Proposed next tests by market'); st.caption('Hypotheses based on synthetic diagnostics, not validated causal recommendations.')
    actions={'Bengaluru':'Test product discovery and personalized recommendations; monitor product-view-to-cart rate.','Hyderabad':'Test category merchandising and repeat-purchase reminders; monitor contribution and retention.','Chennai':'Test checkout entry UX; monitor cart-to-checkout rate.','Kochi':'Improve skincare availability; test in-stock recommendations and monitor cart conversion.','Kolkata':'Test checkout completion and makeup availability; monitor purchase conversion and contribution.'}
    for city,action in actions.items(): st.markdown(f'**{city}:** {action}')
    st.download_button('Download regional diagnostics',r.to_csv(index=False),'regional.csv','text/csv')
    st.subheader('Scenario: improve one funnel stage'); city=st.selectbox('Market',sorted(d.city.unique())); x=d[d.city==city]; f=a.funnel(x); stages=f.stage.iloc[1:].tolist(); stage=st.selectbox('Stage to improve',stages,index=1); lift=st.slider('Absolute stage conversion improvement (percentage points)',0.,15.,3.,.5); rates=f.step_conversion_pct.iloc[1:].to_numpy()/100; idx=stages.index(stage); rates[idx]=min(1,rates[idx]+lift/100); import numpy as np
    orders=len(x)*np.prod(rates); delta=orders-x.purchase.sum(); aov=x.revenue.sum()/x.purchase.sum(); metrics([('Incremental expected purchases',f'{delta:,.1f}'),('Incremental expected revenue',f'INR {delta*aov:,.0f}')]); st.caption('Illustrative scenario with unchanged traffic, downstream rates, order value and supply; not a forecast or causal estimate.')
else:
    st.markdown('**Source:** reproducible synthetic 2025 session records. One row per session, at most one purchase. Market assigned per customer. No real company data. SQL aggregation uses SQLite; Python/Pandas, SciPy and Plotly power the analysis.')
    st.markdown('**Definitions:** Conversion = purchases / sessions. Revenue is simulated sales before refunds (refunds not simulated). Contribution = revenue minus simulated variable product and fulfillment costs, before marketing. CAC = simulated paid-channel spend / first-touch observed buyers; ROAS = session-channel revenue / spend. Unpaid media cost is not total marketing cost. First observed purchase is not guaranteed lifetime first purchase.')
    st.markdown('**Limitations:** No real-world benchmarking, actual cost attribution, returns, long-term LTV or real experimentation. Calendar cohorts are descriptive, and December is the final observed month. The simulator holds other funnel rates fixed. No live Purplle data or integration.')
    table(a.validate(d)); st.download_button('Download synthetic session data',d.to_csv(index=False),'sessions.csv','text/csv')
