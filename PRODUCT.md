# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML/CSS, no build step, in `public/` of this repo (johnhof/popa), served
by Firebase Hosting project `popa-40225`. John deploys himself;
agents produce files only and never deploy.

## Users

People who type or are handed johnhofrichter.com: friends, family, clients and
contacts who want to see John's work and how to reach him.

## Product Purpose

A minimalist personal portfolio for John Hofrichter as a maker. The first
section is a woodworking gallery; other pages (other work, about) will be added
later, so the nav must take new sections without redesign. The Hofrichter
family crest is incorporated as his mark.

## Brand Commitments

- The "HOF" wordmark stays (carried over from the 2018 site).
- The Hofrichter family crest is the centrepiece: black-and-white line art of a
  crowned griffin crest over a barred helm with mantling, and a shield with a
  zig-zag bend and a crowned griffin rampant. Source:
  `tools/crest/crest-source.jpg` (937×1321, from John's Google Photos). Always
  use the whole crest; the shield-only crop was retired at John's request.

## Product Principles

- The work leads; the interface recedes. The chosen landing descends from
  minimalist designer and artist portfolios (Lotta Nieminen's split), in the
  2018 site's palette: off-white #f4f3ef, yellow #ffe451 (set in OKLCH in
  public/assets/site.css so it can be tuned), charcoal #393a36.
- The crest is family heritage, used as a quiet mark, never as decoration.
- Keep it trivially hostable: a folder of static files.

## Evidence on Hand

- Profiles: LinkedIn (https://linkedin.com/in/johnhofrichter), GitHub
  (https://github.com/johnhof) and Instagram
  (https://www.instagram.com/john.hofrichter/), and email
  (john.hofrichter@gmail.com). Projects besides Woodworking have not been supplied; keep them as marked [slots], never
  invented.
- John's own photos, mirrored from shared Google Photos albums listed in
  `albums.json`: landscapes in `public/assets/photos/heroes/` (profiles half)
  and woodworking in `public/assets/photos/projects/` (projects half). A weekly
  GitHub job syncs them; see `public/assets/photos/CREDITS.md`.
- Never present stock or invented pieces as his work.

## History

- 2026-12-05: three ornamental directions (calling card, grant of arms, wax
  seal) were built and rejected by John as "all bad". Avoid heraldic costume.
- 2026-12-10: John chose the split landing (charcoal and yellow halves, the
  crest and HOF splitting colours across the seam, profiles and projects
  revealed with a photo on hover or tap). It is now `public/index.html`;
  the other explorations were removed.
