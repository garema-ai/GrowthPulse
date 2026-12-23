import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import analytics as a
from html import escape
from custom_data import read_upload
import numpy as np

st.set_page_config(page_title='GrowthPulse | Growth Intelligence',layout='wide',initial_sidebar_state='collapsed')
st.markdown("""<style>
.stApp {background:#faf8f6; color:#292232;}
.block-container {max-width:1320px;padding-top:2.8rem;padding-bottom:3rem;}
.gp-hero {background:#30233c;color:#fff;border-radius:20px;padding:26px 30px;margin:0 0 16px;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap;}
.gp-kicker {font-size:11px;font-weight:700;letter-spacing:2px;color:#efb9ce;text-transform:uppercase;}
.gp-brand {font-size:36px;line-height:1.15;font-weight:750;letter-spacing:-1.3px;margin:7px 0;}
.gp-sub {font-size:14px;color:#e8dfe9;}
.gp-period {font-size:12px;color:#fff;border:1px solid #756580;border-radius:9px;padding:12px 15px;line-height:1.6;}
.gp-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:8px 0 18px;}
.gp-tile {background:white;border:1px solid #e7e0e5;border-radius:14px;padding:16px 18px;border-top:3px solid #ae6488;min-width:0;}
.gp-tile:nth-child(3n+2) {border-top-color:#8970b8;}
.gp-tile:nth-child(3n) {border-top-color:#478b7e;}
.gp-label {font-size:12px;color:#695d70;font-weight:600;}
.gp-value {font-size:clamp(21px,2.4vw,34px);font-weight:720;line-height:1.3;color:#30233c;overflow-wrap:anywhere;margin:4px 0;}
.gp-note {font-size:11px;color:#736779;}
.gp-insight {background:#f4e9ef;border-left:4px solid #ae6488;border-radius:8px;padding:14px 18px;margin:12px 0 18px;color:#382b40;font-size:14px;}
.gp-footer {font-size:12px;color:#746878;border-top:1px solid #e7e0e5;padding-top:12px;margin-top:22px;}
div[data-testid="stMetric"] {background:white;border:1px solid #e7e0e5;border-radius:12px;padding:13px;}
div[data-testid="stMetricValue"] {font-size:1.45rem;}
div[data-testid="stRadio"] [role="radiogroup"] {gap:8px;flex-wrap:wrap;}
@media(max-width:760px){.gp-grid{grid-template-columns:repeat(2,minmax(0,1fr));}.gp-brand{font-size:28px;}.gp-hero{padding:20px;}.block-container{padding-top:2rem;}}
@media(max-width:420px){.gp-grid{grid-template-columns:1fr;}}
</style>""",unsafe_allow_html=True)
@st.cache_data
def data(): return a.load()
st.markdown("""<div class="gp-hero"><div><div class="gp-kicker">Growth intelligence / Commerce analytics</div><div class="gp-brand">GrowthPulse<span style="color:#efb9ce">.</span></div><div class="gp-sub">Acquisition, retention and regional growth decisions</div></div></div>""",unsafe_allow_html=True)
source=st.radio('Data workspace',['Explore demo','Upload your own CSV'],horizontal=True)
custom=source=='Upload your own CSV'
if custom:
    st.warning('Public demo: upload only synthetic or non-confidential, de-identified session data. Files are processed in memory, not intentionally written to disk or shared caches.')
    st.caption('One row per session; one city per customer; INR financial values; dates YYYY-MM-DD. Funnel flags: True/False or 1/0. The last recorded date is treated as the observation cutoff. First session is derived from the observed history.')
    with st.expander('CSV template and field requirements'):
        st.download_button('Download complete example CSV',data().drop(columns=['arm','first_session']).to_csv(index=False),'growthpulse_example.csv','text/csv')
        st.code('session_id,customer_id,date,city,channel,category,in_stock,view,cart,checkout,purchase,revenue,variable_cost,media_cost',language=None)
        st.caption('Revenue must be positive only on purchases. Use pseudonymous IDs; include all observed sessions, not just purchases. Custom experiments are disabled.')
    upload=st.file_uploader('Upload session CSV (up to 15 MB / 100,000 rows)',type=['csv'],key='custom_csv')
    if upload is None: st.info('Upload a CSV to begin or choose Explore demo.'); st.stop()
    try:
        d=read_upload(upload.getvalue())
    except Exception as exc:
        st.error(str(exc) if isinstance(exc,ValueError) else 'Could not read CSV. Check file format.'); st.stop()
    cutoff=d.date.max().normalize()
    st.success(f'Validated {len(d):,} sessions across {d.customer_id.nunique():,} observed customers.')
