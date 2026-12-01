# Partner Scout

A Claude plugin for founders who want affiliates and partners. It finds YouTube creators
who already teach your product, or your competitors, so you can decide who to invite.

The first time you run it, Claude asks you 5 quick questions about your product. Then it
searches YouTube, scores every video on a 24-point rubric, ranks them, writes one draft
invite, and opens a review page. Nothing is ever sent.

## What you need

- Claude Code (in a terminal, or the Code tab of the Claude desktop app)
- Python 3 (already on most Macs; on Windows get it from python.org)
- A free YouTube Data API key (about 5 minutes, steps below)

## Install

In Claude Code, run these two commands:

```
/plugin marketplace add nikki955/partner-scout-plugin
/plugin install partner-scout@partner-scout
```

## Get the YouTube key

1. Open https://console.cloud.google.com/apis/library/youtube.googleapis.com and click **Enable**.
2. Open https://console.cloud.google.com/apis/credentials, click **Create credentials**, then **API key**.
3. In the folder where you will run Claude, make a file named `.env` with one line:
   `YOUTUBE_API_KEY=your-key`

One run uses about 300 to 800 of the 10,000 free units YouTube gives each day.

## Run it

Make a folder for your product, open Claude Code in it, and say:

> Run the partner scout.

Claude asks:

1. What is your product called, and what is the website?
2. What does it do, in one sentence?
3. Who are your best customers?
4. Any competitors? (Optional. People who teach them can be good partners too.)
5. Any channels to skip, and what name should the invite be signed with? (Optional.)

It saves your answers to `partner-scout.json` in that folder, so it only asks once.
Edit that file any time to change the searches. Use one folder per product.

When it is done, you get:

| File | What it is |
|---|---|
| `partner-scout-out/report.html` | The review page. Open a creator to see their scorecard, mark Invite / Maybe / Skip / Partner support, and copy the draft. |
| `partner-scout-out/ranked.csv` | The same ranking as a spreadsheet. |
| `partner-scout-out/drafts/*.md` | One draft invite, marked DRAFT, NOT SENT. |

Run it again any time. It only adds and scores videos it has not seen before.

### Try it with a preset

To skip the questions and see a real run, say:

> Run the partner scout with the Blotato preset.

Presets live in `skills/partner-scout/presets/`. Add your own JSON file there to make one.

## The rubric

| | Weight | 3 points means |
|---|---|---|
| Product fit | ×3 | Shows your product working, step by step (a competitor tutorial scores 2) |
| Teaches something reproducible | ×2 | A full tutorial or template someone could copy |
| Audience fit | ×2 | The viewers are your best customers |
| Recency | ×1 | Published in the last 30 days |

Max 24. Follower count only breaks ties. Creators who already have a referral link to your
website (`?ref=`, `?via=`, `?aff=`, `?fpr=`, also behind short links) are flagged as
existing affiliates and routed to partner support instead of an invite. Channels on your
skip list are never invite targets.

## Boundaries

- Public YouTube data only. Emails and phone numbers are removed before anything is saved.
- Nothing is sent, posted or messaged. A human approves every invite.
- Drafts make no money promises. Add your offer by hand after you approve the text.
- The API key is read from `.env` and never printed.
- Claude scores from each video's title and description, not by watching it. The scorecard
  says what the score is based on, so a reviewer can check it.
