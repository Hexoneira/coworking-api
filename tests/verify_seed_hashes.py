#!/usr/bin/env python
"""Verify that all 8 user hashes in poblar_coworking.sql verify against password123."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from passlib.context import CryptContext

legacy_bcrypt = CryptContext(schemes=["bcrypt"], deprecated="auto")

SEED_FILE = Path(__file__).parent.parent / "db" / "reference" / "avance_2" / "poblar_coworking.sql"
PASSWORD = "password123"

def extract_hashes():
    content = SEED_FILE.read_text(encoding="utf-8")
    # Find INSERT INTO "Usuario" and extract the 8 hashes
    match = re.search(r'INSERT INTO "Usuario"[^;]+;', content, re.DOTALL)
    if not match:
        raise ValueError("No INSERT INTO Usuario found")
    
    insert_sql = match.group(0)
    # Extract hashes: $2b$12$...
    hashes = re.findall(r'\$2b\$12\$[A-Za-z0-9./]{53}', insert_sql)
    return hashes

def main():
    hashes = extract_hashes()
    if len(hashes) != 8:
        print(f"FAIL: Expected 8 hashes, found {len(hashes)}")
        return 1
    
    print(f"Found {len(hashes)} hashes in seed file")
    all_ok = True
    for i, h in enumerate(hashes, 1):
        ok = legacy_bcrypt.verify("password123", h)
        status = "OK" if ok else "FAIL"
        print(f"  U{i:03d}: {status} - {h[:30]}...")
        if not ok:
            all_ok = False
    
    if all_ok:
        print("\n[OK] All 8 hashes verify against 'password123'")
        return 0
    else:
        print("\n[FAIL] Some hashes failed verification")
        return 1

if __name__ == "__main__":
    sys.exit(main())