else:
    d=data(); cutoff=a.CUTOFF
st.caption(f"{'Uploaded dataset' if custom else 'Synthetic demo'} | {d.date.min():%d %b %Y} – {d.date.max():%d %b %Y} | {d.city.nunique()} markets")
if not a.validate(d).passed.all(): st.error('Data validation failed.'); st.stop()
nav={'Overview':'Executive overview','Acquire':'Acquisition & funnel','Retain':'Retention & customer value','Experiment':'Growth experiments','Markets':'Regional & category playbook','Methods':'Methodology'}
page=nav[st.radio('Workspace',list(nav),horizontal=True,label_visibility='collapsed')]
st.divider()
headings={'Executive overview':('Growth at a glance','Track performance and locate the next growth opportunity.'),'Acquisition & funnel':('Acquire & convert','Diagnose channel performance and purchase-stage friction.'),'Retention & customer value':('Build repeat customers','Explore retention cohorts, observed value and RFM segments.'),'Growth experiments':('Test, learn, iterate','Evaluate conversion and contribution with statistical evidence.'),'Regional & category playbook':('Regional opportunity map','Connect market performance, category availability and next actions.'),'Methodology':('Behind the numbers','Definitions, validation and limitations.')}
st.header(headings[page][0]); st.caption(headings[page][1])

def chart(fig):
    fig.update_layout(template='plotly_white',font=dict(family='Arial, sans-serif',color='#4c4055',size=12),paper_bgcolor='#ffffff',plot_bgcolor='#ffffff',margin=dict(l=15,r=15,t=55,b=20),title_font=dict(size=16,color='#30233c'),colorway=['#865aa7','#bf7295','#478b7e','#c58f52','#7887b6'])
    st.plotly_chart(fig,use_container_width=True)
def table(x): st.dataframe(x.round(2),hide_index=True,use_container_width=True)
def metrics(items):
    for col,(label,value) in zip(st.columns(len(items)),items): col.metric(label,value)
def tiles(items):
    html=''.join(f'<div class="gp-tile"><div class="gp-label">{escape(label)}</div><div class="gp-value">{escape(value)}</div><div class="gp-note">{escape(note)}</div></div>' for label,value,note in items)
    st.markdown('<div class="gp-grid">'+html+'</div>',unsafe_allow_html=True)
def cityfilter():
    cities=st.multiselect('Market',sorted(d.city.unique()),default=sorted(d.city.unique()))
    if not cities: st.info('Choose at least one market.'); st.stop()
    return d[d.city.isin(cities)]

if page=='Executive overview':
    x=cityfilter(); orders=int(x.purchase.sum()); buyers=a.first_orders(x); v=a.value90(x,cutoff)
    tiles([('Sales revenue',f'₹{x.revenue.sum()/100000:,.2f} L','Observed revenue'),('Purchase conversion',f'{100*x.purchase.mean():.2f}%','Purchases / sessions'),('90-day repeat rate',f'{100*v.repeat.mean():.2f}%' if len(v) else 'N/A','Buyers with complete follow-up'),('Website sessions',f'{len(x):,}','Traffic in selected markets'),('Purchases',f'{orders:,}','Completed sessions'),('Observed buyers',f'{len(buyers):,}','Unique purchasing customers')])
    f=a.funnel(x); weakest=f.iloc[1:].sort_values('step_conversion_pct').iloc[0]; i=int(weakest.name); prev=f.loc[i-1,'stage']; loss=100-weakest.step_conversion_pct
    st.markdown(f'<div class="gp-insight"><strong>Growth priority:</strong> {escape(str(prev))} → {escape(str(weakest.stage))} has the largest stage drop-off ({loss:.1f}%). Investigate availability, merchandising and user experience before scaling spend.</div>',unsafe_allow_html=True)
    x=x.assign(month=x.date.dt.to_period('M').astype(str)); trend=x.groupby('month').agg(revenue=('revenue','sum'),orders=('purchase','sum'),sessions=('session_id','size')).reset_index(); trend['conversion_pct']=100*trend.orders/trend.sessions; trend['revenue_lakh']=trend.revenue/100000
    left,right=st.columns([1.35,1])
    with left:
        fig=px.area(trend,x='month',y='revenue_lakh',title='Revenue momentum',labels={'month':'Month','revenue_lakh':'Revenue (₹ lakh)'},color_discrete_sequence=['#865aa7']); fig.update_traces(line=dict(width=3),fillcolor='rgba(134,90,167,0.14)'); chart(fig)
    with right:
        r=x.groupby('city').purchase.mean().mul(100).sort_values().reset_index(name='conversion_pct'); fig=px.bar(r,x='conversion_pct',y='city',orientation='h',title='Conversion by market',labels={'conversion_pct':'Conversion (%)','city':''},text_auto='.1f',color_discrete_sequence=['#bf7295']); chart(fig)
    st.subheader('Conversion journey'); left,right=st.columns([1.25,1])
    with left: chart(px.funnel(f,x='sessions',y='stage',title='Session-level funnel',color_discrete_sequence=['#865aa7']))
    with right:
        st.markdown('**Stage performance**'); table(f)
        st.caption('Use Acquire for channel diagnostics or Markets to explore growth scenarios.')
