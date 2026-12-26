# Blood Seal — the spell

**Status:** Cast

## Purpose

The spell produces a structured verification receipt that a third party can check. The receipt is a hash chain over evidence entries. A third party with the same entries recomputes the same chain and compares the two values.

## Why this spell exists

Work in this court produces evidence: hashes of transactions, hashes of files, hashes of records. A list of hashes on its own proves little. A reader cannot tell if an entry was changed, dropped, or reordered after the fact. A seal binds the entries together in order. Any change to the set or to the order breaks the chain, and the break shows at verify time.

## The law of this spell

Seal never signs. Seal never submits. The spell holds no keys.

A seal is a digest, not a signature. A seal proves the entries stand as they stood at sealing. A seal does not authenticate who sealed them. Any party with the entries can compute the same seal, and that fact is the point: the receipt checks the evidence, never the identity of the sealer. A reader who needs identity needs a signature spell, and this spell is not one.

## Stance

- **Stance:** Jailed.
- **Declared capabilities:** `std.sys.Stdio` and `std.sys.Env` for the argument read only.
- **Enforced restriction:** the Blood compiler enforces the capability jail. The spell declares no Fs or Net service, and `main` provides none, so the compiled binary cannot read files or open a socket. The spell reads no environment variable. The Env service carries the argument vector, and nothing else in this spell touches it. No other mechanism restricts this spell, and none is claimed.

## Independence

This spell needs no xrpl package surface. Its algorithm is its own. The package declares no dependency at all. Other Jailed spells in this court declare the xrpl dependency for uniformity. Seal does not, and the difference is deliberate: a receipt checker that needs no ledger code at all is easier to audit, easier to port, and harder to break by drift in a package it never uses.

## Protocol

The spell takes its work from the command line. The spell prints its answer to standard output.

To seal a set of entries:

```
blood_seal seal <label=hexhash> [<label=hexhash> ...]
```

The spell prints two lines and exits 0:

```
SEAL version=1 count=<n>
SEAL chain=<64 hex> entries=<comma-joined labels in order>
```

To check a set of entries against a chain:

```
blood_seal verify <chain-hex> <label=hexhash> [...]
```

The spell prints one line:

- `SEAL verdict=intact` and exit 0 when the recomputed chain matches the given chain.
- `SEAL verdict=broken` and exit 1 when the recomputed chain differs.

## Formats

An evidence entry is a pair `label=hexhash`.

- The label is a bare token. The label holds letters, digits, dash, and underscore, and nothing else. The label holds at least one character.
- The hexhash is an even-length hex string of 4 to 128 hex characters. The hexhash names 2 to 64 bytes. Both hex letter cases stand accepted at input. The chain output always renders in lowercase.
- A run takes 1 to 64 entries.

## The chain

The chain is a byte computation. The steps are exact, and a reimplementation must follow them byte for byte.

1. The start value is SHA-512Half of the ASCII text `SEAL`. SHA-512Half is the first 32 bytes of SHA-512. The start value is 32 bytes.
2. For each entry in order, build one byte string: the current chain bytes, then the label bytes in UTF-8, then the single byte 0x3D, then the hash bytes decoded from hex.
3. The new chain is SHA-512Half of that byte string.
4. After the last entry, render the chain as 64 lowercase hex characters.

Order matters. A changed entry breaks the chain. A dropped entry breaks the chain. A reordered entry breaks the chain. An added entry breaks the chain. A duplicated entry breaks the chain.

## Errors

Every error prints one line to standard output and exits 2.

- `SEAL_ERROR no_entries` — zero entries given.
- `SEAL_ERROR too_many` — more than 64 entries given.
- `SEAL_ERROR entry_shape entry=<n>` — entry n is malformed, counted from 1 in the order given. The first malformed entry names the error.
- `SEAL_ERROR chain_shape` — the chain hex given to `verify` is not 64 hex characters.
- `SEAL_ERROR usage` — no verb given, or a verb this spell does not know.

The count checks run before the entry checks. The chain shape check in `verify` runs before the entry checks.

## Limits

A run takes at most 64 entries. Each hash holds at most 64 bytes. The spell holds its work in memory. The spell imposes no time limit of its own.

## Failure modes

- A malformed entry is a refusal, not a crash. The refusal names the entry position and nothing else.
- A broken verdict is an answer, not an error. The exit code 1 carries it, and the line states it plainly.
- The spell does no network lookup and no ledger read. The entries come from the caller. The truth of an entry is the caller's claim. The seal binds the entries to each other, and the seal says nothing about the world the entries describe.

## Verification

Three test levels are the court's standard.

- Level 1 is an independent cross-check. `seal.py` implements the same chain from the written spec in this chapter alone. The Python side was written from the spec text, not by porting the Blood source. Corpora of 1, 2, 3, 8, and 64 entries with fixed hashes run through both implementations. The chain values agree byte for byte on every corpus. A Python-side verify of each Blood-sealed chain returns intact.
- Level 2 is adversarial. Eight named attacks run against a sealed corpus, each with a stated expected verdict. Reorder, drop, change, and duplicate each earn `broken`. The count and shape attacks each earn the stated refusal.
- Level 3 is qualification. This chapter does not claim it. No qualification run has taken place.

## Communion battery

This spell speaks to COM-11 (execution evidence) as support: a seal is the evidence shape a run leaves behind, and this spell is the court's checker for that shape. This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
