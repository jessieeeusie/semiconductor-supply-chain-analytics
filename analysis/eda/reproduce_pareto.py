"""Reproduce the two existing EDA Pareto views directly from frozen V2.2 raw data."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / 'dataset/data/raw/csv'
d = pd.read_csv(RAW / 'daily_demand.csv')
d['unmet_units'] = d.customer_demand_units - d.shipped_units
d['stockout'] = d.unmet_units > 0
kpi = d.groupby('product_id',as_index=False).agg(unmet_units=('unmet_units','sum'),stockout_days=('stockout','sum'),demand=('customer_demand_units','sum'),shipped=('shipped_units','sum'))
kpi['fill_rate'] = kpi.shipped / kpi.demand
assert kpi.unmet_units.sum() == 502 and kpi.stockout_days.sum() == 41
kpi.to_csv(HERE/'product_service_kpis.csv',index=False)
for field,label,title,filename in [
    ('unmet_units','Unmet units','Pareto analysis of unmet demand','pareto_unmet_units.png'),
    ('stockout_days','Stockout product-days','Pareto analysis of stockout frequency','pareto_stockout_days.png')]:
    a=kpi.sort_values([field,'product_id'],ascending=[False,True])
    cum=a[field].cumsum()/a[field].sum()
    fig,ax=plt.subplots(figsize=(8.8,4.7),dpi=150)
    fig.patch.set_facecolor('white')
    ax.set_axisbelow(True); ax.grid(axis='y',color='#e6edf3',linewidth=.7)
    bars=ax.bar(a.product_id,a[field],color=['#28567d' if x in ('P001','P002') else '#91b0c6' for x in a.product_id],width=.66)
    ax.bar_label(bars,padding=4,fontsize=10,color='#243c51')
    ax.set_ylim(0,max(a[field])*1.25); ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel(label,color='#243c51')
    b=ax.twinx(); b.plot(a.product_id,cum,color='#cf7c27',marker='o',linewidth=2.1,markersize=5)
    b.axhline(.8,color='#8894a0',linestyle='--',linewidth=1)
    b.set_ylim(0,1.12); b.set_yticks([0,.2,.4,.6,.8,1]); b.yaxis.set_major_formatter(PercentFormatter(1)); b.set_ylabel('Cumulative share',color='#a65a15')
    for j in (1,3):
        b.annotate(f'{cum.iloc[j]:.1%}',(j,cum.iloc[j]),xytext=(0,8),textcoords='offset points',ha='center',fontsize=10,color='#a65a15',fontweight='bold')
    for x in (ax,b):
        x.spines[['top']].set_visible(False)
    ax.set_title(title,loc='left',fontsize=15,fontweight='bold',color='#172d42',pad=15)
    fig.text(.12,.015,'Synthetic V2.2 | Jan–Jun 2026 | P001/P002 highlighted; dashed line = 80% reference',fontsize=9,color='#627486')
    fig.tight_layout(rect=(0,.04,1,1)); fig.savefig(HERE/filename,bbox_inches='tight'); plt.close(fig)