elif page=='Acquisition & funnel':
    x=cityfilter(); channels=st.multiselect('Funnel channels',sorted(x.channel.unique()),default=sorted(x.channel.unique())); z=x[x.channel.isin(channels)]
    if z.empty: st.info('Select channels with sessions.'); st.stop()
    f=a.funnel(z); chart(px.funnel(f,x='sessions',y='stage',title='Funnel by selected market and session channel',color_discrete_sequence=['#865aa7'])); table(f)
    st.subheader('Acquisition channel economics'); st.caption('All channels in selected markets. First-touch buyers use the available customer history; ROAS uses session-channel revenue. Media CAC is spend per first-touch observed buyer, not incremental CAC. Organic CAC/ROAS are not estimated.')
    ac=a.acquisition(x); table(ac); chart(px.bar(ac,x='channel',y='conversion_pct',title='Session purchase conversion by channel',color_discrete_sequence=['#865aa7']))
    st.download_button('Download channel analysis',ac.to_csv(index=False),'acquisition.csv','text/csv')
elif page=='Retention & customer value':
    x=cityfilter()
    if not x.purchase.any(): st.info('No observed purchases in these markets; retention and customer value are unavailable.'); st.stop()
    matrix,sizes=a.retention(x,cutoff); v=a.value90(x,cutoff)
    metrics([('90-day mature buyers',f'{len(v):,}'),('90-day repeat rate',f'{100*v.repeat.mean():.2f}%' if len(v) else 'N/A'),('90-day contribution / buyer',f'INR {v.contribution.mean():,.2f}' if len(v) else 'N/A')]); st.caption('Observed 90-day contribution value proxy, not predicted lifetime value. Excludes acquisition costs. Only customers with full 90-day follow-up.')
    st.subheader('Monthly purchase retention cohorts'); st.caption('M0 is the first observed purchase month. M1+ shows unique buyers purchasing in that calendar month as a share of cohort size. First 12 cohort months are shown; unobserved future periods are blank. The last calendar month may be partial.')
    fig=go.Figure(go.Heatmap(z=matrix.values,x=matrix.columns,y=matrix.index,colorscale='Purples',zmin=0,zmax=100,hoverongaps=False,colorbar=dict(title='%'),hovertemplate='%{y} / %{x}: %{z:.1f}%<extra></extra>')); fig.update_yaxes(autorange='reversed'); chart(fig); st.dataframe(matrix.round(1),use_container_width=True)
    st.caption('Cohort sizes: '+', '.join(f'{k}: {n}' for k,n in sizes.items()))
    r=a.rfm(x,cutoff); seg=r.groupby('segment').agg(customers=('customer_id','size'),avg_revenue=('monetary','mean')).reset_index(); chart(px.bar(seg,x='segment',y='customers',title='Rule-based RFM segments',color_discrete_sequence=['#865aa7'])); table(seg)
    st.download_button('Download cohort analysis',matrix.to_csv(),'retention.csv','text/csv')
