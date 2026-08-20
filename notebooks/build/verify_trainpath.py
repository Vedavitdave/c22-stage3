import json, os, sys, traceback
os.chdir("/tmp/c22run")
nb=json.load(open("/tmp/c22run/_verify.ipynb")); ns={}
for i,c in enumerate(nb["cells"]):
    if c["cell_type"]!="code": continue
    src="".join(c["source"])
    if "RUN = False" in src or "def run_validation" in src:
        print(f"[cell {i}] SKIPPED (10c gate — not executed)"); continue
    try: exec(compile(src,f"c{i}","exec"), ns)
    except Exception as e:
        print(f"[cell {i}] ERROR {type(e).__name__}: {e}"); traceback.print_exc(); sys.exit(1)
print("\nmax train campaign:", int(ns["train"]["campaign"].max()))
