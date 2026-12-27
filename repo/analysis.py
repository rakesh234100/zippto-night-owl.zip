"""Experiment readout, sensitivities and bonus analyses. Run after run.py."""
import pandas as pd, numpy as np
from scipy import stats
f=pd.read_parquet('data/fact.parquet'); e=pd.read_csv('data/raw/experiment_assignment.csv')
c=pd.read_csv('data/raw/customers.csv')
f['var']=f.net_rev-f.rider-f.packaging
u=e.merge(c,on='customer_id').set_index('customer_id')
pre=f[~f.post].groupby('customer_id'); p=f[f.post]; n=p[p.is_night]; d=p[~p.is_night]
def add(name,s): u[name]=s.reindex(u.index).fillna(0)
add('pre_orders',pre.size()); add('pre_gmv',pre.gmv.sum())
add('n_orders',n.groupby('customer_id').size()); add('d_orders',d.groupby('customer_id').size())
for k,df in [('n',n),('d',d),('t',p)]:
    g=df.groupby('customer_id')
    for col in ['gmv','var','cm']: add(f'{k}_{col}',g[col].sum())
u['t_orders']=u.n_orders+u.d_orders; u['conv']=(u.n_orders>0).astype(float)
T=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']

print('## Randomisation')
print('SRM p=',round(stats.chisquare([len(T),len(C)]).pvalue,3),'sizes',len(T),len(C))
print('city mix chi2 p=',round(stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group)).pvalue,3))
u['signup_ord']=pd.to_datetime(u.signup_date).map(pd.Timestamp.toordinal)
for m in ['pre_orders','pre_gmv','signup_ord']:
    a,b=u[u.experiment_group=='free_delivery'][m],u[u.experiment_group=='control'][m]
    print(f'{m}: free {a.mean():.3f} control {b.mean():.3f} SMD {(a.mean()-b.mean())/u[m].std():.4f} p={stats.ttest_ind(a,b,equal_var=False).pvalue:.3f}')

def ratio(df,num,den):
    x=df[num].to_numpy(float); y=np.ones(len(df)) if den is None else df[den].to_numpy(float)
    r=x.sum()/y.sum(); return r, np.var(x-r*y,ddof=1)/(len(df)*y.mean()**2)
rows=[]
for label,num,den in [('Night conversion (share with 1+ night order)','conv',None),
 ('Night orders per assigned user','n_orders',None),('Day orders per assigned user','d_orders',None),
 ('All orders per assigned user','t_orders',None),('Night AOV','n_gmv','n_orders'),
 ('Night variable margin per night order','n_var','n_orders'),('Night full margin per night order','n_cm','n_orders'),
 ('Night variable margin per assigned user','n_var',None),('All variable margin per assigned user','t_var',None)]:
    t,vt=ratio(T,num,den); k,vc=ratio(C,num,den); diff=t-k; se=(vt+vc)**.5
    rows.append((label,k,t,diff,diff-1.96*se,diff+1.96*se,100*diff/abs(k),2*stats.norm.sf(abs(diff/se))))
res=pd.DataFrame(rows,columns=['metric','control','free','diff','ci_low','ci_high','lift_pct','p'])
print('\n## Effects'); print(res.round(4).to_string(index=False)); res.to_csv('outputs/experiment_effects.csv',index=False)

