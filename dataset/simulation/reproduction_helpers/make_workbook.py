import csv
from pathlib import Path
from artifact_tool import Workbook, SpreadsheetFile
root=Path(__file__).resolve().parents[2]
wb=Workbook.create()
intro=wb.worksheets.add('START HERE')
rows=[['SEMICONDUCTOR SUPPLY CHAIN — V2.2',''],['Dataset type','Synthetic educational simulation; not real company data'],['Scope','8 finished-goods SKUs | 4 suppliers | 2026-01-01 to 2026-06-30'],['Important','Only analyst-facing operational data and policies appear in this workbook'],['Start','Read docs/EDA_START_HERE.md, then explore the 8 data sheets'],['Forecast V2.2','Monthly forecast accounts for the known weekday/weekend mix of the target month'],['Analysis caution','Stockout means unmet customer demand; below safety is only a warning'],['Policy caution','Target cover is intentionally lean for stress-test; initial open POs = 0'],['Dates','ISO YYYY-MM-DD strings; convert to Excel dates when grouping by month'],['Reference answers','In separate reference/ folder; do not open before EDA']]
intro.get_range('A1:B10').values=rows
intro.get_range('A1:B1').format={'fill':'#17324D','font':{'color':'#FFFFFF','bold':True},'row_height':30}
intro.get_range('A2:A10').format={'font':{'bold':True,'color':'#17324D'}}
intro.get_range('A:A').format.column_width=29
intro.get_range('B:B').format.column_width=90
for name in ['products','suppliers','product_supplier','inventory_policy','demand_forecast','daily_demand','purchase_orders','daily_inventory']:
    with (root/'data/raw/csv'/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f: data=list(csv.reader(f))
    header=data[0]
    rows=[]
    for row in data:
        rr=[]
        for h,v in zip(header,row):
            if h.endswith('_units') or h.endswith('_days') or h=='unit_cost_usd':
                try:rr.append(float(v) if '.' in v else int(v))
                except ValueError:rr.append(v)
            else:rr.append(v)
        rows.append(rr)
    sh=wb.worksheets.add(name)
    sh.get_range_by_indexes(0,0,len(rows),len(header)).values=rows
    sh.get_range_by_indexes(0,0,1,len(header)).format={'fill':'#17324D','font':{'color':'#FFFFFF','bold':True},'row_height':29}
    sh.get_range_by_indexes(0,0,len(rows),len(header)).format.column_width=23
    sh.freeze_panes.freeze_rows(1)
    # simple wide headers; no precomputed KPI columns
out=root/'data/raw/analyst_raw_data.xlsx'
SpreadsheetFile.export_xlsx(wb).save(str(out))
print('EXPORTED',out,out.stat().st_size)
