"""V2.2 reproducible synthetic fabless finished-goods replenishment simulation.
Standard library only. No target product or target KPI is hardcoded.
Run: python generate_data.py  (outputs csv/ in this directory).
"""
import csv, random, math, calendar
from pathlib import Path
from datetime import date, timedelta
from collections import defaultdict
SEED=20261109
START=date(2026,1,1); END=date(2026,6,30)
# [MODIFIED 1] Never write to the original csv/ folder.
OUT=Path(__file__).resolve().parent/'p001_simulation_output'/'baseline_reproduced'; OUT.mkdir(parents=True,exist_ok=True)
# [UNCHANGED] Keep all eight products in baseline to preserve RNG sequence.
rng=random.Random(SEED)
PRODUCTS=[]; SUPPLIERS=[]; LINKS=[]; POLICIES=[]; FORECASTS=[]; DEMANDS=[]; ORDERS=[]; LEDGER=[]
# Configured assumptions, not inferred real-world semiconductor parameters.
for s, lead, delay_prob, delay_span in [('S01',9,.12,3),('S02',13,.30,6),('S03',17,.42,8),('S04',11,.20,5)]:
    SUPPLIERS.append(dict(supplier_id=s, supplier_name='Synthetic Partner '+s, nominal_lead_days=lead, delay_probability=delay_prob, max_delay_days=delay_span))
