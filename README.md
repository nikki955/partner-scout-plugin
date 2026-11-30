# Partner Scout

A Claude plugin that finds people who already use and teach Blotato on YouTube, so a human can
decide who to invite into the partner program.

You ask Claude to run it. Claude searches YouTube, scores every video on a 24-point rubric,
ranks them, writes one draft invite, and opens a review page. Nothing is ever sent.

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

One run uses about 300 of the 10,000 free units YouTube gives each day.

## Run it

Open Claude Code in that folder and say:

> Run the partner scout.

Claude will tell you what it is doing at each step. When it is done, you get:

| File | What it is |
|---|---|
| `partner-scout-out/report.html` | The review page. Open a creator to see their scorecard, mark Invite / Maybe / Skip / Partner support, and copy the draft. |
| `partner-scout-out/ranked.csv` | The same ranking as a spreadsheet. |
| `partner-scout-out/drafts/*.md` | One draft invite, marked DRAFT, NOT SENT. |

Run it again any time. It only adds and scores videos it has not seen before.

## The rubric

| | Weight | 3 points means |
|---|---|---|
| Genuine use | ×3 | Shows a working Blotato workflow step by step |
| Teaches something reproducible | ×2 | A full tutorial or template someone could copy |
| Audience fit | ×2 | Operators, small businesses, agencies, automation builders |
| Recency | ×1 | Published in the last 30 days |

Max 24. Follower count only breaks ties. Creators who already have a Blotato referral link are
flagged as existing affiliates and routed to partner support instead of an invite. Blotato's own
channels are never invite targets (`skills/partner-scout/config.json`).

## Boundaries

- Public YouTube data only. Emails and phone numbers are removed before anything is saved.
- Nothing is sent, posted or messaged. A human approves every invite.
- Drafts make no money promises.
- The API key is read from `.env` and never printed.
- Claude scores from each video's title and description, not by watching it. The scorecard
  says what the score is based on, so a reviewer can check it.
