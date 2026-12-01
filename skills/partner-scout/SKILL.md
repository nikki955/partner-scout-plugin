---
name: partner-scout
description: Find YouTube creators who could become affiliates or partners for any product. On first run it asks the founder a few questions about the product, then searches YouTube, scores every video with the partner rubric, ranks them, and drafts one invite for a human to review. Use when someone asks to run the partner scout, find affiliates, partners, creators or influencers to recruit, or who is teaching their product or their competitors.
---

# Partner Scout

Find public YouTube videos from the last 90 days that teach a product, or its competitors.
Score each one with RUBRIC.md, rank them, draft one invite, and open a review page.
Nothing is ever sent.

All scripts are in this skill's folder: `scripts/scout.py`. Run them with `python3`
(on Windows use `python`). Run them from the user's current folder. The product profile
(`partner-scout.json`) and the output (`partner-scout-out/`) live there.

## Boundaries (always)

- Public YouTube data only.
- Never send, post, email or message anyone. Every invite is a draft for a human.
- Never print, echo or write the API key. Never put it in a command line.
- Emails and phone numbers are stripped by the script. Do not add them back.
- No money promises in drafts: no prices, commission, payment or guarantees. The founder
  adds their offer by hand after they approve the draft.

## Steps

Tell the user one short line at the start of each step.

### 0. Set up the product profile (first run only)

Run `python3 <skill>/scripts/scout.py profile`.

- `PROFILE_OK`: a profile is already here. Show the user the summary it prints in 3 lines
  and go to step 1. If they want changes, edit `partner-scout.json` and run `profile` again.
- `NO_PROFILE`: ask the setup questions below.

If the user names a preset (for example "use the Blotato preset"), run
`scout.py profile --preset <name>` instead of asking. The error message lists the presets.

Ask these in one message. Keep it short and friendly:

> Before I search, 5 quick questions about your product:
> 1. What is it called, and what is the website?
> 2. What does it do, in one sentence?
> 3. Who are your best customers? (Partners should have this audience.)
> 4. Any competitors? (Optional. People who teach them can be good partners too.)
> 5. Any YouTube channels to skip, like your own or current partners? And what name should
>    the invite be signed with? (Both optional.)

If the user already gave some answers in their request, ask only for what is missing.
Product name and best customers are required. Everything else can be blank.

Then write `partner-scout.json` in the current folder:

```json
{
  "product": "Acme",
  "website": "https://acme.com",
  "what_it_does": "one sentence",
  "best_customers": "who it is for",
  "competitors": ["Rival One", "Rival Two"],
  "queries": ["Acme tutorial", "Acme review", "Rival One tutorial"],
  "exclude_channels": ["Acme", "Founder Name"],
  "program_name": "Acme partner program",
  "sender_name": "[YOUR NAME]"
}
```

Writing the searches (`queries`), 3 to 8 total. Each search uses about 100 of the 10,000
free daily YouTube units.
- Always: `<product> tutorial`, `<product> review`.
- Add 1 or 2 more about how the product is used, from what it does
  (for example `<product> workflow`, `<product> for <best customers>`).
- For each competitor, up to 3: `<competitor> tutorial`.
- If the product name is a common word, add the category to its searches
  (for example `Notion templates`, not just `Notion`).

The script fills in the rest:
- `must_mention` defaults to the product plus competitors. Videos that mention none of them
  are dropped. Set it to `[]` to keep everything.
- `affiliate_domains` defaults to the website's domain. Videos whose description has a
  referral link to it (`?ref=`, `?via=`, `?aff=`, `?fpr=` and similar, also behind short links)
  are flagged as existing affiliates. Add the product's own short-link domain to
  `short_link_domains` if it has one.
- `sender_name` defaults to `[YOUR NAME]`.

Run `scout.py profile` again until it prints `PROFILE_OK`. Show the summary in 3 lines,
say they can change it any time, and go on.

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

`fetch` runs the profile's searches, drops videos that mention none of the `must_mention`
words, skips videos seen on earlier runs, and flags existing affiliates and skipped
channels. Report the counts it prints. If the user asks for another search, add
`--query "their words"` (repeatable), or add it to `queries` in the profile to keep it.

### 3. Score

Read `partner-scout.json`, `partner-scout-out/candidates.json` and `RUBRIC.md`. For every
candidate that is not yet in `partner-scout-out/scores.json`, score `product_fit`,
`reproducible` and `audience_fit` from the title and description, against this product and
its best customers. Write one plain sentence of evidence per score, quoting what the
description shows. Add a short `note` for anything a reviewer should know (language,
sponsored, teaches a competitor, thin description). Keep earlier scores. Write the file as:

```json
[
  {"video_id": "abc123def45",
   "scores": {"product_fit": 3, "reproducible": 2, "audience_fit": 3},
   "reasons": {"product_fit": "...", "reproducible": "...", "audience_fit": "..."},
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
  sending" line (approve the text, find a public contact route, language, add your offer).
- Then `---` and the message: cite the video by its exact title, name one specific thing
  they did well (from the reasons), say in one line what the product does, invite a short
  conversation about the `program_name`, and sign off with `sender_name` and the product
  name. Under 150 words. Warm and plain.
- If the pick teaches a competitor, do not knock the competitor. Say their audience
  looks like a good fit and invite them to try the product.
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

Running the steps again skips setup, and only adds and scores new videos. Earlier scores
stay. To change the product or searches, edit `partner-scout.json`. To start fresh,
delete the `partner-scout-out` folder. Use a separate folder for each product.
