"""Run the NewMathAgent FastAPI server via `python -m api`."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.environ.get("NMA_HOST", "127.0.0.1")
    port = int(os.environ.get("NMA_PORT", "8000"))
    uvicorn.run("api.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