for i in range(8):
    p=f'P{i+1:03d}'; base=rng.randint(13,31); volatility=round(rng.uniform(.12,.28),3); bias=round(rng.uniform(-.20,.15),3)
    supplier=SUPPLIERS[(i*3+i//3)%4]; safety_days=rng.choice([7,10,14]); review_days=7
    unit_cost=rng.choice([42,65,85,120,170,230,310,420]); initial=base*rng.randint(18,30)
    PRODUCTS.append(dict(product_id=p,product_name=['Controller IC','Connectivity IC','Power IC','Sensor Hub','RF Transceiver','Memory Interface','Display Driver','Edge AI ASIC'][i],avg_daily_demand_assumption=base,demand_cv_assumption=volatility,forecast_bias_assumption=bias,unit_cost_usd=unit_cost,initial_inventory_units=initial))
    LINKS.append(dict(product_id=p,supplier_id=supplier['supplier_id'],is_primary_supplier=1))
    POLICIES.append(dict(product_id=p,effective_from=START.isoformat(),effective_to=END.isoformat(),safety_stock_units=base*safety_days,review_period_days=review_days,order_multiple_units=25,planning_lead_days=supplier['nominal_lead_days'],target_cover_days=supplier['nominal_lead_days']+review_days+max(0,safety_days-6)))

# Daily customer demand generated first, independently of supply / availability.
# The observed month demand is aggregated after simulation and is not used to set forecast.
monthly_actual=defaultdict(int); monthly_fc={}; demand_by_day={}
for product in PRODUCTS:
    p=product['product_id']; base=product['avg_daily_demand_assumption']; cv=product['demand_cv_assumption']; bias=product['forecast_bias_assumption']
    d=START
    while d<=END:
        month_factor=1+.09*math.sin(2*math.pi*(d.month-1)/6)+.018*(d.month-1)
        weekday_factor=.86 if d.weekday()>=5 else 1.06
        mean=base*month_factor*weekday_factor
        qty=max(0,round(rng.gauss(mean,mean*cv)))
        demand_by_day[(p,d)]=qty
        monthly_actual[(p,d.replace(day=1))]+=qty
        d+=timedelta(days=1)
    # Forecast snapshots are generated at the end of the PRIOR month from assumptions,
    # not using realized demand. No look-ahead.
    for m in range(1,7):
        first=date(2026,m,1); days=calendar.monthrange(2026,m)[1]
        factor=1+.09*math.sin(2*math.pi*(m-1)/6)+.018*(m-1)
        # Calendar-aware baseline: known weekday/weekend mix at prior month-end.
        # This is deterministic calendar information, not realized future demand.
        weighted_days=sum(.86 if calendar.weekday(2026,m,day)>=5 else 1.06 for day in range(1,days+1))
        fc=max(0,round(base*weighted_days*factor*(1+bias)*rng.uniform(.975,1.025)))
        monthly_fc[(p,first)]=fc
        FORECASTS.append(dict(product_id=p,forecast_created_on=(first-timedelta(days=1)).isoformat(),target_month=first.isoformat(),forecast_demand_units=fc,actual_customer_demand_units=monthly_actual[(p,first)]))

# One order is placed at each weekly review when projected inventory position is
# below order-up-to target. Orders are for finished goods from one primary supplier.
# Each PO has a planned receipt and one actual receipt; no partial receipts.
order_seq=0; order_state=[]
for product in PRODUCTS:
    p=product['product_id']; link=next(x for x in LINKS if x['product_id']==p); s=next(x for x in SUPPLIERS if x['supplier_id']==link['supplier_id'])
    policy=next(x for x in POLICIES if x['product_id']==p)
    stock=product['initial_inventory_units']; backlog=0; d=START
    while d<=END:
        # Morning receipt occurs before customer demand.
        receipts=sum(o['quantity_units'] for o in order_state if o['product_id']==p and o['actual_receipt_date']==d)
        stock+=receipts
        month=d.replace(day=1); days=calendar.monthrange(d.year,d.month)[1]
        planned_daily=monthly_fc[(p,month)]/days
        open_po=sum(o['quantity_units'] for o in order_state if o['product_id']==p and o['order_date']<=d and o['actual_receipt_date']>d)
        placed=0
        if (d-START).days%policy['review_period_days']==0:
            target=math.ceil(planned_daily*policy['target_cover_days'])
            needed=max(0,target-(stock+open_po))
            placed=math.ceil(needed/policy['order_multiple_units'])*policy['order_multiple_units']
            if placed:
                order_seq+=1; promised=d+timedelta(days=s['nominal_lead_days'])
                delay=rng.randint(1,s['max_delay_days']) if rng.random()<s['delay_probability'] else 0
                actual=promised+timedelta(days=delay)
                order_state.append(dict(po_id=f'PO{order_seq:04d}',product_id=p,supplier_id=s['supplier_id'],order_date=d,promised_receipt_date=promised,actual_receipt_date=actual,quantity_units=placed,delay_days=delay))
        opening=stock-receipts
        demand=demand_by_day[(p,d)]
        shipped=min(stock,demand); lost=demand-shipped; stock-=shipped
        # Lost sales (no backorders): unmet demand does not reduce tomorrow's inventory.
        DEMANDS.append(dict(date=d.isoformat(),product_id=p,customer_demand_units=demand,shipped_units=shipped,unmet_demand_units=lost))
        LEDGER.append(dict(date=d.isoformat(),product_id=p,opening_inventory_units=opening,receipts_units=receipts,shipped_units=shipped,closing_inventory_units=stock,safety_stock_units=policy['safety_stock_units'],below_safety_stock=int(stock<policy['safety_stock_units']),stockout_flag=int(lost>0),open_po_units_at_review=open_po,po_placed_units=placed))
        d+=timedelta(days=1)
for o in order_state:
    ORDERS.append({k:(v.isoformat() if isinstance(v,date) else v) for k,v in o.items()})

def write(name,rows):
    if not rows: raise ValueError(name)
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# [UNCHANGED] Reproduce all eight baseline CSVs for exact comparison.
for n,rows in [('products',PRODUCTS),('suppliers',SUPPLIERS),('product_supplier',LINKS),('inventory_policy',POLICIES),('demand_forecast',FORECASTS),('daily_demand',DEMANDS),('purchase_orders',ORDERS),('daily_inventory',LEDGER)]:write(n,rows)
# Fail-fast validation: event-sourced inventory, exact demand conservation,
# uniqueness, dates, PO receipts, no look-ahead forecasts.
assert len(LEDGER)==8*181 and len(DEMANDS)==len(LEDGER)
assert len({(x['date'],x['product_id']) for x in LEDGER})==len(LEDGER)
assert all(x['opening_inventory_units']+x['receipts_units']-x['shipped_units']==x['closing_inventory_units']>=0 for x in LEDGER)
assert all(x['customer_demand_units']==x['shipped_units']+x['unmet_demand_units'] for x in DEMANDS)
assert all(date.fromisoformat(x['forecast_created_on'])<date.fromisoformat(x['target_month']) for x in FORECASTS)
assert all(x['order_date']<=x['promised_receipt_date']<=x['actual_receipt_date'] for x in ORDERS)
for p in [x['product_id'] for x in PRODUCTS]:
    led=[x for x in LEDGER if x['product_id']==p]
    assert led[0]['opening_inventory_units']==next(x['initial_inventory_units'] for x in PRODUCTS if x['product_id']==p)
    assert all(led[i]['closing_inventory_units']==led[i+1]['opening_inventory_units'] for i in range(len(led)-1))
    for x in led:
        expected=sum(o['quantity_units'] for o in order_state if o['product_id']==p and o['actual_receipt_date'].isoformat()==x['date'])
        assert x['receipts_units']==expected
print('VALIDATION PASS | seed',SEED,'| daily rows',len(LEDGER),'| purchase orders',len(ORDERS))
for p in PRODUCTS:
    k=p['product_id']; l=[x for x in LEDGER if x['product_id']==k]; dm=[x for x in DEMANDS if x['product_id']==k]
    print(k,'below safety days',sum(x['below_safety_stock'] for x in l),'stockout days',sum(x['stockout_flag'] for x in l),'unmet units',sum(x['unmet_demand_units'] for x in dm))


# ============================================================================
# [ADDED SCENARIO V2] P001 17–21 day sensitivity analysis.
# Original baseline generation above remains unchanged and is reproduced first.
# Other 7 products are not simulated again under changed policies.
# ============================================================================
import hashlib  # [ADDED 1] Stable date-specific random draws for extra review dates
SCENARIO_PRODUCT='P001'  # [ADDED 2] Only product being tested
COVER_DAYS_TO_TEST=[17,18,19,20,21]  # [ADDED 3] One-variable policy sweep
SCENARIO_ROOT=OUT.parent/'p001_cover_sensitivity'  # [ADDED 4] Separate output
SCENARIO_ROOT.mkdir(parents=True,exist_ok=True)
product=next(x for x in PRODUCTS if x['product_id']==SCENARIO_PRODUCT)
policy=next(x for x in POLICIES if x['product_id']==SCENARIO_PRODUCT)
link=next(x for x in LINKS if x['product_id']==SCENARIO_PRODUCT)
s=next(x for x in SUPPLIERS if x['supplier_id']==link['supplier_id'])
assert policy['target_cover_days']==17
baseline_orders=[o for o in order_state if o['product_id']==SCENARIO_PRODUCT]
baseline_delay_by_date={o['order_date']:o['delay_days'] for o in baseline_orders}

# [ADDED 5] Freeze one delay outcome per REVIEW DATE for every scenario.
# Dates with a baseline PO preserve observed synthetic baseline delay exactly.
# Previously unused dates receive deterministic Bernoulli(0.12) + uniform(1..3)
# draws; NO automatic on-time delivery for extra scenario POs.
# Independent of scenario order count and Python hash randomization.
def date_draw(review_date, salt):
    payload=f'{SEED}|{SCENARIO_PRODUCT}|{review_date.isoformat()}|{salt}'.encode()
    return int.from_bytes(hashlib.sha256(payload).digest()[:8],'big') / 2**64

delay_by_review_date={}
d=START
while d<=END:
    if (d-START).days%policy['review_period_days']==0:
        if d in baseline_delay_by_date:
            delay_by_review_date[d]=baseline_delay_by_date[d]
        else:
            delayed=date_draw(d,'delayed')<s['delay_probability']
            delay_by_review_date[d]=(1+int(date_draw(d,'length')*s['max_delay_days'])) if delayed else 0
    d+=timedelta(days=1)

def write_rows(folder,name,rows):
    if not rows: raise ValueError(f'No data: {name}')
    with (folder/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# [ADDED 6] Reuse exact same daily demand, monthly forecasts, starting stock,
# supplier nominal lead, review days, order multiple, and same date-delay map.
# ONLY target_cover_days varies. Order dates, quantities and stock are outcomes.
comparisons=[]
all_inventory=[]
all_orders=[]
for cover in COVER_DAYS_TO_TEST:
    folder=SCENARIO_ROOT/f'cover_{cover}days';folder.mkdir(parents=True,exist_ok=True)
    scenario_orders=[];scenario_demand=[];scenario_inventory=[]
    stock=product['initial_inventory_units'];d=START
    while d<=END:
        receipts=sum(o['quantity_units'] for o in scenario_orders if o['actual_receipt_date']==d)
        stock+=receipts
        month=d.replace(day=1);days=calendar.monthrange(d.year,d.month)[1]
        planned_daily=monthly_fc[(SCENARIO_PRODUCT,month)]/days
        open_po=sum(o['quantity_units'] for o in scenario_orders if o['order_date']<=d and o['actual_receipt_date']>d)
        placed=0
        if (d-START).days%policy['review_period_days']==0:
            target=math.ceil(planned_daily*cover)  # [CHANGED] 17..21 instead of baseline 17
            needed=max(0,target-(stock+open_po))
            placed=math.ceil(needed/policy['order_multiple_units'])*policy['order_multiple_units']
            if placed:
                promised=d+timedelta(days=s['nominal_lead_days'])
                delay=delay_by_review_date[d]  # [CHANGED] common date-specific shock
                actual=promised+timedelta(days=delay)
                scenario_orders.append(dict(po_id=f'P001_C{cover}_PO{len(scenario_orders)+1:04d}',product_id=SCENARIO_PRODUCT,supplier_id=s['supplier_id'],order_date=d,promised_receipt_date=promised,actual_receipt_date=actual,quantity_units=placed,delay_days=delay))
        opening=stock-receipts
        demand=demand_by_day[(SCENARIO_PRODUCT,d)]
        shipped=min(stock,demand);lost=demand-shipped;stock-=shipped
        scenario_demand.append(dict(date=d.isoformat(),product_id=SCENARIO_PRODUCT,customer_demand_units=demand,shipped_units=shipped,unmet_demand_units=lost))
        scenario_inventory.append(dict(date=d.isoformat(),product_id=SCENARIO_PRODUCT,opening_inventory_units=opening,receipts_units=receipts,shipped_units=shipped,closing_inventory_units=stock,safety_stock_units=policy['safety_stock_units'],below_safety_stock=int(stock<policy['safety_stock_units']),stockout_flag=int(lost>0),open_po_units_at_review=open_po,po_placed_units=placed))
        d+=timedelta(days=1)
    # [ADDED] accounting, continuity, frozen demand and deterministic receipt checks
    assert len(scenario_inventory)==181
    assert all(x['opening_inventory_units']+x['receipts_units']-x['shipped_units']==x['closing_inventory_units']>=0 for x in scenario_inventory)
    assert all(x['customer_demand_units']==x['shipped_units']+x['unmet_demand_units'] for x in scenario_demand)
    assert all(x['customer_demand_units']==demand_by_day[(SCENARIO_PRODUCT,date.fromisoformat(x['date']))] for x in scenario_demand)
    assert all(scenario_inventory[i]['closing_inventory_units']==scenario_inventory[i+1]['opening_inventory_units'] for i in range(180))
    assert all(o['delay_days']==delay_by_review_date[o['order_date']] for o in scenario_orders)
    assert all(x['receipts_units']==sum(o['quantity_units'] for o in scenario_orders if o['actual_receipt_date']==date.fromisoformat(x['date'])) for x in scenario_inventory)
    orders_csv=[{k:(v.isoformat() if isinstance(v,date) else v) for k,v in o.items()} for o in scenario_orders]
    write_rows(folder,'daily_inventory',scenario_inventory)
    write_rows(folder,'daily_demand',scenario_demand)
    write_rows(folder,'purchase_orders',orders_csv)
    write_rows(folder,'demand_forecast',[x for x in FORECASTS if x['product_id']==SCENARIO_PRODUCT])
    write_rows(folder,'inventory_policy',[{**policy,'target_cover_days':cover}])
    total_demand=sum(x['customer_demand_units'] for x in scenario_demand)
    unmet=sum(x['unmet_demand_units'] for x in scenario_demand)
    avg_inv=sum(x['closing_inventory_units'] for x in scenario_inventory)/len(scenario_inventory)
    comparisons.append(dict(target_cover_days=cover,stockout_days=sum(x['stockout_flag'] for x in scenario_inventory),unmet_units=unmet,fill_rate=round(1-unmet/total_demand,6),avg_closing_inventory_units=round(avg_inv,2),avg_inventory_value_usd=round(avg_inv*product['unit_cost_usd'],2),po_count=len(scenario_orders),ordered_units=sum(o['quantity_units'] for o in scenario_orders),delayed_po_count=sum(o['delay_days']>0 for o in scenario_orders),total_customer_demand_units=total_demand))
    all_inventory.extend([{'target_cover_days':cover,**x} for x in scenario_inventory])
    all_orders.extend([{'target_cover_days':cover,**x} for x in orders_csv])
# [ADDED] Cross-check cover=17 reproduces original baseline EXACTLY.
base_inv=[x for x in LEDGER if x['product_id']==SCENARIO_PRODUCT]
base_dem=[x for x in DEMANDS if x['product_id']==SCENARIO_PRODUCT]
assert comparisons[0]['stockout_days']==sum(x['stockout_flag'] for x in base_inv)
assert comparisons[0]['unmet_units']==sum(x['unmet_demand_units'] for x in base_dem)
with (SCENARIO_ROOT/'cover_17days'/'daily_inventory.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
assert all(int(rows[i]['closing_inventory_units'])==base_inv[i]['closing_inventory_units'] for i in range(181))
write_rows(SCENARIO_ROOT,'kpi_comparison',comparisons)
write_rows(SCENARIO_ROOT,'all_scenarios_daily_inventory',all_inventory)
write_rows(SCENARIO_ROOT,'all_scenarios_purchase_orders',all_orders)
write_rows(SCENARIO_ROOT,'supplier_delay_by_review_date',[dict(review_date=d.isoformat(),delay_days=delay,baseline_had_order=int(d in baseline_delay_by_date)) for d,delay in sorted(delay_by_review_date.items())])
print('P001 17-21 sensitivity VALIDATION PASS')
for x in comparisons: print(x)
print('Output:',SCENARIO_ROOT)



# ============================================================================
# P001 2x2 counterfactual design: original/perfect forecast x original/all-on-time.
# Run with Python standard library; no original input files are overwritten.
# ============================================================================
FOUR_ROOT=OUT.parent/'p001_four_scenarios'
FOUR_ROOT.mkdir(parents=True,exist_ok=True)
months=[date(2026,m,1) for m in range(1,7)]
forecast_original={m:monthly_fc[(SCENARIO_PRODUCT,m)] for m in months}
forecast_perfect={m:monthly_actual[(SCENARIO_PRODUCT,m)] for m in months}
# The common date-specific delay schedule (above) preserves baseline delays and
# supplies deterministic delays for previously unused weekly review dates.
# In on-time cases EVERY newly generated PO is assigned zero delay, without exception.
CASES=[
 ('A_baseline',forecast_original,False),
 ('B_perfect_forecast',forecast_perfect,False),
 ('C_all_pos_on_time',forecast_original,True),
 ('D_perfect_forecast_all_pos_on_time',forecast_perfect,True),
]
comparison=[]; combined_daily=[]; combined_orders=[]
for case, forecasts, force_on_time in CASES:
    folder=FOUR_ROOT/case;folder.mkdir(parents=True,exist_ok=True)
    stock=product['initial_inventory_units'];d=START
    orders=[];inventory=[];demands=[]
    while d<=END:
        receipts=sum(o['quantity_units'] for o in orders if o['actual_receipt_date']==d)
        stock+=receipts
        month=d.replace(day=1)
        planned_daily=forecasts[month]/calendar.monthrange(d.year,d.month)[1]
        open_po=sum(o['quantity_units'] for o in orders if o['order_date']<=d and o['actual_receipt_date']>d)
        placed=0
        if (d-START).days%policy['review_period_days']==0:
            target=math.ceil(planned_daily*17)
            needed=max(0,target-(stock+open_po))
            placed=math.ceil(needed/policy['order_multiple_units'])*policy['order_multiple_units']
            if placed:
                promised=d+timedelta(days=s['nominal_lead_days'])
                delay=0 if force_on_time else delay_by_review_date[d]
                orders.append(dict(po_id=f'{case}_PO{len(orders)+1:04d}',product_id=SCENARIO_PRODUCT,supplier_id=s['supplier_id'],order_date=d,promised_receipt_date=promised,actual_receipt_date=promised+timedelta(days=delay),quantity_units=placed,delay_days=delay))
        opening=stock-receipts
        demand=demand_by_day[(SCENARIO_PRODUCT,d)]
        shipped=min(stock,demand);unmet=demand-shipped;stock-=shipped
        demands.append(dict(date=d.isoformat(),product_id=SCENARIO_PRODUCT,customer_demand_units=demand,shipped_units=shipped,unmet_demand_units=unmet))
        inventory.append(dict(date=d.isoformat(),product_id=SCENARIO_PRODUCT,opening_inventory_units=opening,receipts_units=receipts,shipped_units=shipped,closing_inventory_units=stock,safety_stock_units=policy['safety_stock_units'],below_safety_stock=int(stock<policy['safety_stock_units']),stockout_flag=int(unmet>0),open_po_units_at_review=open_po,po_placed_units=placed))
        d+=timedelta(days=1)
    assert len(inventory)==181
    assert all(x['opening_inventory_units']+x['receipts_units']-x['shipped_units']==x['closing_inventory_units']>=0 for x in inventory)
    assert all(x['customer_demand_units']==x['shipped_units']+x['unmet_demand_units'] for x in demands)
    assert all(inventory[i]['closing_inventory_units']==inventory[i+1]['opening_inventory_units'] for i in range(180))
    assert all(x['receipts_units']==sum(o['quantity_units'] for o in orders if o['actual_receipt_date']==date.fromisoformat(x['date'])) for x in inventory)
    assert all(x['customer_demand_units']==demand_by_day[(SCENARIO_PRODUCT,date.fromisoformat(x['date']))] for x in demands)
    assert all(o['delay_days']==(0 if force_on_time else delay_by_review_date[o['order_date']]) for o in orders)
    if force_on_time: assert all(o['actual_receipt_date']==o['promised_receipt_date'] for o in orders)
    if case=='A_baseline':
        assert all(inventory[i]==[x for x in LEDGER if x['product_id']==SCENARIO_PRODUCT][i] for i in range(181))
        assert all(demands[i]==[x for x in DEMANDS if x['product_id']==SCENARIO_PRODUCT][i] for i in range(181))
    orders_csv=[{k:(v.isoformat() if isinstance(v,date) else v) for k,v in o.items()} for o in orders]
    write_rows(folder,'daily_inventory',inventory)
    write_rows(folder,'daily_demand',demands)
    write_rows(folder,'purchase_orders',orders_csv)
    write_rows(folder,'demand_forecast',[{**f,'forecast_demand_units':forecasts[date.fromisoformat(f['target_month'])]} for f in FORECASTS if f['product_id']==SCENARIO_PRODUCT])
    write_rows(folder,'inventory_policy',[policy])
    total=sum(x['customer_demand_units'] for x in demands)
    unmet=sum(x['unmet_demand_units'] for x in demands)
    avg=sum(x['closing_inventory_units'] for x in inventory)/len(inventory)
    comparison.append(dict(scenario=case,target_cover_days=17,stockout_days=sum(x['stockout_flag'] for x in inventory),unmet_units=unmet,fill_rate=round(1-unmet/total,6),avg_closing_inventory_units=round(avg,2),avg_inventory_value_usd=round(avg*product['unit_cost_usd'],2),po_count=len(orders),ordered_units=sum(o['quantity_units'] for o in orders),delayed_po_count=sum(o['delay_days']>0 for o in orders),total_customer_demand_units=total))
    combined_daily.extend([dict(scenario=case,**row,customer_demand_units=demands[i]['customer_demand_units'],unmet_demand_units=demands[i]['unmet_demand_units']) for i,row in enumerate(inventory)])
    combined_orders.extend([dict(scenario=case,**row) for row in orders_csv])
write_rows(FOUR_ROOT,'kpi_comparison',comparison)
write_rows(FOUR_ROOT,'all_scenarios_daily_inventory',combined_daily)
write_rows(FOUR_ROOT,'all_scenarios_purchase_orders',combined_orders)
write_rows(FOUR_ROOT,'forecast_original_vs_perfect',[dict(month=m.isoformat(),original_forecast_units=forecast_original[m],perfect_forecast_units=forecast_perfect[m],difference_units=forecast_perfect[m]-forecast_original[m]) for m in months])
print('\nP001 2x2 COUNTERFACTUAL VALIDATION PASS')
for c in comparison: print(c)
print('Output:',FOUR_ROOT)
