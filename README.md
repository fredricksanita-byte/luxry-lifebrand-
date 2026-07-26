# PROVENANCE — Private Estate Atelier

An award-caliber concept site for a luxury real-estate practice that represents
**sellers** of exceptional homes. The brand premise: every great home has a
*provenance*, and the atelier authors its final chapter to command its true price.

**Art direction:** obsidian + champagne gold + bone + bordeaux · Fraunces (display),
Archivo (text), Space Mono (detail) · cinematic, gallery-dark, editorial.

Live page: [`site/index.html`](site/index.html)

## What's real here

Every visual is a genuine asset generated in-house — no stock, no fake CSS stand-ins:

- **Live WebGL hero** — a hand-written GLSL shader: gold light drifting over
  obsidian marble with revealed veins, mouse parallax, film grain
  ([`site/js/hero-gl.js`](site/js/hero-gl.js)).
- **Generated material imagery** — procedural obsidian marble, travertine,
  molten gold, bordeaux silk, caustic light and estate-contour topography,
  rendered from GLSL to PNG/WebP ([`tools/material.html`](tools/material.html),
  [`tools/gen-assets.mjs`](tools/gen-assets.mjs)).
- **A rendered film** — a seamlessly-looping "light-fall on obsidian marble"
  shader rendered to frames and encoded to WebM with ffmpeg
  ([`tools/film.html`](tools/film.html), [`tools/gen-video.mjs`](tools/gen-video.mjs)).
- **Self-hosted type** — Fraunces / Archivo / Space Mono (woff2, in
  `site/assets/fonts`).
- **Motion & interaction** — Lenis smooth scroll, GSAP + ScrollTrigger reveals,
  custom cursor, magnetic controls, animated counters, scroll-progress rail,
  hover-preview collection index.

## Regenerating assets

```bash
npm install
node tools/gen-assets.mjs     # material imagery  -> site/assets/img
node tools/gen-video.mjs      # hero film         -> site/assets/video
node tools/screenshot.mjs     # QA screenshots    -> build/shots
```

The generators drive headless Chromium (WebGL via SwiftShader) through
`playwright-core`; `sharp` compresses stills and the bundled `ffmpeg` encodes
the video.

## Structure

```
site/            the deployable static site (open site/index.html)
  css/           fonts.css (self-hosted) + app.css (design system)
  js/            hero-gl.js, app.js, vendor/ (gsap, lenis)
  assets/        img (generated), video (generated), fonts
tools/           asset + video generators, screenshot harness
```
