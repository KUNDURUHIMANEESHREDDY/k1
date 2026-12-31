# Presentation Evidence — Placeholder

## Status
Screenshot evidence is PENDING local verification. No browser-dependent check has been run.

## Contents
- `k1_shell_landing.png` — screenshot reference; rendering not verified
- `k1_mannequin_viewer.png` — screenshot reference; rendering not verified
- `k1_graphite_viewer.png` — screenshot reference; rendering not verified

## Why unverified
Screenshots cannot be captured or validated without a local HTTP server and a browser. Per task constraints, no HTTP server was started and no browser was launched. Therefore:
- GLB loading is NOT verified.
- Canvas rendering (non-black) is NOT verified.
- Navigation between the shell and each viewer is NOT verified.
- All browser-dependent checks are classified `NOT RUN — pending local verification`.

## Claims made
None. This shell makes no claims of verified rendering, GLB loading, or viewer navigation.

## Next step
Run a local HTTP server, open `presentation/index.html`, navigate to each viewer independently, capture screenshots, and reclassify checks only after local verification.
