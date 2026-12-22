import argparse, csv, json, sys
from pathlib import Path
from .metrics import analyze_bytes

def main():
    parser = argparse.ArgumentParser(description="Analyze one or more local images.")
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--format", choices=["json","csv"], default="json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = []
    failed = False
    for path in args.images:
        try:
            if path.stat().st_size > 20*1024*1024:
                raise ValueError("File exceeds the 20 MiB limit.")
            rows.append({"filename":path.name, **analyze_bytes(path.read_bytes()).to_dict()})
        except (OSError,ValueError) as error:
            failed = True
            print(f"{path}: {error}", file=sys.stderr)
    if not rows:
        return 1
    output = args.output.open("w",encoding="utf-8",newline="") if args.output else sys.stdout
    try:
        if args.format == "json": print(json.dumps(rows,ensure_ascii=False,indent=2),file=output)
        else:
            writer = csv.DictWriter(output,fieldnames=list(rows[0]))
            writer.writeheader()
            def safe_cell(v):
                if isinstance(v,str) and v.startswith(("=", "+", "-", "@", "\t", "\r")):
                    return "'"+v
                return v
            writer.writerows({k:safe_cell(v) for k,v in {**r,"warnings":"; ".join(r["warnings"])}.items()} for r in rows)
    finally:
        if args.output: output.close()
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
