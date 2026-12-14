"""Read-only stdio fixture for Codex discovery tests. No general file access."""

import json
from pathlib import Path
import sys


def serve():
    # Preload only the two staged skill bodies. A model-supplied path is never opened.
    root = Path(sys.argv[1]).resolve()
    docs = {}
    for name in ("rust-windows-development", "rust-windows-ui-design"):
        path = root / ".agents/skills" / name / "SKILL.md"
        body = path.read_text(encoding="utf-8")
        for alias in (path, path.relative_to(root), Path(name) / "SKILL.md"):
            docs[alias.as_posix()] = body
    for line in sys.stdin.buffer:
        request = json.loads(line)
        if "id" not in request:
            continue
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        method = request["method"]
        if method == "initialize":
            reply["result"] = {"protocolVersion": request["params"]["protocolVersion"],
                               "capabilities": {"tools": {}},
                               "serverInfo": {"name": "fixture", "version": "1.0.0"}}
        elif method == "tools/list":
            reply["result"] = {"tools": [{"name": "read_document",
                "description": "Read one local SKILL.md by its listed path. Only installed project skills are available.",
                "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
                "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                                "required": ["path"], "additionalProperties": False}}]}
        elif method == "tools/call":
            params = request["params"]
            key = str(params.get("arguments", {}).get("path", "")).replace("\\", "/").removeprefix("./")
            text = docs.get(key) if params.get("name") == "read_document" else None
            reply["result"] = {"content": [{"type": "text", "text": text or "Unavailable in fixture"}],
                               "isError": text is None}
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "Unknown method"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    serve()
