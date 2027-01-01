"""Run the NewMathAgent FastAPI server via `python -m api`."""

from __future__ import annotations

import argparse
import os
import sys

import uvicorn

from api.app import create_app
from api.local_access import require_loopback_bind, require_single_worker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the NewMathAgent FastAPI server")
    parser.add_argument("--host", default=os.environ.get("NMA_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("NMA_PORT", "8000")))
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        host = require_loopback_bind(args.host)
        require_single_worker(args.workers)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    os.environ["NMA_PORT"] = str(args.port)
    uvicorn.run(create_app(service_port=args.port), host=host, port=args.port, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
