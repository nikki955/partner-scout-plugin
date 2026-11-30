---
name: partner-scout
description: Find people who already use and teach Blotato on YouTube, score them with the partner rubric, rank them, and draft one partner invite for a human to review. Use when someone asks to run the partner scout, find Blotato partners, creators, or affiliates to recruit, or who is teaching Blotato.
---

# Partner Scout

Find public YouTube videos from the last 90 days that teach Blotato. Score each one with
RUBRIC.md, rank them, draft one invite, and open a review page. Nothing is ever sent.

All scripts are in this skill's folder: `scripts/scout.py`. Run them with `python3`
(on Windows use `python`). Run them from the user's current folder. Output goes to
`partner-scout-out/` there.

## Boundaries (always)

- Public YouTube data only.
- Never send, post, email or message anyone. Every invite is a draft for a human.
- Never print, echo or write the API key. Never put it in a command line.
- Emails and phone numbers are stripped by the script. Do not add them back.
- No money promises in drafts: no prices, commission, payment or guarantees.

## Steps

Tell the user one short line at the start of each step.

### 1. Check the key

Run `python3 <skill>/scripts/scout.py fetch`. If it stops with `NO_KEY`, tell the user:

> Partner Scout needs a free YouTube Data API key (about 5 minutes).
> 1. Go to https://console.cloud.google.com/apis/library/youtube.googleapis.com and click Enable.
> 2. Go to https://console.cloud.google.com/apis/credentials, click Create credentials, then API key.
> 3. In this folder, make a file named `.env` with one line: `YOUTUBE_API_KEY=your-key`
> Then tell me "done".

Do not ask them to paste the key into chat. If they paste it anyway, write it into `.env`
for them, do not repeat it back, and continue.

### 2. Fetch

`fetch` runs three Blotato searches, drops videos that never mention Blotato, skips videos
seen on earlier runs, and flags existing affiliates. Report the counts it prints.
If the user asks for another search, add `--query "their words"` (repeatable).

### 3. Score

Read `partner-scout-out/candidates.json` and `RUBRIC.md`. For every candidate that is not
yet in `partner-scout-out/scores.json`, score `genuine_use`, `reproducible` and
`audience_fit` from the title and description. Write one plain sentence of evidence per
score, quoting what the description shows. Add a short `note` for anything a reviewer
should know (language, sponsored, thin description). Keep earlier scores. Write the file as:

```json
[
  {"video_id": "abc123def45",
   "scores": {"genuine_use": 3, "reproducible": 2, "audience_fit": 3},
   "reasons": {"genuine_use": "...", "reproducible": "...", "audience_fit": "..."},
   "note": ""}
]
```

With more than 30 new candidates, score them in batches of 15 and save after each batch.

### 4. Rank

Run `scout.py rank`. It adds recency, totals and ranks, writes `ranked.csv` and
`ranked.json`, and prints `INVITE_PICK`. If it prints `NOT_SCORED` or `BAD_SCORES`,
fix `scores.json` and run it again.

### 5. Draft one invite

For the `INVITE_PICK` video only, write `partner-scout-out/drafts/<channel-slug>.md`:

- First line exactly: `STATUS: DRAFT, NOT SENT`
- Then: To (channel name), Video (its full YouTube URL), Rank, and a "Human check before
  sending" line (approve the text, find a public contact route, language).
- Then `---` and the message: cite the video by its exact title, name one specific thing
  they did well (from the reasons), invite a short conversation about the Blotato partner
  program, and sign off with `[YOUR NAME]` and `Blotato`. Under 150 words. Warm and plain.
- If the video is not in English, keep the message in English and say in the human check
  line that it may need translating.

If there is no pick, skip this step and say why.

### 6. Check and report

Run `scout.py check`. Fix anything it lists, then run it again until it prints `CHECK_OK`.
Then run `scout.py report` and open the file it prints (`REPORT:`) in the browser
(`start` on Windows, `open` on macOS, `xdg-open` on Linux).

### 7. Wrap up

Tell the user, in a few lines:
- how many videos were found, scored, and flagged as existing affiliates
- the top 3 with their totals
- who the invite pick is and why, in one sentence
- where `report.html`, `ranked.csv` and the draft are
- that nothing was sent

## Run again later

Running the steps again only adds and scores new videos. Earlier scores and decisions stay.
To start fresh, delete the `partner-scout-out` folder.
