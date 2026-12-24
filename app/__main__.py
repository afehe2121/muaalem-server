"""Run with: python -m app  (binds 127.0.0.1:8000 unless HOST / PORT are set)."""

import os

import uvicorn

from .main import create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))
