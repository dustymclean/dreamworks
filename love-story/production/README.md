# Local production workflow

The public GitHub book contains only author-approved illustration assets. This script creates candidate PNGs outside the Git repository on the author's Mac. It never replaces the four supplied originals or publishes results.

## Studio
- Apple Silicon M5 with 24GB unified memory.
- Local engine: MFLUX with MLX; FLUX.2 Klein 4B Q8 (Apache 2.0 weights). FLUX 3 Image Klein is a newer option only after its model license is accepted and eligibility confirmed.
- Local project clone: ~/dreamworks-coloring-studio/project
- Private references: ~/dreamworks-coloring-studio/private-references
- Candidate PNGs: ~/dreamworks-coloring-studio/review-candidates
- Status logs: ~/dreamworks-coloring-studio/logs

The first portrait based on the real photos is drawn before the 46-page batch. All output is a candidate, not a claim of quality or approval. Review human likeness, mascot identity, scene accuracy, coloring line quality, anatomy and composition. Approve each individually.

After at least 12–20 consistent and approved scene illustrations, consider training a small LoRA with the base model in a separate training directory. Before that, conditioning on approved images is faster and respects them more faithfully; this is not weight training.

## Run the batch
```bash
cd ~/dreamworks-coloring-studio
caffeinate -i .venv/bin/python project/love-story/production/render_candidates.py --studio "$PWD"
```

To render one chapter: append `--only 002`. An existing, verified output is skipped. To regenerate a specific candidate, move it to a private review archive first. If memory pressure occurs, try 6-bit quantization and smaller resolution as needed.
