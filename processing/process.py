import pandas as pd
import numpy as np
from pathlib import Path
import sys

def run(source, output):
    out=Path(output); out.mkdir(parents=True,exist_ok=True)
    cols={'products':'product_id product_name unit_cost_usd','suppliers':'supplier_id supplier_name nominal_lead_days','product_supplier':'product_id supplier_id','inventory_policy':'product_id effective_from effective_to safety_stock_units review_period_days order_multiple_units planning_lead_days target_cover_days','demand_forecast':'product_id forecast_created_on target_month forecast_demand_units','daily_demand':'date product_id customer_demand_units shipped_units','daily_inventory':'date product_id opening_inventory_units receipts_units shipped_units closing_inventory_units','purchase_orders':'po_id product_id supplier_id order_date promised_receipt_date actual_receipt_date quantity_units'}
    raw={k:pd.read_excel(source,sheet_name=k,usecols=v.split()) for k,v in cols.items()}
    for df in raw.values():
        for c in df.columns:
            if c in ['date','effective_from','effective_to','forecast_created_on','target_month','order_date','promised_receipt_date','actual_receipt_date']: df[c]=pd.to_datetime(df[c])
    p,s,ps,pol,f,d,i,o=[raw[k] for k in cols]
    for df,key in [(p,['product_id']),(s,['supplier_id']),(ps,['product_id','supplier_id']),(pol,['product_id','effective_from']),(f,['product_id','target_month']),(d,['date','product_id']),(i,['date','product_id']),(o,['po_id'])]: assert not df.duplicated(key).any()
    assert (i.opening_inventory_units+i.receipts_units-i.shipped_units==i.closing_inventory_units).all()
    hist=i.merge(d,on=['date','product_id','shipped_units'],validate='one_to_one'); assert len(hist)==len(i)==len(d)
    hist['unmet_units']=hist.customer_demand_units-hist.shipped_units
    assert (hist.unmet_units>=0).all()
    dates=sorted(d.date.unique()); opens=[]; projections=[]; inv=[]; dem=[]; sup=[]; monthly=[]
    o=o.copy(); o['planned_lead_days']=(o.promised_receipt_date-o.order_date).dt.days; o['actual_lead_days']=(o.actual_receipt_date-o.order_date).dt.days; o['delay_days']=(o.actual_receipt_date-o.promised_receipt_date).dt.days.clip(lower=0)
    for pid in p.product_id:
        h=hist[hist.product_id==pid].sort_values('date'); fp=f[f.product_id==pid].sort_values('target_month'); op=o[o.product_id==pid]; pp=pol[pol.product_id==pid]
        for t0 in dates:
            t=pd.Timestamp(t0); month=t.replace(day=1); known=fp[fp.forecast_created_on<=t]; past=h[h.date<=t]; today=past.iloc[-1]; policy=pp[(pp.effective_from<=t)&(pp.effective_to>=t)].iloc[0]; ss=policy.safety_stock_units
            rates={r.target_month:r.forecast_demand_units/r.target_month.days_in_month for r in known.itertuples()}
            def rate(day):
                m=day.replace(day=1); source=m if m in rates else max(x for x in rates if x<=m); return rates[source],source,source!=m
            daily,_,_=rate(t); active=op[(op.order_date<=t)&(op.actual_receipt_date.isna()|(op.actual_receipt_date>t))].copy(); future=active[active.promised_receipt_date>t]; end=t+pd.Timedelta(days=7)
            receipts={}
            for po in future.itertuples(): receipts.setdefault(po.promised_receipt_date,[]).append((po.po_id,po.quantity_units))
            def project(exclude=None):
                stock=float(today.closing_inventory_units); rows=[]
                for j in range(1,8):
                    day=t+pd.Timedelta(days=j); q,source_month,fb=rate(day); receipt=sum(qty for key,qty in receipts.get(day,[]) if key!=exclude); available=stock+receipt; unmet=max(0,q-available); close=max(0,available-q); rows.append(dict(as_of_date=t,product_id=pid,projection_date=day,day_ahead=j,opening_units=stock,scheduled_receipt_units=receipt,forecast_daily_units=q,forecast_source_month=source_month,forecast_fallback=fb,projected_closing_units=close,projected_unmet_units=unmet)); stock=close
                return rows
            rows=project(); projections.extend(rows); unmet=sum(r['projected_unmet_units'] for r in rows); first=next((r['day_ahead'] for r in rows if r['projected_unmet_units']>1e-9),None)
            for po in active.itertuples():
                due=(po.promised_receipt_date-t).days; overdue=due<=0; delta=None if overdue else (sum(r['projected_unmet_units'] for r in project(po.po_id))-unmet if due<=7 else 0); critical=unmet>1e-9 if overdue else delta>1e-9
                opens.append(dict(as_of_date=t,po_id=po.po_id,product_id=pid,supplier_id=po.supplier_id,order_date=po.order_date,promised_receipt_date=po.promised_receipt_date,quantity_units=po.quantity_units,due_in_days=due,status='Overdue' if overdue else 'Open',is_overdue=overdue,is_critical=critical,priority='Critical' if critical else 'High' if overdue else 'Normal',incremental_unmet_units=delta))
            # Historical policy thresholds are evaluated on each observed date.
            thresholds=np.full(len(past),ss) if len(pp)==1 else [pp.loc[(pp.effective_from<=x)&(pp.effective_to>=x),'safety_stock_units'].iloc[0] for x in past.date]
            inv.append(dict(as_of_date=t,product_id=pid,on_hand_units=today.closing_inventory_units,safety_stock_units=ss,days_of_supply=today.closing_inventory_units/daily if daily else None,open_po_units=active.quantity_units.sum(),next_receipt_days=(future.promised_receipt_date.min()-t).days if len(future) else None,projected_unmet_units=unmet,first_stockout_days=first,active_stockout=today.unmet_units>0,inv01=today.closing_inventory_units<ss,inv02=unmet>1e-9,risk_status='Critical' if unmet>1e-9 else 'Warning' if today.closing_inventory_units<ss else 'Normal',historical_demand_units=past.customer_demand_units.sum(),historical_shipped_units=past.shipped_units.sum(),historical_unmet_units=past.unmet_units.sum(),stockout_days=(past.unmet_units>0).sum(),below_ss_days=(past.closing_inventory_units.to_numpy()<thresholds).sum(),observed_days=len(past)))
            complete=known[known.target_month+pd.offsets.MonthEnd(0)<=t]; errors=[]; actuals=[]
            for fr in complete.itertuples():
                a=past.loc[past.date.dt.to_period('M')==fr.target_month.to_period('M'),'customer_demand_units'].sum(); errors.append(a-fr.forecast_demand_units); actuals.append(a)
            streak=0
            for e in reversed(errors):
                if e<=0: break
                streak+=1
            mf=known.loc[known.target_month==month,'forecast_demand_units']; forecast=mf.iloc[0] if len(mf) else np.nan; plan=forecast/month.days_in_month*t.day; actual=past.loc[past.date>=month,'customer_demand_units'].sum(); dev=(actual-plan)/plan if plan>0 else np.nan; r1=streak>=3; r2=t.day>=7 and dev>.10; pos=any(e>0 for e in errors); neg=any(e<0 for e in errors)
            dem.append(dict(as_of_date=t,product_id=pid,monthly_forecast_units=forecast,month_progress=t.day/month.days_in_month,mtd_plan_units=plan,mtd_actual_units=actual,mtd_deviation=dev,consecutive_underforecast_months=streak,completed_months=len(errors),historical_actual_units=sum(actuals),historical_absolute_error_units=sum(abs(e) for e in errors),historical_signed_error_units=sum(errors),wape=sum(abs(e) for e in errors)/sum(actuals) if sum(actuals)>0 else None,forecast_bias=sum(errors)/sum(actuals) if sum(actuals)>0 else None,error_pattern='Insufficient Data' if not errors else 'Mixed Forecast Errors' if pos and neg else 'Consistent Underforecast' if pos else 'Consistent Overforecast' if neg else 'No Forecast Error',dem01=r1,dem02=r2,risk_status='Warning' if r1 or r2 else 'Normal' if len(errors)>=3 and t.day>=7 and pd.notna(dev) else 'Insufficient Data'))
        for fr in fp.itertuples():
            a=h.loc[h.date.dt.to_period('M')==fr.target_month.to_period('M'),'customer_demand_units'].sum(); monthly.append(dict(product_id=pid,target_month=fr.target_month,month_end=fr.target_month+pd.offsets.MonthEnd(0),forecast_created_on=fr.forecast_created_on,forecast_units=fr.forecast_demand_units,actual_units=a,error_units=a-fr.forecast_demand_units,absolute_error_units=abs(a-fr.forecast_demand_units),bias=(a-fr.forecast_demand_units)/a if a else None))
    open_df=pd.DataFrame(opens)
    for sid in s.supplier_id:
        for t0 in dates:
            t=pd.Timestamp(t0); a=open_df[(open_df.supplier_id==sid)&(open_df.as_of_date==t)]; received=o[(o.supplier_id==sid)&(o.actual_receipt_date<=t)]; late=received[received.delay_days>0]; overdue=a.is_overdue.sum(); critical=a.is_critical.sum()
            sup.append(dict(as_of_date=t,supplier_id=sid,open_pos=len(a),open_po_units=a.quantity_units.sum(),overdue_pos=overdue,overdue_units=a.loc[a.is_overdue,'quantity_units'].sum(),critical_pos=critical,received_pos=len(received),on_time_pos=len(received)-len(late),otd=(len(received)-len(late))/len(received) if len(received) else None,avg_delay_days=late.delay_days.mean(),avg_actual_lead_days=received.actual_lead_days.mean(),lead_time_std_days=received.actual_lead_days.std(ddof=0),sup01=overdue>0,sup02=critical>0,risk_status='Critical' if critical else 'Warning' if overdue else 'Normal'))
    tables={'open_po_snapshot':open_df,'inventory_projection':pd.DataFrame(projections),'inventory_snapshot':pd.DataFrame(inv),'demand_snapshot':pd.DataFrame(dem),'supplier_snapshot':pd.DataFrame(sup),'monthly_demand_performance':pd.DataFrame(monthly),'po_delivery_performance':o,'daily_history':hist,'products':p,'suppliers':s,'product_supplier':ps}
    assert len(tables['inventory_projection'])==len(i)*7
    assert not open_df.duplicated(['as_of_date','po_id']).any()
    assert (open_df.order_date<=open_df.as_of_date).all()
    assert (tables['inventory_projection'].projected_closing_units>=0).all()
    for name,df in tables.items(): df.to_csv(out/f'{name}.csv',index=False)
    return tables
if __name__=='__main__':
    tables=run(sys.argv[1] if len(sys.argv)>1 else '../dataset/data/raw/analyst_raw_data.xlsx',sys.argv[2] if len(sys.argv)>2 else 'output')
    print({k:len(v) for k,v in tables.items()})
