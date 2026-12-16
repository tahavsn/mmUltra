"""One private data root shared by the CLI and its rendering subprocesses."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = Path(os.environ.get('MMULTRA_HOME') or ROOT/'local').expanduser().resolve()
