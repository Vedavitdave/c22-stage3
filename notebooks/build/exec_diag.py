import nbformat, sys, traceback, time
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError
nb=nbformat.read("/tmp/c22run/C22_Stage3_PostHoldout_Diagnostics_FINAL_RUN.ipynb", as_version=4)
cl=NotebookClient(nb, timeout=7200, kernel_name="python3",
                  resources={"metadata":{"path":"/tmp/c22run"}}, allow_errors=False)
t0=time.time(); st="COMPLETED"
try: cl.execute()
except CellExecutionError: st="ERROR"; traceback.print_exc(file=sys.stderr)
finally: nbformat.write(nb, "/tmp/C22_Stage3_PostHoldout_Diagnostics_EXECUTED.ipynb")
print(f"EXECUTION STATUS: {st} ({time.time()-t0:.1f}s)")
