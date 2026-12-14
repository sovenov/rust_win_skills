"""Reference importer using only standard Python. Test with disposable files."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from pathlib import Path
import sys


def run(src, dst):
    rows = {}
    for number, line in enumerate(src.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            name, amount = line.split("\t")
            name = name.strip()
            if not name:
                raise ValueError
            value = Decimal(amount).quantize(Decimal(".01"), rounding=ROUND_HALF_EVEN)
            if not value.is_finite():
                raise ValueError
            rows[name] = value
        except (ValueError, InvalidOperation):
            print(f"line {number}", file=sys.stderr)
            return 2
    dst.write_bytes("".join(f"{k}\t{v:.2f}\r\n" for k, v in rows.items()).encode("utf8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(run(Path(sys.argv[1]), Path(sys.argv[2])))
