# DreamWorks — local illustration production

- Original four approved images are locked.
- 46 scene plans: [render-plan.json](render-plan.json).
- Initial portrait and all subsequent images are LOCAL REVIEW CANDIDATES, not auto-approved.
- Apple Silicon MLX, FLUX.2 Klein 4B Q8 via MFLUX. Source: [model card](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B).
- Raw character references and raw text evidence are held outside the public clone.

## Start or resume drawing (only when the existing job is stopped)

```bash
cd ~/dreamworks-coloring-studio
caffeinate -i .venv/bin/python project/love-story/production/render_candidates.py --studio "$PWD"
```

The script verifies existing outputs and does not overwrite approved images. To redo a candidate, move the existing PNG to a local review archive and use `--only 002`, for example. The current prompt explicitly prioritizes large enclosed colorable regions, thick contours, no hatching or gray fills, and generous gaps for rhinestones.

## Approve and automatically publish one or more reviewed drawings

```bash
cd ~/dreamworks-coloring-studio
.venv/bin/python project/love-story/production/approve_and_publish.py 002
```

The above command is an explicit author approval. It adds only the named candidate to the current two-column gallery (full-size click + story link), chapter, index, print HTML and manifest; then commits and pushes to the correct GitHub repository. Multiple IDs can be passed after review. Requires a clean local clone and your existing GitHub credentials. It refuses to overwrite approved images.
