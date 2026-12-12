"""Verify a signed release APK and stage its download manifest in an operator-owned directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def prepare(apk: Path, directory: Path, sdk_tools: Path, publisher: str):
    publisher = publisher.lower().replace(":", "")
    if not re.fullmatch("[0-9a-f]{64}", publisher):
        raise ValueError("Supply the trusted release certificate SHA-256.")
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as stage:
        candidate = Path(stage) / "candidate.apk"
        shutil.copyfile(apk, candidate)
        signer = sdk_tools / ("apksigner.bat" if os.name == "nt" else "apksigner")
        certs = subprocess.check_output([str(signer), "verify", "--print-certs", str(candidate)], text=True)
        fingerprints = re.findall(r"^Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]+)$", certs, re.M)
        if [item.lower() for item in fingerprints] != [publisher] or "CN=Android Debug" in certs:
            raise ValueError("APK publisher differs from the release signing certificate.")
        aapt = sdk_tools / ("aapt.exe" if os.name == "nt" else "aapt")
        metadata = subprocess.check_output([str(aapt), "dump", "badging", str(candidate)], text=True, encoding="utf-8")
        version = re.search(r"^package: name='ai\.traceback\.android' versionCode='\d+' versionName='(\d+\.\d+\.\d+)'", metadata, re.M)
        if not version or "application-debuggable" in metadata:
            raise ValueError("Expected a non-debuggable TraceBack release.")
        with candidate.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        record = {"version": version[1], "sha256": digest, "size": candidate.stat().st_size}
        manifest = Path(stage) / "current.json"
        manifest.write_text(json.dumps(record) + "\n", encoding="utf-8")
        candidate.replace(directory / (digest + ".apk"))
        manifest.replace(directory / "current.json")
        print(json.dumps(record))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--build-tools", type=Path, required=True)
    parser.add_argument("--certificate-sha256", required=True)
    args = parser.parse_args()
    prepare(args.apk, args.directory, args.build_tools, args.certificate_sha256)
