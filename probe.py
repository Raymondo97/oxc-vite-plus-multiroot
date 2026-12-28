"""Print Vite+ startup, formatting and diagnostic results without VS Code."""

import json
import os
from pathlib import Path
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / "library"
APP = ROOT / "app"
FRONTEND = APP / "frontend"


def command(project, tool):
    return ["node", project / "node_modules/vite-plus/bin/vp", tool, "--lsp"]


def send(server, **message):
    body = json.dumps({"jsonrpc": "2.0", **message}).encode()
    server.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    server.stdin.flush()


def response(server, request_id):
    while True:
        headers = {}
        while True:
            line = server.stdout.readline()
            if not line:
                raise RuntimeError("Server exited before replying")
            if not line.strip():
                break
            key, value = line.decode().split(":", 1)
            headers[key.lower()] = value.strip()
        message = json.loads(server.stdout.read(int(headers["content-length"])))
        if message.get("method") == "textDocument/publishDiagnostics":
            params = message["params"]
            codes = [item["code"] for item in params["diagnostics"]]
            if codes:
                print(params["uri"].removeprefix(ROOT.as_uri()), codes)
        elif "method" in message and "id" in message:
            send(server, id=message["id"], error={"code": -32601, "message": "Unsupported"})
        elif message.get("id") == request_id:
            if "error" in message:
                raise RuntimeError(message["error"])
            return message["result"]


def session(server, tool, folders, projects):
    send(server, id=1, method="initialize", params={
        "processId": os.getpid(),
        "rootUri": folders[0].as_uri(),
        "capabilities": {"workspace": {"workspaceFolders": True}},
        "workspaceFolders": [{"name": d.name, "uri": d.as_uri()} for d in folders],
    })
    response(server, 1)
    send(server, method="initialized", params={})
    for index, project in enumerate(projects, 2):
        path = project / ("src/format.ts" if tool == "fmt" else "src/lint.ts")
        source = 'export const message=  "hello";\n' if tool == "fmt" else path.read_text()
        document = {"uri": path.as_uri()}
        send(server, method="textDocument/didOpen", params={"textDocument": {
            **document, "languageId": "typescript", "version": 1, "text": source,
        }})
        if tool == "fmt":
            send(server, id=index, method="textDocument/formatting", params={
                "textDocument": document, "options": {"tabSize": 2, "insertSpaces": True},
            })
            # This fixture has one ASCII source line and a trailing newline.
            for edit in sorted(response(server, index) or [],
                               key=lambda e: e["range"]["start"]["character"], reverse=True):
                start, end = edit["range"]["start"], edit["range"]["end"]
                stop = len(source) if end["line"] else end["character"]
                source = source[:start["character"]] + edit["newText"] + source[stop:]
            print(path.relative_to(ROOT), source.strip())
    if tool == "lint":
        time.sleep(2)  # Allow asynchronous diagnostics to arrive before shutdown.
    send(server, id=4, method="shutdown", params=None)
    response(server, 4)
    send(server, method="exit", params=None)
    server.wait(timeout=5)


def main():
    for tool in ["fmt", "lint"]:
        for cwd in [ROOT, APP]:
            result = subprocess.run(command(LIBRARY, tool), cwd=cwd, input=b"",
                                    capture_output=True, timeout=10)
            print(tool, cwd.relative_to(ROOT), "exit", result.returncode,
                  result.stderr.decode().strip())
        for folders, projects in [([FRONTEND], [FRONTEND]),
                                  ([LIBRARY, ROOT, APP], [LIBRARY, FRONTEND])]:
            print(tool, "workspace folders", [str(d.relative_to(ROOT)) for d in folders])
            with subprocess.Popen(command(folders[0], tool), cwd=folders[0],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
                timer = threading.Timer(20, server.kill)
                timer.start()
                try:
                    session(server, tool, folders, projects)
                finally:
                    timer.cancel()
                    if server.poll() is None:
                        server.kill()


if __name__ == "__main__":
    main()
