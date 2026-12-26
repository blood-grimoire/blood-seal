#!/usr/bin/env python3
"""Blood Seal — independent Python cross-check.

This is a second, separate implementation of the Seal chain rules,
written from the written spec alone (see SPELL.md) — not a port of
the Blood source. The court's standard: both implementations run
over the same corpora and must agree byte for byte, or the spell
does not count as verified.

The chain, from the spec text: the start value is SHA-512Half of
the ASCII text "SEAL". SHA-512Half is the first 32 bytes of
SHA-512. For each entry in order, the chain becomes SHA-512Half of
the chain bytes, then the label bytes in UTF-8, then the single
byte 0x3D ("="), then the hash bytes decoded from hex. The final
chain renders as 64 lowercase hex characters.

Level 1 — agreement. Corpora of 1, 2, 3, 8, and 64 entries with
fixed hashes. The Blood chain and the Python chain must agree byte
for byte on every corpus. A Python-side verify of each
Blood-sealed chain must return intact.

Level 2 — adversarial. Eight named attacks on a sealed corpus,
each with a stated expected verdict: reorder two entries, drop
one entry, change one hex digit in one entry, duplicate an entry,
65 entries, an entry with odd-length hex, a label with a space,
and an empty entry list. The first four must earn verdict=broken.
The last four must earn a refusal with exit 2.

Level 3 — qualification. Not claimed. See SPELL.md.

Usage:
    python3 seal.py seal <label=hexhash> [...]     # Python seal alone
    python3 seal.py verify <chain> <label=hexhash> [...]
    python3 seal.py check                          # both levels, full run
"""

import hashlib
import string
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BINARY = HERE / "blood_seal"

TX1 = "EBEB9BD78C3AD57A2B6A114AC1508637F3476A7F1FD027AC21FCD329E7594763"
TX2 = "718C5F1309E210CFDE5A7D606657A9E8CCA8E34568E577039650DC2A1641D291"

LABEL_CHARS = set(string.ascii_letters + string.digits + "-_")
HEX_CHARS = set(string.hexdigits)


def parse_entry(text):
    """Returns (label, hash_bytes) or None when the entry is malformed."""
    if text.count("=") != 1:
        return None
    label, hexpart = text.split("=")
    if not label or any(c not in LABEL_CHARS for c in label):
        return None
    if not (4 <= len(hexpart) <= 128) or len(hexpart) % 2 != 0:
        return None
    if any(c not in HEX_CHARS for c in hexpart):
        return None
    return label, bytes.fromhex(hexpart)


