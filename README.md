<p align="center"><img src="assets/logo.png" alt="Blood Seal" width="280"></p>

# Blood Seal

**Status:** ✅ CAST — built and verified 2026-12-25
**Stance:** Jailed — **Capabilities:** `std.sys.Stdio` plus `std.sys.Env` for the argument read only. The compiler proves this spell cannot read files or touch a network. The spell holds no keys and contains no signing code path.
**Writing:** Ledger (the third writing). Seal speaks to COM-11 (execution evidence) as support: a seal is the evidence shape a run leaves behind, and this spell is the court's checker for that shape. No COM gate is marked passed by this chapter. The battery stands 0/12.

A structured verification receipt that a third party can check. A seal is a hash chain over evidence entries: each entry is a `label=hexhash` pair, and the chain folds the entries together in order with SHA-512Half. Order matters. Any changed, dropped, reordered, or added entry breaks the chain, and a third party with the same entries recomputes the same chain and sees the break — or the match.

A seal is a digest, not a signature. A seal proves the entries stand as they stood at sealing. A seal does not authenticate who sealed them. This spell never signs, never submits, and holds no key material.

This spell needs no xrpl package surface. Its algorithm is its own, and the package declares no dependency at all. Other Jailed spells in this court declare the xrpl dependency for uniformity. Seal does not, and the difference is deliberate: a receipt checker that needs no ledger code at all.

## Protocol

```
$ blood_seal seal tx1=EBEB9BD78C3AD57A2B6A114AC1508637F3476A7F1FD027AC21FCD329E7594763 tx2=718C5F1309E210CFDE5A7D606657A9E8CCA8E34568E577039650DC2A1641D291
SEAL version=1 count=2
SEAL chain=c41934294110caf963941527190ec82ac82fdd26c791ec5511cd65147029308e entries=tx1,tx2

$ blood_seal verify c41934294110caf963941527190ec82ac82fdd26c791ec5511cd65147029308e tx1=EBEB9BD78C3AD57A2B6A114AC1508637F3476A7F1FD027AC21FCD329E7594763 tx2=718C5F1309E210CFDE5A7D606657A9E8CCA8E34568E577039650DC2A1641D291
SEAL verdict=intact        # exit 0 — a mismatch prints SEAL verdict=broken, exit 1
```

The two transaction hashes in the example are the blood-xrpl capstone hashes from the court's record. The entry grammar, the chain steps, the error lines, and the limits are specified in [SPELL.md](SPELL.md). A run takes 1 to 64 entries. A malformed entry earns `SEAL_ERROR entry_shape entry=<n>` at exit 2.

## Caller

`seal.py` is an independent Python implementation of the same written spec, plus the test driver:

- `python3 seal.py seal <label=hexhash> [...]` — the Python seal alone
- `python3 seal.py verify <chain-hex> <label=hexhash> [...]` — the Python verify alone
- `python3 seal.py check` — runs Level 1 and Level 2 below through both implementations and prints the counts

The Python side was written from the spec text in SPELL.md, not by porting the Blood source. The two implementations share no code. Agreement between them is evidence about the spec, not about one codebase read twice.

## Receipts (2026-12-25)

- `blood check` ok · `blood lint` 0 findings · `blood test` **7/7**
- Binary: `blood_seal`, 205,776 bytes, native ELF
- Level 1 cross-check: **AGREE, 5/5 corpora** — corpora of 1, 2, 3, 8, and 64 entries with fixed hashes, chain values byte for byte on every corpus, and a Python-side verify of each Blood-sealed chain returns intact
- Level 2 adversarial: **PASS, 8/8** — reorder two entries → broken · drop one entry → broken · change one hex digit in one entry → broken · duplicate an entry → broken · 65 entries → refused · entry with odd-length hex → refused · label with a space → refused · empty entry list → refused
- Level 3 qualification: **not claimed** — no qualification run has taken place, and this chapter says so

## The law

Blood is early pre-alpha: no backward compatibility before 1.0, an ownership checker with known gaps, unaudited cryptography/TLS. Everything in this org is **laboratory work** — no keys, no payments, no production. Claims are only what the receipts show.

*Agents bound by Blood.*
