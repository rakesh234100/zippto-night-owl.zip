"""Independent pandas re-computation of the 12 answers from raw files (no SQL, no shared code)."""
import pandas as pd
o=pd.read_csv('data/raw/orders.csv')
utc=o.source_system.eq('legacy_pos')
o['ts']=pd.to_datetime(o.created_at,format='mixed',utc=True).dt.tz_localize(None)+pd.to_timedelta(utc*330,unit='min')
o['city']=o.city.str.strip().str.lower().replace({'bombay':'mumbai','bangalore':'bengaluru','blr':'bengaluru','gurgaon':'gurugram','hyd':'hyderabad'})
x=o.drop_duplicates(['order_id','status']); dups=len(o)-len(x); x=x[~x.is_test]
ref=x[x.status=='REFUNDED']; ref=(-ref.gmv).groupby(ref.order_id.str[:-2]).sum()
d=x[x.status=='DELIVERED'].copy(); d['ref']=d.order_id.map(ref).fillna(0)
p=d[d.ts>='2026-09-28'].copy(); p['night']=p.ts.dt.hour<4; n=p[p.night]
rc=pd.read_csv('data/raw/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
p['v']=.22*(p.gmv-p.discount)+p.delivery_fee-p.ts.dt.hour.map(rc)-7
st=pd.read_csv('data/raw/stores.csv'); cost=2300*56*st[st.night_enabled].groupby('city').size(); cost.index=cost.index.str.lower()
g=p.groupby('night'); e=pd.read_csv('data/raw/experiment_assignment.csv')
per=n.customer_id.map(e.set_index('customer_id').experiment_group).value_counts()/e.experiment_group.value_counts()
print('Q1',len(d)); print('Q2',(p.gmv-p.ref).groupby(p.city).sum().sort_values(ascending=False).round(2).to_dict())
print('Q3',round(100*p.night.mean(),3)); print('Q4',g.gmv.mean().round(2).to_dict())
print('Q5',((p.delivered_minutes<=p.promised_minutes).groupby(p.night).mean()*100).round(3).to_dict())
print('Q6 night',round((n.pipe(lambda z:p.loc[z.index,'v']).sum()-cost.sum())/len(n),3),'day',round(p[~p.night].v.mean(),3))
print('Q7',((p[p.night].groupby('city').v.sum()-cost)/n.groupby('city').size()).sort_values().round(3).to_dict())
print('Q8',round(100*(n.groupby('customer_id').size()>=2).mean(),3))
print('Q9',(100*g.ref.sum()/g.gmv.sum()).round(3).to_dict()); print('Q10',dups,'Q11',utc.sum())
print('Q12',per.round(6).to_dict(),round(100*(per.free_delivery/per.control-1),3))