def half(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()[:32]


def compute_chain(entries) -> bytes:
    chain = half(b"SEAL")
    for text in entries:
        parsed = parse_entry(text)
        if parsed is None:
            raise ValueError(f"malformed entry: {text!r}")
        label, digest = parsed
        chain = half(chain + label.encode("utf-8") + b"=" + digest)
    return chain


def seal_output(entries) -> tuple[bytes, int]:
    if len(entries) == 0:
        return b"SEAL_ERROR no_entries\n", 2
    if len(entries) > 64:
        return b"SEAL_ERROR too_many\n", 2
    for i, text in enumerate(entries):
        if parse_entry(text) is None:
            return f"SEAL_ERROR entry_shape entry={i + 1}\n".encode(), 2
    chain = compute_chain(entries).hex()
    labels = ",".join(parse_entry(t)[0] for t in entries)
    out = f"SEAL version=1 count={len(entries)}\nSEAL chain={chain} entries={labels}\n"
    return out.encode(), 0


def verify_output(chain_hex, entries) -> tuple[bytes, int]:
    if len(entries) == 0:
        return b"SEAL_ERROR no_entries\n", 2
    if len(entries) > 64:
        return b"SEAL_ERROR too_many\n", 2
    if len(chain_hex) != 64 or any(c not in HEX_CHARS for c in chain_hex):
        return b"SEAL_ERROR chain_shape\n", 2
    for i, text in enumerate(entries):
        if parse_entry(text) is None:
            return f"SEAL_ERROR entry_shape entry={i + 1}\n".encode(), 2
    same = compute_chain(entries) == bytes.fromhex(chain_hex)
    if same:
        return b"SEAL verdict=intact\n", 0
    return b"SEAL verdict=broken\n", 1


def run_blood(args) -> tuple[bytes, int]:
    proc = subprocess.run([str(BINARY)] + args, capture_output=True)
    return proc.stdout, proc.returncode


def build_corpora():
    """Fixed corpora of 1, 2, 3, 8, and 64 entries."""
    pool = [
        ("tx1", TX1),
        ("tx2", TX2),
        ("small", "abcd"),
        ("b-2", "0123"),
        ("alpha", "00ff" * 16),
        ("beta_9", "deadbeef"),
        ("gamma", "11" * 32),
        ("delta", "cafe" * 8),
    ]
    corpora = []
    for n in (1, 2, 3, 8):
        corpora.append([f"{label}={h}" for label, h in pool[:n]])
    big = []
    for i in range(64):
        big.append(f"e{i + 1}={i + 1:064x}")
    corpora.append(big)
    return corpora


def level1() -> tuple[int, int, list]:
    corpora = build_corpora()
    agreed = 0
    failures = []
    for entries in corpora:
        blood_out, blood_code = run_blood(["seal"] + entries)
        my_out, my_code = seal_output(entries)
        if blood_out != my_out or blood_code != my_code:
            failures.append((len(entries), "seal stdout or exit differs"))
            continue
        # Python-side verify of the Blood-sealed chain must return intact.
        chain = blood_out.decode().splitlines()[1].split("chain=")[1].split(" ")[0]
        v_out, v_code = verify_output(chain, entries)
        if v_out != b"SEAL verdict=intact\n" or v_code != 0:
            failures.append((len(entries), "python verify of blood chain not intact"))
            continue
        # The Blood verify of its own chain must also return intact.
        b_out, b_code = run_blood(["verify", chain] + entries)
        if b_out != b"SEAL verdict=intact\n" or b_code != 0:
            failures.append((len(entries), "blood verify of blood chain not intact"))
            continue
        agreed += 1
    return agreed, len(corpora), failures


def level2() -> tuple[int, int, list]:
    base = [f"{label}={h}" for label, h in
            [("tx1", TX1), ("tx2", TX2), ("small", "abcd")]]
    chain = compute_chain(base).hex()

    changed = list(base)
    # Change the first hex digit of the second entry's hash.
    label, h = changed[1].split("=")
    first = "0" if h[0] != "0" else "1"
    changed[1] = f"{label}={first}{h[1:]}"

    cases = [
        # (name, args, expected stdout, expected exit)
        ("reorder two entries",
         ["verify", chain, base[1], base[0], base[2]],
         b"SEAL verdict=broken\n", 1),
        ("drop one entry",
         ["verify", chain, base[0], base[2]],
         b"SEAL verdict=broken\n", 1),
        ("change one hex digit in one entry",
         ["verify", chain] + changed,
         b"SEAL verdict=broken\n", 1),
        ("duplicate an entry",
         ["verify", chain, base[0], base[0], base[2]],
         b"SEAL verdict=broken\n", 1),
        ("65 entries refused",
         ["seal"] + [f"e{i + 1}={i + 1:064x}" for i in range(65)],
         b"SEAL_ERROR too_many\n", 2),
        ("entry with odd-length hex refused",
         ["seal", "a=abc"],
         b"SEAL_ERROR entry_shape entry=1\n", 2),
        ("label with a space refused",
         ["seal", "bad label=abcd"],
         b"SEAL_ERROR entry_shape entry=1\n", 2),
        ("empty entry list refused",
         ["seal"],
         b"SEAL_ERROR no_entries\n", 2),
    ]
    passed = 0
    failures = []
    for name, args, want_out, want_code in cases:
        blood_out, blood_code = run_blood(args)
        # The Python side must hold the same expectation on seal and
        # verify shapes it can judge itself.
        if args[0] == "seal":
            my_out, my_code = seal_output(args[1:])
        else:
            my_out, my_code = verify_output(args[1], args[2:])
        ok = (blood_out == want_out and blood_code == want_code
              and my_out == want_out and my_code == want_code)
        if ok:
            passed += 1
        else:
            failures.append(
                (name, blood_out, blood_code, my_out, my_code))
    return passed, len(cases), failures


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "seal":
        out, code = seal_output(sys.argv[2:])
        sys.stdout.buffer.write(out)
        return code
    if len(sys.argv) >= 3 and sys.argv[1] == "verify":
        out, code = verify_output(sys.argv[2], sys.argv[3:])
        sys.stdout.buffer.write(out)
        return code
    if len(sys.argv) >= 2 and sys.argv[1] == "check":
        agreed, total, failures = level1()
        for n, why in failures:
            print(f"LEVEL1 FAIL corpus_size={n}: {why}")
        print(f"LEVEL1 {agreed}/{total} corpora agreed byte for byte")
        passed, total2, failures2 = level2()
        for name, b_out, b_code, m_out, m_code in failures2:
            print(f"LEVEL2 FAIL {name}: blood=({b_out!r}, {b_code}) "
                  f"python=({m_out!r}, {m_code})")
        print(f"LEVEL2 {passed}/{total2} adversarial cases passed")
        if failures or failures2:
            print("DISAGREE")
            return 1
        print("AGREE")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
