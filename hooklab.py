#!/usr/bin/env python3
import argparse
import csv
import re
import sys

CONCRETE_WORDS = {
    "lighthouse", "keeper", "keepers", "search", "party", "video", "videos",
    "sailor", "sailors", "retention", "views", "solar", "panel", "panels", "morning",
    "pages", "page", "premiere", "editor", "camera", "phone", "money",
    "house", "car", "dog", "cat", "book", "school", "city", "village",
    "river", "mountain", "island", "ship", "train", "doctor", "teacher",
    "student", "farmer", "chef", "pilot", "bridge", "market", "garden",
    "kitchen", "office", "studio", "algorithm", "thumbnail", "script",
    "audience", "subscribers", "revenue", "budget", "recipe", "workout",
    "diet", "sleep", "coffee", "tea", "rice", "bread", "computer", "laptop",
}
TIME_PLACE_WORDS = {
    "night", "morning", "evening", "midnight", "noon", "dawn", "dusk",
    "today", "tonight", "yesterday", "tomorrow", "day", "days", "week",
    "weeks", "month", "months", "year", "years", "hour", "hours",
    "minute", "minutes", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday", "january", "february", "march",
    "april", "may", "june", "july", "august", "september", "october",
    "november", "december", "winter", "summer", "spring", "autumn",
    "karachi", "pakistan", "lahore", "islamabad", "london", "paris",
    "tokyo", "india", "america", "england", "scotland", "ireland",
}
OPEN_LOOP_PHRASES = [
    "what happened", "found this", "nobody told", "real reason",
    "no one told", "what happened next",
]
OPEN_LOOP_WORDS = {
    "why", "how", "nobody", "secret", "mistake", "mistakes", "vanished",
    "disappeared", "hidden", "unknown", "actually", "really",
}
CONTRAST_WORDS = {"not", "never", "stop", "no", "don't", "dont", "won't", "wont", "isn't", "isnt", "can't", "cant"}
QUESTION_STARTERS = {
    "why", "how", "what", "when", "where", "who", "which", "is", "are",
    "do", "does", "did", "can", "could", "would", "should", "will",
}
POWER_WORDS = {
    "proven", "hidden", "truth", "warning", "free", "new", "ultimate",
    "essential", "powerful", "simple", "easy", "fast", "faster", "best",
    "real", "complete", "master", "expert", "guaranteed", "instant",
    "secret", "secrets", "effective", "smart",
}
CLICHES = [
    "you won't believe", "you wont believe", "gone wrong", "shocking",
    "mind blowing", "mind-blowing", "you need to see", "will shock you",
    "blow your mind", "game changer", "game-changer",
]


def words_of(text):
    return re.findall(r"[A-Za-z']+", text)


def score_specificity(text, lower, tokens):
    score, notes = 0, []
    if re.search(r"\d", text):
        score += 10
        notes.append("digit")
    hits = []
    cap_ratio = sum(1 for t in tokens if t[0].isupper()) / max(1, len(tokens))
    title_case = cap_ratio > 0.5
    for pos, tok in enumerate(tokens):
        low = tok.lower()
        singular = low[:-1] if low.endswith("s") and len(low) > 3 else low
        is_concrete = low in CONCRETE_WORDS or singular in CONCRETE_WORDS
        is_proper = pos > 0 and not title_case and tok[0].isupper() and low not in ("i",)
        if (is_concrete or is_proper) and low not in [h.lower() for h in hits]:
            hits.append(tok)
    if hits:
        pts = min(10, 5 * len(hits))
        score += pts
        notes.append("concrete/proper: " + ", ".join(hits[:2]))
    if any(t.lower() in TIME_PLACE_WORDS for t in tokens) or re.search(r"\b\d{4}\b", text) or re.search(r"\bin\s+[A-Z][a-z]+", text):
        score += 5
        notes.append("time/place marker")
    return min(25, score), notes


def score_curiosity(text, lower, tokens):
    score, notes = 0, []
    lows = [t.lower() for t in tokens]
    if text.strip().endswith("?") or (lows and lows[0] in QUESTION_STARTERS and len(lows) > 1):
        if text.strip().endswith("?"):
            score += 10
            notes.append("question form")
        elif lows[0] in ("why", "how", "what"):
            score += 10
            notes.append("question form")
    hits = []
    for phrase in OPEN_LOOP_PHRASES:
        if phrase in lower:
            hits.append(phrase)
    for w in lows:
        if w in OPEN_LOOP_WORDS and w not in hits:
            hits.append(w)
    if hits:
        pts = min(10, 5 * len(hits))
        score += pts
        notes.append("open loop: " + ", ".join(hits[:2]))
    if any(w in CONTRAST_WORDS for w in lows):
        score += 5
        notes.append("contrast/negation")
    return min(25, score), notes


