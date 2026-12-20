# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Entry point when running as a bundled executable (PyInstaller): with no
arguments, the web app; with any, the command-line app — one executable for
both (`wildintel-zooniverse import --help`)."""
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

PORT_SCAN_SPAN = 100


def _find_free_port(start: int, end: int) -> int:
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if sys.platform == "win32":
                # SO_REUSEADDR would let it bind a port where another process listens; this one does not
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port between {start} and {end}")


def _open_browser(url: str) -> None:
    time.sleep(1.8)
    webbrowser.open(url)


def _serve() -> None:
    # Imported here: the web app sets up the log for itself — the
    # command-line app, its own way.
    import logging

    from wildintel_zooniverse.web import access
    from wildintel_zooniverse.web.main import app
    from wildintel_zooniverse.web.settings import settings

    port = _find_free_port(settings.port, settings.port + PORT_SCAN_SPAN - 1)
    # The API answers only the browser the app opens (see web.access): the token goes in the address it opens, once.
    token = access.new_token()
    access.use_token(token)
    logging.getLogger("uvicorn.access").addFilter(access.HideToken())
    url = f"http://127.0.0.1:{port}/?token={token}"
    print(f"Server on http://127.0.0.1:{port} — open it at {url}", flush=True)
    threading.Thread(target=_open_browser, args=(url,), daemon=True).start()
    # log_config=None: uvicorn's loggers go through the app's own handlers
    # (console + log file, see logging_setup), at its level.
    uvicorn.run(app, host="127.0.0.1", port=port, log_config=None, log_level=None)


if __name__ == "__main__":
    if sys.argv[1:]:
        from wildintel_zooniverse.entrypoints.cli.app import run

        run()
    else:
        _serve()