print('\n## Novelty (weekly night orders per assigned user)')
wk=((n.ist-pd.Timestamp('2026-09-28')).dt.days//7+1)
m=n.assign(w=wk).groupby(['customer_id','w']).size().unstack(fill_value=0).reindex(u.index,fill_value=0)
rows=[]
for w in m.columns:
    a,b=m.loc[T.index,w],m.loc[C.index,w]; diff=a.mean()-b.mean(); se=(a.var()/len(a)+b.var()/len(b))**.5
    rows.append((w,b.mean(),a.mean(),100*diff/b.mean(),100*(diff-1.96*se)/b.mean(),100*(diff+1.96*se)/b.mean()))
nov=pd.DataFrame(rows,columns=['week','control','free','lift_pct','ci_low','ci_high']); print(nov.round(4).to_string(index=False))
nov.to_csv('outputs/experiment_weekly.csv',index=False)
# per-user OLS slope of weekly orders, compared between arms
x=m.columns.to_numpy(float); x-=x.mean(); slope=pd.Series(m.to_numpy()@x/(x@x),index=m.index)
a,b=slope[T.index],slope[C.index]; print('slope diff per week',a.mean()-b.mean(),'p',stats.ttest_ind(a,b,equal_var=False).pvalue)

print('\n## Habit'); 
act=n.assign(w=wk).groupby(['w','grp']).customer_id.nunique().unstack(); print(act)
for g,df in n.assign(w=wk).groupby('grp'):
    first=set(df[df.w==1].customer_id); print(g,'week-1 night users active in week 8: %.1f%%'%(100*len(first&set(df[df.w==8].customer_id))/len(first)))

print('\n## Bonus: do night users order more by day?')
u['night_user']=u.n_orders>0
print(u.groupby('night_user')[['pre_orders','d_orders']].mean().round(4))
ch=u.d_orders-u.pre_orders; a,b=ch[u.night_user],ch[~u.night_user]
print('diff-in-diff',a.mean()-b.mean(),'+/-',1.96*(a.var()/len(a)+b.var()/len(b))**.5)

print('\n## Margin sensitivity: night / day per order since launch')
for name,adj in [('cost sheet (headline)',0),('less 22% of refunds',.22),('less full refunds',1)]:
    v=p.cm-adj*p.refund; print(name,v[p.is_night].mean().round(2),v[~p.is_night].mean().round(2))

print('\n## Bonus: 4-week night forecast (23 Nov - 20 Dec)')
s=n.groupby([n.ist.dt.normalize(),'city']).size().unstack(); s=s.asfreq('D',fill_value=0)
def fc(train,idx):
    last=train.iloc[-28:]; dow=last.groupby(last.index.dayofweek).mean()/last.mean()
    return pd.DataFrame(last.mean().to_numpy()*dow.loc[idx.dayofweek].to_numpy(),index=idx,columns=train.columns)
tr,te=s.iloc[:-14],s.iloc[-14:]; err=fc(tr,te.index).sum(axis=1)-te.sum(axis=1)
naive=np.tile(tr.iloc[-7:].to_numpy(),(2,1)).sum(1)-te.sum(axis=1)
mape=(err.abs()/te.sum(axis=1)).mean(); print('backtest MAPE',round(100*mape,1),'naive',round(100*(naive.abs()/te.sum(axis=1)).mean(),1))
out=fc(s,pd.date_range('2026-11-23',periods=28)); out['total']=out.sum(axis=1)
q=np.quantile(err.abs()/te.sum(axis=1),.9); out['low90']=out.total*(1-q); out['high90']=out.total*(1+q)
out.round(1).to_csv('outputs/night_forecast.csv',index_label='date')
print(out.resample('7D').sum().round(0))

print('\n## Covariate-adjusted effects (signup date, pre orders, city)')
X=np.column_stack([np.ones(len(u)),(u.experiment_group=='free_delivery').astype(float),u.signup_ord-u.signup_ord.mean(),u.pre_orders-u.pre_orders.mean(),
  pd.get_dummies(u.city,drop_first=True).to_numpy(float)]).astype(float)
inv=np.linalg.inv(X.T@X)
for y in ['n_orders','t_orders','t_var']:
    b=inv@X.T@u[y].to_numpy(float); r=u[y].to_numpy(float)-X@b
    V=inv@(X.T*r**2)@X@inv; print(y,round(b[1],4),'+/-',round(1.96*V[1,1]**.5,4))

print('\n## Break-even scenarios (weeks 5-8 run rate, everyone pays the night fee)')
late=n[(n.ist>='2026-10-26')&(n.grp=='control')]; share=(e.experiment_group=='control').mean()
for city,g in late.groupby('city'):
    v=g['var'].mean(); per_city=len(g)/share/28
    for k,keep in [(4,1.0),(2,1.0),(2,0.8)]:
        day=v*per_city*keep-2300*k
        print(f'{city}: {k} stores, keep {keep:.0%} demand: orders/night {per_city*keep:.0f}, margin/order {day/(per_city*keep):.1f}, Rs/night {day:.0f}, break-even orders {2300*k/v:.0f}')
