import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "0.1.0"
KINDS = {"document", "audio", "image"}
IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def find_file(root, path):
    if not isinstance(path, str) or not path.isprintable() or "\\" in path or ":" in path:
        return False
    parts = path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            return False
    return current.is_file()


def validate(manifest):
    root = manifest.parent.resolve()
    with manifest.open("rb") as file:
        raw = file.read(262145)
    if len(raw) > 262144:
        raise ValueError("manifest exceeds 256 KiB")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise ValueError("invalid UTF-8 JSON or duplicate key") from None
    if not isinstance(data, dict) or data.keys() != {"title", "evidence"}:
        raise ValueError("expected title and evidence")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("invalid title")
    evidence = data["evidence"]
    if not isinstance(evidence, list) or not 1 <= len(evidence) <= 1000:
        raise ValueError("expected 1 to 1000 evidence entries")
    errors = []
    seen = set()
    for idx, entry in enumerate(evidence, 1):
        if not isinstance(entry, dict) or not {"id", "kind", "file"} <= entry.keys():
            errors.append(f"entry {idx}: expected id, kind, and file")
            continue
        identifier = entry["id"]
        if not isinstance(identifier, str) or not IDENTIFIER.fullmatch(identifier):
            errors.append(f"entry {idx}: invalid evidence ID")
            continue
        if identifier in seen:
            errors.append(f"{identifier}: duplicate ID")
        seen.add(identifier)
        kind = entry["kind"]
        if not isinstance(kind, str) or kind not in KINDS:
            errors.append(f"{identifier}: unknown evidence kind")
            continue
        if entry.keys() - ({"id", "kind", "file", "transcript"} if kind == "audio"
                           else {"id", "kind", "file"}):
            errors.append(f"{identifier}: unknown field")
        if not find_file(root, entry["file"]):
            errors.append(f"{identifier}: missing or invalid evidence file")
        if kind == "audio":
            transcript = entry.get("transcript")
            if (not isinstance(transcript, str) or not transcript.lower().endswith((".txt", ".md"))
                    or not find_file(root, transcript)):
                errors.append(f"{identifier}: audio needs a local .txt or .md transcript")
    return len(evidence), errors


def main(argv=None):
    parser = argparse.ArgumentParser(prog="casepack", description="Check local investigation evidence files.")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    try:
        count, errors = validate(args.manifest)
    except OSError:
        print("casepack: cannot read manifest or evidence paths", file=sys.stderr)
        return 2
    except ValueError as error:
        print(f"casepack: {error}", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"{count} evidence entries ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
