"""Clean, redact, deduplicate and split code-mixed Indic text (stdlib only)."""
import argparse, hashlib, json, random, re, unicodedata
from collections import Counter
from pathlib import Path

INVISIBLE = re.compile("[\u200b\ufeff\u00ad]")  # keeps ZWJ/ZWNJ, which Kannada and Hindi use
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
SCRIPTS = {"kannada": re.compile("[\u0c80-\u0cff]"), "devanagari": re.compile("[\u0900-\u097f]"), "latin": re.compile("[A-Za-z]")}

def clean(text):
    text = INVISIBLE.sub("", unicodedata.normalize("NFC", text))
    text = PHONE.sub("<PHONE>", EMAIL.sub("<EMAIL>", text))
    return " ".join(text.split())

def script_label(text):
    body = re.sub(r"<EMAIL>|<PHONE>", "", text)
    found = [n for n, p in SCRIPTS.items() if p.search(body)]
    return "+".join(found) or "other"

def shingles(text, n=4):
    t = re.sub(r"[\s.,!?।]+", " ", text.lower()).strip()
    return {t[i:i + n] for i in range(max(1, len(t) - n + 1))}

_rng = random.Random(42)
P = (1 << 61) - 1
PERMS = [(_rng.randrange(1, P), _rng.randrange(P)) for _ in range(64)]

def minhash(items):
    hs = [int.from_bytes(hashlib.sha1(s.encode()).digest()[:8], "big") for s in items]
    return [min((a * h + b) % P for h in hs) for a, b in PERMS]

def dedupe(records, threshold=0.8):
    kept, seen, buckets = [], set(), {}
    stats = Counter()
    for r in records:
        digest = hashlib.sha256(r["text"].lower().encode()).hexdigest()
        if digest in seen:
            stats["exact_duplicates"] += 1
            continue
        seen.add(digest)
        sh = shingles(r["text"])
        sig = minhash(sh)
        keys = [(b, tuple(sig[b:b + 4])) for b in range(0, 64, 4)]
        cands = {i for k in keys for i in buckets.get(k, [])}
        if any(len(sh & kept[i][1]) / len(sh | kept[i][1]) >= threshold for i in cands):
            stats["near_duplicates"] += 1
            continue
        for k in keys:
            buckets.setdefault(k, []).append(len(kept))
        kept.append((r, sh))
    return [r for r, _ in kept], stats

def write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw/sample.jsonl")
    ap.add_argument("--out", default="output")
    ap.add_argument("--min-chars", type=int, default=8)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = [json.loads(line) for line in open(args.input, encoding="utf-8") if line.strip()]
    rows = [{"id": r["id"], "text": clean(r["text"])} for r in raw]
    long_enough = [r for r in rows if len(r["text"]) >= args.min_chars]
    unique, stats = dedupe(long_enough)
    for r in unique:
        r["script"] = script_label(r["text"])
    # split after dedup, by content hash, so the split is deterministic
    is_eval = lambda r: int(hashlib.sha256(r["text"].encode()).hexdigest(), 16) % 5 == 0
    train = [r for r in unique if not is_eval(r)]
    held = [r for r in unique if is_eval(r)]
    leaked = {r["text"].lower() for r in train} & {r["text"].lower() for r in held}
    assert not leaked, "train/eval leakage"
    manifest = {
        "input_rows": len(raw), "too_short": len(rows) - len(long_enough),
        "exact_duplicates": stats["exact_duplicates"], "near_duplicates": stats["near_duplicates"],
        "train_rows": len(train), "eval_rows": len(held),
        "scripts": dict(Counter(r["script"] for r in unique)),
        "sha256": {"train": write(out / "train.jsonl", train), "eval": write(out / "eval.jsonl", held)},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
