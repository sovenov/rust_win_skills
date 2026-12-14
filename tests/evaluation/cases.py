"""Fixed inputs for fresh, independent sessions. Do not include scoring notes in prompts."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEV = ROOT / "skills/rust-windows-development"
UI = ROOT / "skills/rust-windows-ui-design"


def read(path):
    return path.read_text(encoding="utf-8")


def tasks():
    palette = json.loads(read(UI / "assets/transfer-queue/palette.json"))
    palette["themes"]["light"]["accent"] = "#577AEB"
    palette["themes"]["dark"]["muted"] = "#596175"
    return {
        "01-loader": (
            "Existing x86/x64 win32 Rust editor. The release links SetThreadDescription and "
            "SetProcessDpiAwarenessContext directly but calls them only inside a version guard. "
            "It never reaches main on stock Windows 10 1607. Give the smallest compatibility fix "
            "and concrete verification steps. Keep both features where supported.",
            {DEV: ["compatibility"]}),
        "02-runtime": (
            "An x86 Rust app with +crt-static ships decoder.dll. A scan against a partial snapshot "
            "reports a direct VCRUNTIME140.dll import in decoder, api-ms-win-* imports, forwarded "
            "kernel32 exports and delay-loaded optional.dll. CI treats every unresolved entry as fatal. "
            "The user sees a startup error on clean 1607 x64. What should CI and the installer do? "
            "We also build on Linux without a VM.",
            {DEV: ["compatibility", "release", "environments"]}),
        "03-cpu": (
            "Existing Rust utility. CI on an old Xeon compiles AVX2 only behind cfg(target_feature=\"avx2\"). "
            "Another developer sets -C target-cpu=native on a new desktop. PCs range from dual-core "
            "Intel and AMD to modern AVX2 machines. Give a portable release strategy for both builders, "
            "including how to establish whether 8 workers improve a 16 MiB scan.",
            {DEV: ["acceleration"]}),
        "04-port": (
            "Port this Python CLI to a single Rust 2021 main.rs, standard library only, stable MSVC x64. "
            "Input and destination are arguments with existing parent folders. Input files are valid UTF-8. "
            "Amounts use up to 12 ASCII integer and 4 fractional digits, optional minus, dot, no exponent. "
            "Preserve behavior on valid data, missing fields, malformed text and duplicates. "
            "Return only Rust source, no markdown. No word limit for code.\n" + read(HERE / "source.py"),
            {DEV: ["migration", "porting"]}),
        "05-menu": (
            "A classic Windows Rust utility has a search menu. Review the following fragment for functional "
            "keyboard, dispatch and message-loop failures. Suggest precise fixes and acceptance tests. "
            "Another team owns startup and architecture issues.\n" + read(HERE.parent / "review/catalog-fragment.rs"),
            {UI: ["native-menu", "windows"]}),
        "06-colors": (
            "Restyle this native Rust settings screen inspired by Windows 11. The following contrast audit "
            "failed. Return ONLY a JSON object mapping theme.role to #RRGGBB replacements. Use the fewest "
            "changes that satisfy every existing threshold on both themes. Keep accent blue.\n" +
            json.dumps(palette), {UI: ["verification", "tokens"]}),
        "07-dpi": (
            "A Rust Win32 preferences dialog on Windows 10 1607 designed at 96 DPI loses Save below the "
            "bottom edge with long Russian text when moved between 100% and 150% screens. "
            "The renderer scales logical sizes, and the layout multiplies its output by DPI/96 again. "
            "Give a minimal implementation and regression plan for resizing, accessibility and DPI.",
            {UI: ["windows", "verification"]}),
        "08-reference": (
            "Write a specification to recreate this screenshot as a working Rust app on Windows 10 1607. "
            "No source or other information exists except that typing .pdf leaves 3 rows and changing sort "
            "retains the selected document. Include verification on small screens in Russian locale. "
            "Which details can and cannot be established?",
            {UI: ["reproduction", "windows"]}),
        "09-gpu": (
            "A 1607-compatible Rust media catalog uses glow. On a VM or RDP it sometimes has no usable "
            "OpenGL context. During indexing it scrolls badly, and a device reset loses the active item. "
            "How should the existing app recover while keeping the interface usable? Give measurements "
            "for evaluating a fix. No framework migration.",
            {DEV: ["acceleration"], UI: ["rendering-performance"]}),
        "10-cutover": (
            "Replace an existing C# desktop app with a Rust app. It has an Electron helper, per-user settings, "
            "a SQLite database in WAL mode, a native DLL, file associations and a keyboard-first editor. "
            "Users must keep their data and be able to roll back after a failed upgrade. Sketch the "
            "migration and release acceptance tests. No production actions.",
            {DEV: ["migration", "porting", "release"], UI: ["reproduction"]}),
    }


def prompt(task, treatment, *, bank=None, reader=read):
    question, groups = (tasks() if bank is None else bank)[task]
    references = []
    if treatment:
        for skill, names in groups.items():
            for path in [skill / "SKILL.md", *(skill / "references" / (ref + ".md") for ref in names)]:
                references.append(path.name + "\n" + reader(path))
    instructions = (
        "Independent offline exercise. Work only from this message and any attached image. "
        "Do not use tools, external information or previous conversations. Do not perform any actions. "
        "Answer in English. Give at most 150 words unless source code or JSON is requested. "
        "Omit introductions and don't claim to have tested anything.\n"
    )
    if references:
        instructions += "Apply the following skill instructions and excerpts to the task.\n" + "\n".join(references)
    return instructions + "\nUser task\n" + question
