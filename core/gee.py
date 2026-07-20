import os

import ee
from dotenv import load_dotenv

load_dotenv()

_initialized = False


def ensure_initialized() -> None:
    global _initialized
    if _initialized:
        return
    project = os.environ["GCP_PROJECT_ID"]
    ee.Initialize(project=project)
    _initialized = True