def score_length(text, kind):
    n = len(text.strip())
    lo, hi = (40, 90) if kind == "hook" else (30, 60)
    if lo <= n <= hi:
        return 15, [f"{n} chars in ideal {lo}-{hi}"]
    if n < lo:
        return int(15 * n / lo), [f"{n} chars, under ideal {lo}-{hi}"]
    over = n - hi
    return max(0, 15 - (over + 4) // 5), [f"{n} chars, over ideal {lo}-{hi}"]


def score_power(lower, tokens):
    hits = []
    for t in tokens:
        low = t.lower()
        if low in POWER_WORDS and low not in hits:
            hits.append(low)
    if not hits:
        return 0, []
    return min(15, 5 * len(hits)), ["power: " + ", ".join(hits[:3])]


def score_clarity(text, lower):
    score, notes = 20, []
    caps = [w for w in words_of(text) if len(w) >= 2 and w.isupper()]
    if len(caps) > 1:
        pen = 3 * (len(caps) - 1)
        score -= pen
        notes.append(f"ALL-CAPS x{len(caps)} -{pen}")
    if re.search(r"[!?]{2,}", text):
        score -= 5
        notes.append("excessive punctuation -5")
    elif text.count("!") + text.count("?") > 2:
        score -= 5
        notes.append("excessive punctuation -5")
    for cliche in CLICHES:
        if cliche in lower:
            score -= 5
            notes.append(f"cliche '{cliche}' -5")
    if not notes:
        notes.append("plain readable structure")
    return max(0, min(20, score)), notes


def score_text(text, kind):
    lower = text.lower()
    tokens = words_of(text)
    spec, spec_notes = score_specificity(text, lower, tokens)
    cur, cur_notes = score_curiosity(text, lower, tokens)
    length, len_notes = score_length(text, kind)
    power, power_notes = score_power(lower, tokens)
    clarity, clarity_notes = score_clarity(text, lower)
    factors = [
        ("specificity", spec, 25, spec_notes),
        ("curiosity gap", cur, 25, cur_notes),
        ("length fit", length, 15, len_notes),
        ("power words", power, 15, power_notes),
        ("clarity", clarity, 20, clarity_notes),
    ]
    total = spec + cur + length + power + clarity
    best = max(factors, key=lambda f: (f[1], f[1] / f[2] if f[2] else 0))
    if best[3]:
        reason = f"{best[0]} {best[1]}/{best[2]}: " + "; ".join(best[3])
    else:
        reason = f"{best[0]} {best[1]}/{best[2]}"
    penalty = next((f for f in factors if f[0] == "clarity" and any("-" in n for n in f[3])), None)
    if penalty and clarity < 15:
        reason += " | penalized: " + "; ".join(penalty[3])
    return {
        "score": total, "specificity": spec, "curiosity_gap": cur,
        "length_fit": length, "power_words": power, "clarity": clarity,
        "top_reason": reason,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hooklab", description="Offline batch scorer for titles and hooks.")
    parser.add_argument("input", help="Input CSV with a 'text' column and optional 'kind' column")
    parser.add_argument("--out", help="Write ranked results with per-factor scores to this CSV")
    args = parser.parse_args(argv)
    try:
        with open(args.input, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames or "text" not in reader.fieldnames:
                print("error: input CSV must have a 'text' column", file=sys.stderr)
                return 2
            rows = list(reader)
    except OSError as exc:
        print(f"error: cannot read {args.input}: {exc}", file=sys.stderr)
        return 2
    scored = []
    for idx, row in enumerate(rows):
        text = (row.get("text") or "").strip()
        if not text:
            continue
        kind = (row.get("kind") or "title").strip().lower()
        if kind not in ("title", "hook"):
            kind = "title"
        result = score_text(text, kind)
        scored.append({"order": idx, "text": text, "kind": kind, **result})
    scored.sort(key=lambda r: (-r["score"], r["order"]))
    print(f"{'Rank':<6}{'Score':<7}{'Kind':<7}Text — Top reason")
    for i, r in enumerate(scored, 1):
        print(f"{i:<6}{r['score']:<7}{r['kind']:<7}{r['text']} — {r['top_reason']}")
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["rank", "score", "text", "kind", "specificity", "curiosity_gap", "length_fit", "power_words", "clarity", "top_reason"])
            for i, r in enumerate(scored, 1):
                writer.writerow([i, r["score"], r["text"], r["kind"], r["specificity"], r["curiosity_gap"], r["length_fit"], r["power_words"], r["clarity"], r["top_reason"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
