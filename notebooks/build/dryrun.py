import json, os, sys, traceback, time
os.chdir("/tmp/c22run")
nb = json.load(open("/tmp/c22run/C22_Stage3_Validation.ipynb"))
ns = {}
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    if "RUN = False" in src or "def run_validation" in src:
        print(f"[cell {i:>2}] SKIPPED — 10c orchestration (holdout gate). NOT executed.")
        continue
    t0 = time.time()
    try:
        exec(compile(src, f"cell{i}", "exec"), ns)
        print(f"[cell {i:>2}] ok  ({time.time()-t0:.1f}s)")
    except Exception as e:
        print(f"[cell {i:>2}] ERROR {type(e).__name__}: {e}")
        traceback.print_exc()
        sys.exit(1)
# constraint proof
tr = ns.get("train")
if tr is not None:
    print("\nCAMPAIGNS LOADED:", sorted(tr["campaign"].unique()))
    print("max campaign =", int(tr["campaign"].max()), "(must be <= 52)")