elif page=='Growth experiments':
    if custom: st.info('Experiment analysis is available in demo mode only. An uploaded session CSV does not establish random assignment or a valid experiment design.'); st.stop()
    st.caption('All enrolled markets combined. One randomized first session per customer, June to October 2025. Treatment simulates a simplified checkout. Primary outcome: purchase per assigned session. Guardrail: contribution per assigned session.')
    g,s=a.experiment(d); metrics([('Conversion lift',f'{s["lift_pp"]:+.2f} pp'),('95% confidence interval',f'{s["ci_low_pp"]:.2f} to {s["ci_high_pp"]:.2f} pp'),('Two-sided p-value',f'{s["p_value"]:.4f}')]); table(g); chart(px.bar(g,x='arm',y='conversion_pct',text_auto='.2f',color_discrete_sequence=['#865aa7']))
    metrics([('Sample ratio check p',f'{s["srm_p"]:.3f}'),('Contribution lift / session',f'INR {s["contribution_delta"]:+.2f}'),('Contribution p-value',f'{s["contribution_p"]:.4f}')]); st.info('In the synthetic experiment, treatment improves conversion and contribution. Recommend a real randomized replication with pre-registered success metrics, refund and delivery guardrails before rollout. Synthetic evidence is not evidence of real business impact.')
elif page=='Regional & category playbook':
    r=a.regional(d); table(r); chart(px.bar(r,x='city',y='conversion_pct',title='Regional purchase conversion',color_discrete_sequence=['#865aa7']))
    c=a.category(d); chart(px.bar(c,x='category',y='availability_pct',color='city',barmode='group',title='Category availability at session level')); table(c)
    st.subheader('Proposed next tests by market'); st.caption('Hypotheses based on observed diagnostics, not validated causal recommendations.')
    actions={'Bengaluru':'Test product discovery and personalized recommendations; monitor product-view-to-cart rate.','Hyderabad':'Test category merchandising and repeat-purchase reminders; monitor contribution and retention.','Chennai':'Test checkout entry UX; monitor cart-to-checkout rate.','Kochi':'Improve skincare availability; test in-stock recommendations and monitor cart conversion.','Kolkata':'Test checkout completion and makeup availability; monitor purchase conversion and contribution.'}
    if custom:
        for row in r.itertuples():
            st.write(f'{row.city}: investigate {row.lowest_availability_category} availability ({row.availability_pct:.1f}%) and review {row.weakest_relative_stage.lower()}.')
    else:
        for city,action in actions.items(): st.markdown(f'**{city}:** {action}')
    st.download_button('Download regional diagnostics',r.to_csv(index=False),'regional.csv','text/csv')
    st.subheader('Scenario: improve one funnel stage'); city=st.selectbox('Market',sorted(d.city.unique())); x=d[d.city==city]; f=a.funnel(x); stages=f.stage.iloc[1:].tolist(); stage=st.selectbox('Stage to improve',stages,index=1); lift=st.slider('Absolute stage conversion improvement (percentage points)',0.,15.,3.,.5); rates=f.step_conversion_pct.iloc[1:].to_numpy()/100; idx=stages.index(stage); rates[idx]=min(1,rates[idx]+lift/100); import numpy as np
    if not np.isfinite(rates).all() or not x.purchase.any(): st.info('Scenario unavailable: selected market needs purchases and observed traffic at every funnel stage.'); st.stop()
    orders=len(x)*np.prod(rates); delta=orders-x.purchase.sum(); aov=x.revenue.sum()/x.purchase.sum(); metrics([('Incremental expected purchases',f'{delta:,.1f}'),('Incremental expected revenue',f'INR {delta*aov:,.0f}')]); st.caption('Illustrative scenario with unchanged traffic, downstream rates, order value and supply; not a forecast or causal estimate.')
else:
    st.markdown('**Source:** '+('User-uploaded session records. ' if custom else 'Reproducible synthetic 2025 session records. ')+'One row per session, at most one purchase; one market per customer. Python/Pandas, SciPy and Plotly power the analysis.')
    st.markdown('**Definitions:** Conversion = purchases / sessions. Revenue uses provided sales amounts; refunds are not modeled separately. Contribution = revenue minus provided variable costs, before marketing. CAC = paid-channel spend / first-touch observed buyers; ROAS = session-channel revenue / spend. Unpaid media cost is not total marketing cost. First observed purchase is not guaranteed lifetime first purchase.')
    st.markdown('**Limitations:** No real-world benchmarking, actual cost attribution, returns, long-term LTV or real experimentation. Calendar cohorts are descriptive and censored at the dataset cutoff. The simulator holds other funnel rates fixed. No live Purplle data or integration.')
    table(a.validate(d)); st.download_button('Download validated session data',d.to_csv(index=False),'sessions.csv','text/csv')

st.markdown('<div class="gp-footer">GrowthPulse · Independent portfolio by Garema Dogra · Demo uses synthetic data; no Purplle affiliation.</div>',unsafe_allow_html=True)
