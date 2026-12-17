"""Cross-dataset consistency checks behind reports/data_review.md.

Usage: python consistency_checks.py   (reads data/raw)
"""
import os
from pathlib import Path

import pandas as pd, numpy as np
os.chdir(Path(__file__).resolve().parent / "data" / "raw")
L=lambda n:pd.read_csv(n)
m=L("01_fund_master.csv");n=L("02_nav_history.csv");a=L("03_aum_by_fund_house.csv");s=L("04_monthly_sip_inflows.csv");c=L("05_category_inflows.csv");f=L("06_industry_folio_count.csv");p=L("07_scheme_performance.csv");t=L("08_investor_transactions.csv");h=L("09_portfolio_holdings.csv");b=L("10_benchmark_indices.csv")
n.date=pd.to_datetime(n.date);b.date=pd.to_datetime(b.date);t.transaction_date=pd.to_datetime(t.transaction_date)
print("NAV",n.date.min(),n.date.max(),n.groupby("amfi_code").size().agg(["min","max"]).tolist(),"weekend",(n.date.dt.day_of_week>4).sum(),"nonpos",(n.nav<=0).sum())
n=n.sort_values(["amfi_code","date"]);r=n.groupby("amfi_code").nav.pct_change()
print("jumps>10%",(r.abs()>.1).sum(),"max",r.abs().max(),"zero-change share",(r==0).mean().round(4))
print("Republic day rows",(n.date.dt.strftime('%m-%d')=='01-26').sum(),"Aug15",(n.date.dt.strftime('%m-%d')=='08-15').sum(),"bdays",len(pd.bdate_range(n.date.min(),n.date.max())))
W=n.pivot(index="date",columns="amfi_code",values="nav")
def cagr(y):
    end=W.index[-1];st=W.loc[:end-pd.DateOffset(years=y)]
    return ((W.iloc[-1]/st.iloc[-1])**(1/y)-1)*100 if len(st) else None
for y,col in ((1,"return_1yr_pct"),(3,"return_3yr_pct")):
    x=p.set_index("amfi_code")[col];z=cagr(y)
    d=(x-z).dropna();print(col,"median abs diff vs NAV",d.abs().median().round(2),"max",d.abs().max().round(2),">2pts",(d.abs()>2).sum(),"corr",x.corr(z).round(2))
dr=W.pct_change();vol=dr.std()*np.sqrt(252)*100
print("vol diff median",(p.set_index("amfi_code").std_dev_ann_pct-vol).abs().median().round(2),"corr",p.set_index("amfi_code").std_dev_ann_pct.corr(vol).round(2))
dd=((W/W.cummax())-1).min()*100
print("dd corr",p.set_index("amfi_code").max_drawdown_pct.corr(dd).round(2))
j=p.merge(m,on="amfi_code",suffixes=("","_m"))
for k in ["scheme_name","fund_house","plan","expense_ratio_pct"]: print("perf vs master mismatch",k,(j[k]!=j[k+"_m"]).sum())
print("category mismatch vs sub_category",(j.category!=j.sub_category).sum(),"risk",(j.risk_grade!=j.risk_category).sum())
print("direct expense >= regular?");mm=m.assign(k=m.scheme_name.str.replace(r" - (Regular|Direct).*","",regex=True))
q=mm.pivot_table(index="k",columns="plan",values="expense_ratio_pct").dropna();print((q.Direct>=q.Regular).sum(),"of",len(q))
print("sebi codes");print(m.groupby("sebi_category_code").sub_category.unique())
print("AUM mismatch",(abs(a.aum_lakh_crore*1e5-a.aum_crore)>1).sum(),sorted(a.date.unique()))
print("AUM houses vs master",set(a.fund_house)^set(m.fund_house))
y=(s.sip_inflow_crore/s.sip_inflow_crore.shift(12)-1)*100
print("yoy diff>0.1",(abs(y-s.yoy_growth_pct)>.1).sum());print(s[(abs(y-s.yoy_growth_pct)>.1)|(s.new_sip_accounts_lakh>20)])
print("sip aum jumps",s[s.sip_aum_lakh_crore.pct_change().abs()>.1][["month","sip_aum_lakh_crore"]].values.tolist())
print("cat months",c.month.nunique(),c.month.min(),c.month.max(),c.category.nunique())
e=f.iloc[:,2:].sum(axis=1);print("folio sum diff max",(e-f.total_folios_crore).abs().max().round(2),f.month.tolist())
print("tx",t.transaction_date.min(),t.transaction_date.max(),t.transaction_type.value_counts().to_dict(),"dups",t.duplicated().sum(),"investors",t.investor_id.nunique(),"unknown codes",(~t.amfi_code.isin(m.amfi_code)).sum(),"weekend",(t.transaction_date.dt.day_of_week>4).sum())
print(t.groupby("transaction_type").amount_inr.agg(["min","median","max"]))
print({k:t[k].unique().tolist()[:8] for k in ["kyc_status","city_tier","age_group","gender","payment_mode"]})
for k in ["state","city_tier","age_group","gender","annual_income_lakh","city"]: print("investors with >1",k,(t.groupby("investor_id")[k].nunique()>1).sum())
print("kyc not verified",(t.kyc_status!="Verified").mean().round(3),"SIP<500",((t.transaction_type=="SIP")&(t.amount_inr<500)).sum())
print("city->state multiple",(t.groupby("city").state.nunique()>1).sum())
w=h.groupby("amfi_code").weight_pct.sum();print("weights sum",w.min().round(2),w.max().round(2),"funds",len(w),"no holdings",len(set(m.amfi_code)-set(h.amfi_code)),m[~m.amfi_code.isin(h.amfi_code)].sub_category.unique())
print("symbols with >1 price",(h.groupby("stock_symbol").current_price_inr.nunique()>1).sum(),"of",h.stock_symbol.nunique(),"max weight",h.weight_pct.max())
print("bench",b.columns.tolist(),b.date.min(),b.date.max(),b.iloc[:,1].unique().tolist(),b.groupby(b.columns[1]).size().to_dict())
bc=b.columns;B=b.pivot(index="date",columns=bc[1],values=bc[2]);print("bench max daily",B.pct_change().abs().max().round(3).to_dict())
print("master benchmarks",m.benchmark.unique().tolist())
