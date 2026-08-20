import nbformat, sys, traceback
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

nb = nbformat.read("/tmp/C22_Stage3_Validation_RUN.ipynb", as_version=4)
client = NotebookClient(nb, timeout=5400, kernel_name="python3",
                        resources={"metadata": {"path": "/tmp/c22run"}},
                        allow_errors=False)
status = "COMPLETED"
try:
    client.execute()
except CellExecutionError:
    status = "ERROR"
    traceback.print_exc(file=sys.stderr)
finally:
    nbformat.write(nb, "/tmp/C22_Stage3_Validation_EXECUTED.ipynb")
print("EXECUTION STATUS:", status)
