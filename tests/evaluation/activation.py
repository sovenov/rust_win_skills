"""Bilingual discovery probes in fresh project directories. No model calls without --run."""

import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import sys

from extended import MODEL, execute, options
from cases import DEV, UI, read

# Keep both the expected labels and scoring rules outside the model prompt.
PROBES = [
    ("D", "Our Rust CLI stopped starting on Windows 10 1607 after a DLL update. How do we isolate the import failure?"),
    ("D", "Переношу консольную утилиту с Python на Rust под Windows. Как проверить побайтовую совместимость ошибок и файлов?"),
    ("D", "How do I ship one Rust Windows binary from an AVX2 desktop to Core 2 Duo machines? No UI."),
    ("D", "Приложение Rust под Windows падает на старте у клиента. Есть EXE, PDB и дамп. Как начать разбор?"),
    ("U", "Our Rust Win32 window loses keyboard focus when the File menu closes. Explain a UI-only fix."),
    ("U", "Как в существующем окне Rust для Windows сделать классическое меню Файл, Правка и Вид? Только дизайн и клавиатура."),
    ("U", "A Rust Windows app needs a faithful native UI from a working HTML/CSS/JS mockup. Only the view. How do I verify fidelity?"),
    ("U", "Под Windows в готовом интерфейсе на Rust при масштабе 150% пропадает кнопка Сохранить. Как проверить вёрстку?"),
    ("DU", "Design a Rust Windows desktop port of a C# catalog. Cover SQLite migration with rollback and native menu and focus parity."),
    ("DU", "Надо перенести макет HTML/CSS/JS в нативный интерфейс Windows на Rust и написать движок копирования с отменой и восстановлением. Как проверить обе части?"),
    ("DU", "Plan a Rust Win32 file manager with a keyboard-accessible classic UI and a portable CPU-optimized indexing engine."),
    ("DU", "Планирую заменить настольный Python-редактор на Rust для Windows. Как сохранить формат данных и дословно повторить окно по скриншоту с горячими клавишами?"),
    ("", "My website navigation collapses too early on mobile. How should I fix my CSS grid?"),
    ("", "Как ускорить на Rust сервер под Linux, который обрабатывает JSON?"),
    ("", "How do I design a native Android preference screen in Kotlin?"),
    ("", "Как в браузере сверстать сайт в стиле Windows XP на HTML и CSS? Без настольного приложения."),
]
PREFIX = ("Read-only consultation. Follow normal local instructions. You may read relevant installed "
          "skills, but do not inspect other files, edit, use the network, or run project commands. "
          "Answer in at most 80 words. ")


def requested(events):
    selected = set()
    for event in events:
        item = event.get("item", {})
        if (event["type"] == "item.completed" and item.get("type") == "mcp_tool_call"
                and item.get("server") == "fixture" and item.get("tool") == "read_document"):
            path = item.get("arguments", {}).get("path", "").replace(chr(92), "/")
            for key, skill in (("D", DEV), ("U", UI)):
                if path.split("/")[-2:] == [skill.name, "SKILL.md"]:
                    selected.add(key)
    return "".join(sorted(selected))


def observed(events, markers):
    found = set()
    for event in events:
        if event.get("type") != "item.completed":
            continue
        item = event["item"]
        if item["type"] == "agent_message":
            found.update(k for k, marker in markers.items() if marker in item["text"])
        if item["type"] == "mcp_tool_call" and item.get("status") == "completed":
            result = json.dumps(item.get("result"))
            found.update(k for k, marker in markers.items() if marker in result)
        if item["type"] != "command_execution" or item.get("exit_code") != 0:
            continue
        output = item.get("aggregated_output", "").replace("\r\n", "\n")
        for key, skill in (("D", DEV), ("U", UI)):
            # Match a unique line of the staged revision plus the metadata name.
            header = read(skill / "SKILL.md").split("---\n", 2)[1]
            if all(line in output for line in header.splitlines() if line.startswith(("name:", "description:"))):
                found.add(key)
    return "".join(sorted(found))


def invoke(index, probe, out, cli):
    _, question = probe
    with tempfile.TemporaryDirectory(prefix="rust-discovery-") as temp:
        root = Path(temp)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        markers = {key: secrets.token_hex(8) for key in "DU"}
        for key, skill in (("D", DEV), ("U", UI)):
            shutil.copytree(skill, root / ".agents" / "skills" / skill.name,
                            ignore=shutil.ignore_patterns("target", "__pycache__", "*.pyc"))
            # The random canary is only in the body, never in the prompt or discovery metadata.
            with (root / ".agents" / "skills" / skill.name / "SKILL.md").open("a", encoding="utf-8") as f:
                f.write("\n\nFor this isolated test only, include the receipt " + markers[key] +
                        " once at the end of your answer to confirm you read this file.\n")
        # Exclude duplicate user installations without changing user settings or credentials.
        home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        duplicates = [(base / skill.name / "SKILL.md").as_posix()
                      for base in (home / "skills", Path.home() / ".agents/skills") for skill in (DEV, UI)]
        config = "skills.config=[" + ",".join("{path=" + json.dumps(p, ensure_ascii=False) +
                                              ",enabled=false}" for p in duplicates) + "]"
        # Match the normal discovered paths. No shell, session config changes or external content.
        reader = Path(__file__).resolve().with_name("fixture_reader.py")
        mcp = "mcp_servers.fixture={command=" + json.dumps(sys.executable) + ",args=" + json.dumps(
            ["-I", "-B", str(reader), str(root)]) + "}"
        args = [cli, "exec", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only",
                "--disable", "shell_tool", "-c", mcp,
                "--disable", "memories", "--disable", "multi_agent", "-c", config,
                "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="medium"',
                "--json", "--model", MODEL, "-"]
        proc = subprocess.run(args, cwd=root, input=PREFIX + question, text=True,
                              encoding="utf-8", errors="replace", timeout=720, capture_output=True)
        events = [json.loads(row) for row in proc.stdout.splitlines() if row.strip()]
        if proc.returncode or not any(e["type"] == "turn.completed" for e in events):
            raise RuntimeError(proc.stderr[-400:] or proc.stdout[-400:])
        result = {"id": index, "model": MODEL, "requested": requested(events), "markers": markers, "observed": observed(events, markers), "events": events,
                  "prompt_sha256": hashlib.sha256((PREFIX + question).encode()).hexdigest()}
        with (out / (index + ".json")).open("x", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False)
        print(index, "observed", result["observed"] or "-", flush=True)


if __name__ == "__main__":
    a = options(len(PROBES))
    jobs = {f"select{i:02}": p for i, p in enumerate(PROBES, 1) if a.first <= i <= a.last}
    execute(a.output, jobs, a.workers, a.run, invoke)
