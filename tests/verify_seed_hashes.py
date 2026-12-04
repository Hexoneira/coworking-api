#!/usr/bin/env python
"""Static guardian: verify Usuario INSERT uses pgcrypto crypt() and no literal bcrypt hashes."""
import re
import sys
from pathlib import Path

SEED_FILE = Path(__file__).parent.parent / "db" / "reference" / "avance_2" / "poblar_coworking.sql"

def extract_usuario_insert():
    content = SEED_FILE.read_text(encoding="utf-8")
    match = re.search(r'INSERT INTO "Usuario"[^;]+;', content, re.DOTALL)
    if not match:
        raise ValueError("No INSERT INTO Usuario found")
    return match.group(0)

def main():
    insert_sql = extract_usuario_insert()

    bcrypt_hashes = re.findall(r'\$2[aby]\$12\$[A-Za-z0-9./]{53}', insert_sql)
    if bcrypt_hashes:
        print(f"FAIL: Found {len(bcrypt_hashes)} literal bcrypt hash(es) in Usuario INSERT")
        for h in bcrypt_hashes:
            print(f"  {h[:60]}...")
        return 1

    crypt_calls = re.findall(r"crypt\('password123',\s*gen_salt\('bf',\s*12\)\)", insert_sql)
    if len(crypt_calls) != 8:
        print(f"FAIL: Expected 8 crypt('password123', gen_salt('bf', 12)) calls, found {len(crypt_calls)}")
        return 1

    print("[OK] Usuario INSERT uses pgcrypto: 8 crypt('password123', gen_salt('bf', 12)) calls, no literal bcrypt hashes")
    return 0

if __name__ == "__main__":
    sys.exit(main())