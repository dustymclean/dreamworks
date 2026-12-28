#!/usr/bin/env python3
"""Generate local, NON-public review candidates with the Mac's MLX GPU.
No approved files are overwritten. The model is loaded once for all 46 pages.
"""
import argparse, json, pathlib, sys, time, traceback
from PIL import Image
from mflux.models.common.config import ModelConfig
from mflux.models.flux2.variants import Flux2KleinEdit

ap=argparse.ArgumentParser()
ap.add_argument("--studio", type=pathlib.Path, required=True)
ap.add_argument("--only", nargs="*", default=None, help="Optional chapter numbers")
ap.add_argument("--quantize", type=int, default=8, choices=[4,6,8])
ap.add_argument("--width", type=int, default=960)
ap.add_argument("--height", type=int, default=1248)
ap.add_argument("--steps", type=int, default=4)
ap.add_argument("--seed-offset",type=int, default=7919)
ap.add_argument("--resume-all-after-review",action="store_true",help="Enable the entire batch only after validated sample review.")
args=ap.parse_args()
if not args.only and not args.resume_all_after_review:
    ap.error("Specify --only for a scene validation run; use --resume-all-after-review only after visual review.")
studio=args.studio.expanduser().resolve()
project=studio/"project"/"love-story"
out=studio/"review-candidates"
out.mkdir(exist_ok=True)
pr=studio/"private-references"
plan=json.loads((project/"production"/"render-plan.json").read_text())
approved=[c for c in plan["chapters"] if c["status"]=="approved-user-supplied"]
assert len(approved)==4 # original locked artwork only
portrait=out/"00-dusty-and-hunter-floral-portrait.png"
if not portrait.is_file():
    raise SystemExit("Portrait must render first; no batch launched.")
with Image.open(portrait) as im: im.verify()
locked={p["number"]:project/"drawings"/(p["slug"]+".webp") for p in approved}
assert all(p.is_file() for p in locked.values())
common=("New original portrait adult coloring-book page. Smooth substantial black outlines on white only, with spacious closed shapes for coloring and rhinestones. "
"Broad petals, leaves, garment panels, simple backgrounds and few hair sections. No grayscale, shading, hatching, tiny textures, captions, or watermark. "
"Preserve the DreamWorks signature magnolia arch: large magnolias top corners and bottom center, curved leafy sides, a few four-point sparkles. "
"Create a new composition depicting the specific chapter action, with clearly readable poses and separate characters. ")
mascot=("The first reference is Pixie's face identity: adult elf woman, short bob with side-swept bangs, pointed ears with hoop earrings, friendly expressive eyes, collared blouse. "
"The second reference is Sleepy's face and leafy bud identity: a single whole scalloped botanical bud creature, not a human with a plant head, no human torso, no hair, no ears, no shirt or trousers; thin cartoon arms and legs, white gloves, relaxed half-lidded eyes and toothy grin, lace-up sneakers. "
"Use these close-up references only for identity, not pose or composition. Keep Pixie and Sleepy entirely distinct. ")
human=("Human couple, real-photo likeness: very tall bearded cap-wearing Hunter, shorter Dusty with soft shoulder-length wavy hair and warm smile; substantial height difference and matching outfits. No mascots. ")
chair=("Wide continuous double recliner, no central gap, full-width footrest, two headrests, broad armrests, two swing-away wooden work trays with brass pivots, task lights, book pockets and charging outlets. ")
crops=pr/"character-crops"
identity_refs=[crops/"pixie-face.png",crops/"sleepy-bud.png",crops/"magnolia-motif.png"]
if not all(p.is_file() for p in identity_refs):
    raise SystemExit("Missing isolated identity or motif references; do not fall back to full scene art.")
model=Flux2KleinEdit(quantize=args.quantize,model_config=ModelConfig.flux2_klein_4b())
wanted={x.zfill(3) for x in args.only} if args.only else None
log=studio/"logs"/"render-status.jsonl"
log.parent.mkdir(exist_ok=True)
for c in plan["chapters"]:
    num=c["number"]
    if c["status"].startswith("approved") or (wanted and num not in wanted): continue
    dest=out/(c["slug"]+".png")
    if dest.is_file():
        try:
            with Image.open(dest) as im: im.verify()
            print(f"SKIP existing {num}: {dest.name}",flush=True)
            continue
        except Exception:
            dest.rename(dest.with_suffix(".invalid.png"))
    mode=c["ref_mode"]
    if mode=="human":
        photo=project/"about-us"/("dusty-and-hunter-cherry.webp" if num=="029" else "dusty-and-hunter-floral.webp")
        # Use the actual photo and initial human portrait; if the portrait later needs
        # replacement, rerun only human chapters with the new reference.
        ref=[photo,portrait,crops/"magnolia-motif.png"]
        prompt=c["scene"]+" "+human+common
    elif mode=="chair":
        ref=[*identity_refs[:2],project/"references"/"dreamworks-nest-double-recliner.webp"]
        prompt=c["scene"]+" "+mascot+chair+common
    else:
        ref=identity_refs
        prompt=c["scene"]+" "+mascot+common
    signature=(project/"production"/"signature-style.txt").read_text().strip()
    prompt=prompt+" "+signature+" The scene action above takes precedence over any reference imagery."
    started=time.time()
    record={"number":num,"title":c["title"],"status":"rendering"}
    with log.open("a") as f:f.write(json.dumps(record)+"\n")
    print(f"RENDER {num} {c['title']}",flush=True)
    try:
        image=model.generate_image(seed=20260113+int(num)*113+args.seed_offset,prompt=prompt,num_inference_steps=args.steps,width=args.width,height=args.height,image_paths=[str(p) for p in ref])
        tmp=dest.with_name(dest.stem+".partial.png")
        image.save(str(tmp))
        with Image.open(tmp) as im:
            im.verify()
        tmp.replace(dest)
        record.update(status="candidate-ready",file=str(dest),seconds=round(time.time()-started,1))
    except Exception as e:
        traceback.print_exc()
        record.update(status="failed",error=str(e))
    with log.open("a") as f:f.write(json.dumps(record)+"\n")
    print(json.dumps(record),flush=True)
print("Batch completed. Review candidates individually; do not publish without approval.",flush=True)
