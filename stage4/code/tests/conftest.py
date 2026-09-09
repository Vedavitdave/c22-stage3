import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parent / "prototype"))
sys.path.insert(0, str(CODE.parents[1] / "code"))   # frozen Stage 3 package
sys.path.insert(0, str(Path(__file__).resolve().parent))  # so `synth` imports plainly
