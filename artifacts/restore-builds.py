"""Restore the BetaMask installer and portable ZIP from the archive parts."""
import argparse
import hashlib
import json
from pathlib import Path

artifacts = Path(__file__).resolve().parent
pieces = artifacts / "archive-parts"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--verify", action="store_true", help="Check the archive without writing files.")
options = parser.parse_args()

for entry in json.loads((pieces / "manifest.json").read_text(encoding="utf-8")):
    digest = hashlib.sha256()
    chunks = []
    for part in entry["parts"]:
        data = (pieces / part["file"]).read_bytes()
        if len(data) != part["bytes"] or hashlib.sha256(data).hexdigest() != part["sha256"]:
            raise SystemExit(f"Invalid archive piece: {part['file']}. Run git lfs pull and try again.")
        digest.update(data)
        if not options.verify:
            chunks.append(data)
    if digest.hexdigest() != entry["sha256"]:
        raise SystemExit(f"Checksum mismatch: {entry['file']}")
    if not options.verify:
        with (artifacts / entry["file"]).open("xb") as output:
            for chunk in chunks:
                output.write(chunk)
    print(f"Verified {entry['file']}: {digest.hexdigest()}")
