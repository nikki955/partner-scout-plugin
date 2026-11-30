# Partner Scout rubric (0 to 3 each)

Claude scores the first three from the video's title and description.
The script scores recency from the publish date.

1. Genuine use (x3)
   3 = shows a working Blotato workflow step by step
   2 = uses Blotato on screen as part of a bigger build
   1 = mentions Blotato in passing
   0 = only a link, or not about Blotato

2. Teaches something reproducible (x2)
   3 = a full tutorial or template someone could copy
   2 = clear steps with gaps
   1 = a demo with no steps
   0 = opinion or promo only

3. Audience fit (x2)
   3 = operators, small businesses, agencies, automation builders
   2 = general creators
   1 = broad entertainment audience
   0 = no clear fit

4. Recency (x1, scored by the script)
   3 = last 30 days   2 = 31 to 60   1 = 61 to 90   0 = older

Max total = 24.

## Signals to look for in a description

- Chapter timestamps that name Blotato steps ("connect Blotato", "add API key") point to genuine use 3.
- A shared template, workflow JSON, prompt pack or repo points to reproducible 3.
- Tools named next to Blotato (n8n, Make, Zapier, Claude, MCP, Airtable) point to an automation-builder audience.
- A description that is mostly links, hashtags or a coupon points to genuine use 0 or 1.

## Flags, not scores

- EXISTING_AFFILIATE: the description already has a Blotato referral link (the script checks, also behind short links).
  These go to partner support, not to an invite.
- DO_NOT_INVITE: the channel is in config.json (Blotato's own team). Never an invite target.

Follower count is a tiebreaker only. Genuine use beats reach.
When the description is too thin to judge, score low and say so in the reason. Do not guess up.
