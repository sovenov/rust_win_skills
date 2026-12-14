"""Inspect the actual linked demonstration EXEs, including manifest resource #1."""

from pathlib import Path
import sys
from xml.etree import ElementTree

import pefile


def check(path, *, console=False):
    with pefile.PE(str(path)) as pe:
        if pe.OPTIONAL_HEADER.Subsystem != (3 if console else 2):
            raise ValueError(f"Wrong Windows subsystem in {path}")
        manifests = [
            lang.data.struct
            for kind in pe.DIRECTORY_ENTRY_RESOURCE.entries if kind.id == 24
            for item in kind.directory.entries if item.id == 1
            for lang in item.directory.entries
        ]
        if not manifests:
            raise ValueError(f"Missing manifest in {path}")
        for resource in manifests:
            xml = ElementTree.fromstring(pe.get_data(resource.OffsetToData, resource.Size))
            if console:
                level = xml.find(".//{*}requestedExecutionLevel")
                if level is None or level.get("level") != "asInvoker" or level.get("uiAccess") != "false":
                    raise ValueError(f"Unexpected execution level in {path}")
                continue
            supported = xml.find(".//{urn:schemas-microsoft-com:compatibility.v1}supportedOS")
            if supported is None or supported.get("Id", "").lower() != "{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}":
                raise ValueError(f"Missing Windows 10/11 compatibility declaration in {path}")
            dpi = xml.findtext(".//{*}dpiAwareness", "").replace(" ", "")
            if dpi != "PerMonitorV2,PerMonitor":
                raise ValueError(f"Wrong DPI manifest in {path}")
            dependencies = xml.findall(".//{*}dependentAssembly/{*}assemblyIdentity")
            if not any(d.get("name") == "Microsoft.Windows.Common-Controls" and
                       d.get("version") == "6.0.0.0" for d in dependencies):
                raise ValueError(f"Missing Common Controls 6 dependency in {path}")

        # Guard against a specific regression. This is not an OS compatibility proof.
        for module in pe.DIRECTORY_ENTRY_IMPORT:
            if any(entry.name == b"SetProcessDpiAwarenessContext" for entry in module.imports):
                raise ValueError(f"Direct 1703 dependency in {path}")
        if not console:
            print(f"{path.name} GUI subsystem, embedded DPI and controls manifest verified")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Supply one or more built demonstration EXEs")
    for arg in sys.argv[1:]:
        check(Path(arg))
