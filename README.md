# hooklab

Offline, zero-dependency CLI that batch-scores a whole CSV of candidate video titles and hooks with a transparent, published rubric — and ranks them.

## The problem

Titles and hooks are usually written blind. You draft ten variants, pick one by gut feel, and only learn weeks later — from retention graphs — whether it worked. The online graders that do exist (ViralFaceless, VIDIO, bluekona and similar) are AI-based, score one line at a time, and never show their working: you get a number you cannot question, reproduce, or learn from.

## How hooklab is better

- **Batch, not one-at-a-time** — score every draft in a CSV in a single run and get a ranked table.
- **Transparent rubric** — every point comes from the published rules below. No model, no vibes: you can hand-check any score.
- **Offline and zero-dependency** — pure Python 3 standard library. No API key, no network, no account.
- **Deterministic** — same input, same scores, every time. Ties keep the original CSV order.
- **Per-factor breakdown** — the optional CSV output shows exactly which factor helped or hurt each line, including the penalties.

## Usage

```bash
python3 hooklab.py hooks.csv [--out ranked.csv]
```

Input CSV columns:

| Column | Required | Notes |
|---|---|---|
| `text` | yes | The candidate title or hook. |
| `kind` | no | `title` or `hook` (default `title`). Kind changes the ideal length band. |

Output: a ranked table on stdout (rank, score, kind, text, top reason). With `--out`, also a CSV with per-factor scores: `rank, score, text, kind, specificity, curiosity_gap, length_fit, power_words, clarity, top_reason`.

## The rubric (100 points)

This table is the scoring code, stated in words. If they ever disagree, the README is wrong and gets fixed — not the other way round.

| Factor | Points | How points are earned / lost |
|---|---|---|
| **Specificity** | 25 | Contains a digit: **+10**. Each distinct named entity / proper noun (counted in sentence-case text) or concrete noun from the built-in list (e.g. *lighthouse, keeper, video, retention, solar, panel, morning, sailor, doctor*): **+5, up to +10**. A time/place marker (e.g. *night, morning, midnight, days, years*, a 4-digit year, or a named place such as *Karachi*): **+5**. |
| **Curiosity gap** | 25 | Question form (ends with `?`, or opens with *why / how / what*): **+10**. Each distinct open-loop marker (*why, how, what happened, nobody, nobody told, real reason, secret, mistake, vanished, disappeared, found this, hidden, …*): **+5, up to +10**. A contrast/negation word (*not, never, stop, no, don't, won't, can't, isn't*): **+5**. |
| **Length fit** | 15 | Titles: **30–60 chars** ideal. Hooks: **40–90 chars** ideal. Inside the band: **15**. Under the band: scaled down proportionally (`15 × length ÷ band minimum`, rounded down). Over the band: **−1 per 5 chars** over the maximum, to a floor of 0. |
| **Power words** | 15 | Each distinct power word from the built-in list (*proven, hidden, truth, warning, free, new, ultimate, essential, powerful, simple, easy, fast, faster, best, real, complete, master, expert, guaranteed, instant, secret, effective, smart*): **+5, up to +15**. |
| **Clarity** | 20 | Starts at **20** for a plain, readable structure. ALL-CAPS words beyond the first: **−3 each**. Excessive punctuation (`!!` / `??` runs, or more than two `!`/`?` in total): **−5**. Each clickbait cliché from the penalty list (*you won't believe, gone wrong, shocking, mind blowing / mind-blowing, you need to see, will shock you, blow your mind, game changer / game-changer*): **−5**. Floored at 0. |

## Example run

`examples/hooks.csv` ships with 9 mixed rows — a weak greeting hook, a strong specific hook, a cliché clickbait title, a plain descriptive title, a question title, a numbers title, and more:

```bash
$ python3 hooklab.py examples/hooks.csv --out ranked.csv
Rank  Score  Kind   Text — Top reason
1     70     hook   In 1900, three lighthouse keepers vanished in one night — the search party found this — specificity 25/25: digit; concrete/proper: lighthouse, keepers; time/place marker
2     70     title  How to Edit Videos Faster in Premiere Pro — clarity 20/20: plain readable structure
3     65     title  Why Do Some Videos Get No Views? — clarity 20/20: plain readable structure
4     65     hook   Stop posting at midnight — nobody told you the real reason your views dropped — clarity 20/20: plain readable structure
5     65     title  The Hidden Truth About Solar Panels in Pakistan — clarity 20/20: plain readable structure
6     60     title  I Tried Morning Pages for 30 Days in Karachi — specificity 25/25: digit; concrete/proper: Morning, Pages; time/place marker
7     55     title  7 Mistakes That Kill Your Retention — clarity 20/20: plain readable structure
8     47     title  You Won't Believe the Proven Secret of 3 Sailors — SHOCKING Gone Wrong!!! — specificity 15/25: digit; concrete/proper: Sailors | penalized: excessive punctuation -5; cliche 'you won't believe' -5; cliche 'gone wrong' -5; cliche 'shocking' -5
9     40     hook   Welcome back to the channel, today we will talk about stuff — clarity 20/20: plain readable structure
```

Read the ranking the way the rubric explains it: the lighthouse hook wins on perfect specificity (a year, concrete nouns, a time marker) plus an open loop; the greeting hook finishes last because it is specific about nothing and opens no loop; the cliché title still earns specificity, curiosity and power points, but its clarity score is wiped out by three cliché penalties and excessive punctuation, dropping it below the plain descriptive title.

## Requirements

Python 3.8+, standard library only. Nothing to install.

## Keywords

youtube title, video hook, title analyzer, hook scorer, retention, cli tool
