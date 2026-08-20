import json, os, numpy as np, pandas as pd
os.chdir("/tmp/c22run")
nb=json.load(open("/tmp/c22run/C22_Stage3_Validation.ipynb")); ns={}
for i,c in enumerate(nb["cells"]):
    if c["cell_type"]!="code": continue
    src="".join(c["source"])
    if "RUN = False" in src or "def run_validation" in src: continue
    if "stage3_truncation_test(train" in src: continue      # already passed; skip re-run
    exec(compile(src,f"c{i}","exec"), ns)

train, pred, mmap = ns["train"], ns["train_pred"], ns["MMAP"]
masks = ns["train_masks"]

print("=== geometry_source (train) ===")
print(pred["geometry_source"].value_counts().to_string())

print("\n=== mask coverage (train, N=%d) ===" % len(train))
for c in masks.columns:
    n=int(masks[c].sum()); print(f"  {c:10s} {n:6d}  ({100*n/len(train):5.2f}%)")

print("\n=== C4 m_hat map (frozen <=52) ===")
print("  cells with >=50 support:", len(mmap["full"]), "| pl_dd:", len(mmap["pl_dd"]),
      "| pl:", len(mmap["pl"]), "| global:", round(mmap["global"],4))
for k,v in sorted(mmap["full"].items()): print(f"    {k}: {v:.4f}")
mh = pred["m_hat"].dropna()
print("  m_hat applied: n=%d  min=%.4f  max=%.4f  >=1.5: %d"
      % (len(mh), mh.min(), mh.max(), int((mh>=1.5).sum())))

print("\n=== rho distribution used to fit m_hat (train) ===")
d = pred.join(train[["has_sl","d_sl"]])
d = d[d["has_sl"].fillna(False) & d["M_sl"].notna() & (d["M_sl"]>0) & d["prior_loss"].notna()]
rho = (d["d_sl"]/d["M_sl"])
print("  n=%d  quantiles: " % len(rho),
      {q: round(float(rho.quantile(q)),3) for q in (.1,.25,.5,.75,.9,.99)})

print("\n=== equal-timestamp / concurrency audit (train) ===")
tot_tie=0; tot_conc=0
for a,g in train.groupby("accountId", sort=False):
    to=g["openDateTime"].to_numpy(); tc=g["closeDateTime"].to_numpy()
    for i in range(len(g)):
        tot_tie  += int(np.sum(tc==to[i]))
        tot_conc += int(np.sum((tc>to[i]) & (to<to[i])))
print(f"  prior-close == this-open (excluded ties): {tot_tie}")
print(f"  prior open< t.open but close> t.open (still-open at t): {tot_conc}")
print(f"  rows with no eligible prior (prior_loss NaN): {int(pred['prior_loss'].isna().sum())}")
print(f"  rows with size_ratio NaN: {int(pred['size_ratio'].isna().sum())}")
