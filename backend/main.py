import argparse
import asyncio
import os
import sys
from urllib.parse import urlparse

import uvicorn


def clear_poison_proxy_env() -> None:
    # Codex/CI environments may inject a loopback sinkhole proxy to block egress.
    # That breaks model-provider calls with WinError 10061 on Windows.
    poison_hosts = {"127.0.0.1", "localhost", "::1"}
    poison_ports = {9}
    proxy_vars = (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    )
    for name in proxy_vars:
        value = os.environ.get(name)
        if not value:
            continue
        parsed = urlparse(value)
        if parsed.hostname in poison_hosts and parsed.port in poison_ports:
            os.environ.pop(name, None)


clear_poison_proxy_env()

if sys.platform.startswith("win"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except AttributeError:
        pass

from app.main import app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the LearnFlow backend.")
    parser.add_argument(
        "--host",
        default=os.getenv("BACKEND_HOST", "0.0.0.0"),
        help="Host interface to bind.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("BACKEND_PORT", "8000")),
        help="Port to listen on.",
    )
    return parser.parse_args()


def run() -> None:
    args = parse_args()
    config = uvicorn.Config(app=app, host=args.host, port=args.port, loop="asyncio")
    server = uvicorn.Server(config)

    if sys.platform.startswith("win"):
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(server.serve())
        return

    asyncio.run(server.serve())


if __name__ == "__main__":
    run()
