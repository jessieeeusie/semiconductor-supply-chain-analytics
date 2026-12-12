import pandas as pd
import numpy as np
from pathlib import Path
import json

def validate(source='../dataset/data/raw/analyst_raw_data.xlsx', output='output', report='validation_report.json'):
    checks=[]
    def check(name, ok):
        if not ok: raise AssertionError(name)
        checks.append(name)
    def same(a,b): return np.allclose(a,b,atol=1e-8,rtol=1e-10,equal_nan=True)
    keys={'products':['product_id'],'suppliers':['supplier_id'],'product_supplier':['product_id','supplier_id'],'inventory_policy':['product_id','effective_from'],'demand_forecast':['product_id','target_month'],'daily_demand':['date','product_id'],'daily_inventory':['date','product_id'],'purchase_orders':['po_id']}
    cols={'products':'product_id product_name unit_cost_usd','suppliers':'supplier_id supplier_name nominal_lead_days','product_supplier':'product_id supplier_id','inventory_policy':'product_id effective_from effective_to safety_stock_units review_period_days order_multiple_units planning_lead_days target_cover_days','demand_forecast':'product_id forecast_created_on target_month forecast_demand_units','daily_demand':'date product_id customer_demand_units shipped_units','daily_inventory':'date product_id opening_inventory_units receipts_units shipped_units closing_inventory_units','purchase_orders':'po_id product_id supplier_id order_date promised_receipt_date actual_receipt_date quantity_units'}
    def parse(df):
        for c in df.columns:
            if c in ['date','effective_from','effective_to','forecast_created_on','target_month','order_date','promised_receipt_date','actual_receipt_date','as_of_date','projection_date','forecast_source_month','month_end']: df[c]=pd.to_datetime(df[c])
        return df
    raw={k:parse(pd.read_excel(source,sheet_name=k,usecols=v.split())) for k,v in cols.items()}
    p,s,ps,pol,f,d,i,o=raw.values()
    for k,x in raw.items():
        check(k+' key and required values',not x.duplicated(keys[k]).any() and not x.drop(columns=['actual_receipt_date'],errors='ignore').isna().any().any())
        check(k+' nonnegative numeric',(x.select_dtypes('number')>=0).all().all())
        if 'product_id' in x: check(k+' product FK',x.product_id.isin(p.product_id).all())
        if 'supplier_id' in x: check(k+' supplier FK',x.supplier_id.isin(s.supplier_id).all())
    check('PO mapping',set(zip(o.product_id,o.supplier_id))<=set(zip(ps.product_id,ps.supplier_id)))
    check('date ordering',((o.order_date<=o.promised_receipt_date)&(o.actual_receipt_date.isna()|(o.order_date<=o.actual_receipt_date))).all() and (pol.effective_from<=pol.effective_to).all() and (f.forecast_created_on<f.target_month).all())
    ds=pd.date_range(d.date.min(),d.date.max()); grid={(t,pid) for t in ds for pid in p.product_id}
    check('raw daily grid',set(zip(d.date,d.product_id))==grid==set(zip(i.date,i.product_id)))
    h=i.merge(d,on=['date','product_id','shipped_units'],validate='one_to_one').sort_values(['product_id','date']); h['unmet_units']=h.customer_demand_units-h.shipped_units
    check('raw balance and shipment',len(h)==len(grid) and (h.unmet_units>=0).all() and (h.opening_inventory_units+h.receipts_units-h.shipped_units==h.closing_inventory_units).all())
    prev=h.groupby('product_id').closing_inventory_units.shift(); check('inventory continuity',(prev.isna()|(prev==h.opening_inventory_units)).all())
    rec=o.groupby(['actual_receipt_date','product_id']).quantity_units.sum(); check('receipts reconcile',all(r.receipts_units==rec.get((r.date,r.product_id),0) for r in h.itertuples()))
    tables={x.stem:parse(pd.read_csv(x)) for x in Path(output).glob('*.csv')}
    a,b,c,e,g,m,z,hh=[tables[k] for k in ['open_po_snapshot','inventory_projection','inventory_snapshot','demand_snapshot','supplier_snapshot','monthly_demand_performance','po_delivery_performance','daily_history']]
    check('11 output tables',len(tables)==11)
    for k,df,key in [('open',a,['as_of_date','po_id']),('projection',b,['as_of_date','product_id','day_ahead']),('inventory',c,['as_of_date','product_id']),('demand',e,['as_of_date','product_id']),('supplier',g,['as_of_date','supplier_id']),('monthly',m,['target_month','product_id']),('PO',z,['po_id']),('history',hh,['date','product_id'])]: check(k+' unique output key',not df.duplicated(key).any())
    check('snapshot grids',set(zip(c.as_of_date,c.product_id))==grid==set(zip(e.as_of_date,e.product_id)) and set(zip(g.as_of_date,g.supplier_id))=={(t,sid) for t in ds for sid in s.supplier_id})
    check('projection exact grid',set(zip(b.as_of_date,b.product_id,b.day_ahead))=={(t,pid,j) for t,pid in grid for j in range(1,8)})
    expected={(t,r.po_id) for r in o.itertuples() for t in ds if r.order_date<=t and (pd.isna(r.actual_receipt_date) or t<r.actual_receipt_date)}
    check('open exact membership',set(zip(a.as_of_date,a.po_id))==expected)
    for k in ['products','suppliers','product_supplier']: pd.testing.assert_frame_equal(tables[k],raw[k],check_dtype=False)
    pd.testing.assert_frame_equal(hh.sort_values(['product_id','date']).reset_index(drop=True),h[hh.columns].reset_index(drop=True),check_dtype=False)
    check('dimensions and daily history reconcile',True)
    zz=z.merge(o,on='po_id',suffixes=('','_raw'),validate='one_to_one'); check('PO raw fields',len(zz)==len(o)==len(z) and all(zz[k].equals(zz[k+'_raw']) for k in o.columns if k!='po_id'))
    check('PO lead times',same(z.planned_lead_days,(z.promised_receipt_date-z.order_date).dt.days) and same(z.actual_lead_days,(z.actual_receipt_date-z.order_date).dt.days) and same(z.delay_days,(z.actual_receipt_date-z.promised_receipt_date).dt.days.clip(lower=0)))
    ag={k:x for k,x in a.groupby(['as_of_date','product_id'])}; bg={k:x.sort_values('day_ahead') for k,x in b.groupby(['as_of_date','product_id'])}; ci=c.set_index(['as_of_date','product_id']); ei=e.set_index(['as_of_date','product_id']); mi=m.set_index(['target_month','product_id'])
    def match(row, vals):
        for k,v in vals.items():
            x=row[k]; ok=(pd.isna(x) and pd.isna(v)) if pd.isna(x) or pd.isna(v) else same(x,v) if isinstance(v,(int,float,np.number)) and not isinstance(v,(bool,np.bool_)) else x==v
            if not ok: raise AssertionError(f'{row.name} {k}: {x} != {v}')
    for pid in p.product_id:
        hp=h[h.product_id==pid]; fp=f[f.product_id==pid]; op=list(o[o.product_id==pid].itertuples()); pp=pol[pol.product_id==pid]; thresholds={}
        for t in ds:
            policy=pp[(pp.effective_from<=t)&(pp.effective_to>=t)]; assert len(policy)==1; thresholds[t]=policy.iloc[0].safety_stock_units
        for fr in fp.itertuples():
            actual=hp.loc[hp.date.dt.to_period('M')==fr.target_month.to_period('M'),'customer_demand_units'].sum(); err=actual-fr.forecast_demand_units
            match(mi.loc[(fr.target_month,pid)],dict(month_end=fr.target_month+pd.offsets.MonthEnd(0),forecast_created_on=fr.forecast_created_on,forecast_units=fr.forecast_demand_units,actual_units=actual,error_units=err,absolute_error_units=abs(err),bias=err/actual if actual else np.nan))
        for t in ds:
            past=hp[hp.date<=t]; today=past.iloc[-1]; ss=thresholds[t]; month=t.replace(day=1); known=fp[fp.forecast_created_on<=t]; active=[r for r in op if r.order_date<=t and (pd.isna(r.actual_receipt_date) or r.actual_receipt_date>t)]; future=[r for r in active if r.promised_receipt_date>t]
            def rate(day):
                mo=day.replace(day=1); fr=known[known.target_month<=mo].sort_values('target_month').iloc[-1]; return fr.forecast_demand_units/fr.target_month.days_in_month,fr.target_month
            days=[t+pd.Timedelta(days=j) for j in range(1,8)]; rates=[rate(day) for day in days]; base_receipts=[sum(r.quantity_units for r in future if r.promised_receipt_date==day) for day in days]
            def reference(skip=None):
                stock=float(today.closing_inventory_units); rows=[]
                for day,(q,mo),rec in zip(days,rates,base_receipts):
                    if skip is not None and skip.promised_receipt_date==day: rec-=skip.quantity_units
                    net=stock+rec-q; close=max(net,0); loss=-min(net,0); rows.append((stock,rec,q,close,loss)); stock=close
                return np.array(rows)
            ref=reference(); bb=bg[t,pid]; assert list(bb.projection_date)==days and list(bb.forecast_source_month)==[r[1] for r in rates] and list(bb.forecast_fallback)==[r[1]!=day.replace(day=1) for r,day in zip(rates,days)] and same(bb[['opening_units','scheduled_receipt_units','forecast_daily_units','projected_closing_units','projected_unmet_units']],ref)
            total=ref[:,4].sum(); crit=total>1e-9; aa=ag.get((t,pid),a.iloc[:0]).set_index('po_id')
            for r in active:
                due=(r.promised_receipt_date-t).days; ov=due<=0; delta=np.nan if ov else reference(r)[:,4].sum()-total if due<=7 else 0; cr=crit if ov else delta>1e-9
                match(aa.loc[r.po_id],dict(supplier_id=r.supplier_id,order_date=r.order_date,promised_receipt_date=r.promised_receipt_date,quantity_units=r.quantity_units,due_in_days=due,status='Overdue' if ov else 'Open',is_overdue=ov,is_critical=cr,priority='Critical' if cr else 'High' if ov else 'Normal',incremental_unmet_units=delta))
            low=today.closing_inventory_units<ss; daily,_=rate(t)
            match(ci.loc[t,pid],dict(on_hand_units=today.closing_inventory_units,safety_stock_units=ss,days_of_supply=today.closing_inventory_units/daily if daily else np.nan,open_po_units=sum(r.quantity_units for r in active),next_receipt_days=min([(r.promised_receipt_date-t).days for r in future],default=np.nan),projected_unmet_units=total,first_stockout_days=next((j for j,v in enumerate(ref[:,4],1) if v>1e-9),np.nan),active_stockout=today.unmet_units>0,inv01=low,inv02=crit,risk_status='Critical' if crit else 'Warning' if low else 'Normal',historical_demand_units=past.customer_demand_units.sum(),historical_shipped_units=past.shipped_units.sum(),historical_unmet_units=past.unmet_units.sum(),stockout_days=(past.unmet_units>0).sum(),below_ss_days=sum(r.closing_inventory_units<thresholds[r.date] for r in past.itertuples()),observed_days=len(past)))
            completed=known[known.target_month+pd.offsets.MonthEnd(0)<=t].sort_values('target_month'); actuals=[past.loc[past.date.dt.to_period('M')==r.target_month.to_period('M'),'customer_demand_units'].sum() for r in completed.itertuples()]; errors=np.array(actuals)-completed.forecast_demand_units.to_numpy(); streak=0
            for v in errors[::-1]:
                if v<=0: break
                streak+=1
            mf=known[known.target_month==month].forecast_demand_units; forecast=mf.iloc[0] if len(mf) else np.nan; plan=forecast*t.day/month.days_in_month; actual=past.loc[past.date>=month,'customer_demand_units'].sum(); dev=(actual-plan)/plan if plan>0 else np.nan; r1=streak>=3; r2=t.day>=7 and dev>.1; pos=(errors>0).any(); neg=(errors<0).any(); n=sum(actuals)
            match(ei.loc[t,pid],dict(monthly_forecast_units=forecast,month_progress=t.day/month.days_in_month,mtd_plan_units=plan,mtd_actual_units=actual,mtd_deviation=dev,consecutive_underforecast_months=streak,completed_months=len(errors),historical_actual_units=n,historical_absolute_error_units=abs(errors).sum(),historical_signed_error_units=errors.sum(),wape=abs(errors).sum()/n if n else np.nan,forecast_bias=errors.sum()/n if n else np.nan,error_pattern='Insufficient Data' if not len(errors) else 'Mixed Forecast Errors' if pos and neg else 'Consistent Underforecast' if pos else 'Consistent Overforecast' if neg else 'No Forecast Error',dem01=r1,dem02=r2,risk_status='Warning' if r1 or r2 else 'Normal' if len(errors)>=3 and t.day>=7 and pd.notna(dev) else 'Insufficient Data'))
    check('all projection rows, as-of inputs, critical scenarios, inventory and demand KPI rules independently recomputed',True)
    check('monthly membership',set(zip(m.target_month,m.product_id))==set(zip(f.target_month,f.product_id)))
    for row in g.itertuples():
        t=row.as_of_date; sid=row.supplier_id; aa=a[(a.supplier_id==sid)&(a.as_of_date==t)]; rr=o[(o.supplier_id==sid)&(o.actual_receipt_date<=t)]; delay=(rr.actual_receipt_date-rr.promised_receipt_date).dt.days; lead=(rr.actual_receipt_date-rr.order_date).dt.days; ov=int(aa.is_overdue.sum()); cr=int(aa.is_critical.sum()); on=int((delay<=0).sum())
        match(pd.Series(row._asdict()),dict(open_pos=len(aa),open_po_units=aa.quantity_units.sum(),overdue_pos=ov,overdue_units=aa.loc[aa.is_overdue,'quantity_units'].sum(),critical_pos=cr,received_pos=len(rr),on_time_pos=on,otd=on/len(rr) if len(rr) else np.nan,avg_delay_days=delay[delay>0].mean(),avg_actual_lead_days=lead.mean(),lead_time_std_days=lead.std(ddof=0),sup01=ov>0,sup02=cr>0,risk_status='Critical' if cr else 'Warning' if ov else 'Normal'))
    check('all supplier KPI rules',True)
    result={'status':'PASS','checks':checks,'row_counts':{k:len(v) for k,v in tables.items()},'scope':'Jan-Jun only; no holdout or BI validation'}; Path(report).write_text(json.dumps(result,indent=2)); return result

if __name__=='__main__':
    import sys
    print(json.dumps(validate(*sys.argv[1:]),indent=2))
