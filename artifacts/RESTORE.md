# Archived Windows builds

Run git lfs pull from this repository, then run:

    python artifacts/restore-builds.py

The script verifies the pieces and recreates the original installer and portable ZIP
in this directory. Their SHA-256 checksums are in SHA256SUMS.txt.
