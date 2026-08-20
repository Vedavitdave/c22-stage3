import nbformat, sys, traceback, time
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError
nb = nbformat.read("/tmp/C22_Stage3_Validation_PATCHED_RUN.ipynb", as_version=4)
client = NotebookClient(nb, timeout=7200, kernel_name="python3",
                        resources={"metadata": {"path": "/tmp/c22run"}}, allow_errors=False)
t0=time.time(); status="COMPLETED"
try:
    client.execute()
except CellExecutionError:
    status="ERROR"; traceback.print_exc(file=sys.stderr)
finally:
    nbformat.write(nb, "/tmp/C22_Stage3_Validation_EXECUTED_RETRY.ipynb")
print(f"EXECUTION STATUS: {status}  ({time.time()-t0:.1f}s)")
