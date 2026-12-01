# Partner Scout rubric (0 to 3 each)

Claude scores the first three from the video's title and description, against the product
and best customers in `partner-scout.json`. The script scores recency from the publish date.

1. Product fit (x3)
   3 = shows the product working, step by step
   2 = uses the product on screen as part of a bigger build,
       or teaches a direct competitor step by step
   1 = mentions the product or a competitor in passing
   0 = only a link, or not about the product or its category

2. Teaches something reproducible (x2)
   3 = a full tutorial or template someone could copy
   2 = clear steps with gaps
   1 = a demo with no steps
   0 = opinion or promo only

3. Audience fit (x2)
   3 = the viewers are the product's best customers
   2 = close to them (same job, different size or niche)
   1 = a broad audience with some overlap
   0 = no clear fit

4. Recency (x1, scored by the script)
   3 = last 30 days   2 = 31 to 60   1 = 61 to 90   0 = older

Max total = 24. The invite pick must score product fit 2 or more.

## Signals to look for in a description

- Chapter timestamps that name the product's steps ("connect Acme", "add the API key")
  point to product fit 3.
- A shared template, workflow file, prompt pack or repo points to reproducible 3.
- Tools, jobs or industries named next to the product show who the audience is.
  Compare them with the best customers.
- A description that is mostly links, hashtags or a coupon points to product fit 0 or 1.
- Teaching a competitor is a good sign, not a bad one: that creator already has the
  audience. Say so in the note.

## Flags, not scores

- EXISTING_AFFILIATE: the description already has a referral link to the product's website
  (the script checks, also behind short links). These go to partner support, not an invite.
- DO_NOT_INVITE: the channel is in `exclude_channels` (the founder's own team or current
  partners). Never an invite target.

Follower count is a tiebreaker only. Product fit beats reach.
When the description is too thin to judge, score low and say so in the reason. Do not guess up.
