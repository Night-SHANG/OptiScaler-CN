#!/usr/bin/env python3
"""Check the archive users receive, not just the pre-build JSON files."""
import argparse
import configparser
import hashlib
import struct
import zipfile
from pathlib import Path

from loclib import LOC, load_json


def verify_archive(archive, translations):
    with zipfile.ZipFile(archive) as z:
        if bad := z.testzip():
            raise ValueError(f"Package failed CRC: {bad}")
        for name in ("OptiScaler.ini", "OptiScalerCN.ini", "OptiScaler.dll"):
            if z.namelist().count(name) != 1:
                raise ValueError(f"Missing or ambiguous root entry: {name}")
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_string(z.read("OptiScalerCN.ini").decode("utf-8-sig"))
        if cfg.get("Localization", "Language", fallback="") != "zh-CN":
            raise ValueError("Package does not default to Chinese")
        dll = z.read("OptiScaler.dll")

    if len(dll) < 64 or dll[:2] != b"MZ":
        raise ValueError("Invalid Windows image")
    offset, = struct.unpack_from("<I", dll, 60)
    if dll[offset:offset + 6] != b"PE\0\0\x64\x86":
        raise ValueError("Expected x64 PE image")
    # The generated dictionary is an array of NUL-terminated UTF-8 strings.
    # Check every active ID and value in the final DLL, not other packed DLLs.
    if not translations:
        raise ValueError("Empty translation table")
    for key, value in translations.items():
        if not value or any(s.encode('utf-8') + b'\0' not in dll for s in (key,value)):
            raise ValueError(f"Missing embedded translation for {key}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", type=Path, required=True)
    ap.add_argument("--channel", choices=("master","stable"), required=True)
    args = ap.parse_args()
    info = load_json(args.dist / "build-metadata.json")
    catalog = load_json(LOC / args.channel / "catalog.json")
    if not info["upstream_commit"] or info["upstream_commit"] != catalog["upstream_commit"]:
        raise ValueError("Artifact and menu catalog target different upstream commits")
    package, = args.dist.glob("*.zip")
    if info["package"] != package.name:
        raise ValueError("Package name does not match build metadata")
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    if digest != info["sha256"]:
        raise ValueError("Package SHA-256 mismatch")
    zh = load_json(LOC / "zh-CN.json")["entries"]
    expected = {k: zh[k]["text"] for k,e in catalog["entries"].items() if not e.get("obsolete")}
    verify_archive(package, expected)
    print(f"{args.channel}: verified zh-CN default and {len(expected)} embedded keys/values in x64 DLL; sha256={digest}")


if __name__ == "__main__":
    main()
