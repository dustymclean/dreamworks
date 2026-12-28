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
args=ap.parse_args()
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
common=("Illustration for an original adult coloring-book love story. One single US-letter portrait page, elegant smooth black hand-inked outlines on pure white, "
"large clean fully enclosed areas for easy coloring and rhinestone bedazzling, thick smooth bold outer contours and medium-weight interior lines; use big simple petals, broad leaves, generous garment panels, very few hair sections, large separate decorative shapes, intentionally open white spaces; eliminate fine textures, tiny florals, stippling, wrinkles, tiny enclosed compartments, hatching, gray, shadow, wash, dense black fills, "
"no text, no letters, no captions, no watermark, no panel gutters. Match the clean line weight and large colorable shapes of the locked original drawing 001, with the adult mascot likeness from the other references. Create a distinct new composition, not a copy. "
"Use actual scene-specific objects, expressive characters and warm gestures, inviting midcentury Mississippi heritage, the SIGNATURE DREAMWORKS MAGNOLIA BANNER on every newly generated page: an ornamental oval or arched frame with large broad-petaled magnolia blossoms at the top-left and top-right, a broad open flower at the bottom center, curved leaves along both sides, and a few four-point sparkles, clean sweeping outlines and large gaps. Never use a crowded micro-detailed border. Aim for most colorable regions to accept a small craft rhinestone without crossing a line. "
"Keep the important figures and objects inside a modest white margin. The illustration is symbolic if the chapter describes a dream. ")
mascot=("Two recurring adult storybook mascots: Mellow Pixie exactly matches the approved line-art reference with short bob, side-swept bangs, pointed elf ears with hoop earrings, adult eyes and smile, "
"collared blouse and casual trousers, never a child. Sleepy is the same anthropomorphic leafy flower-bud mascot, scalloped organic bud shape, relaxed half-lidded eyes, broad toothy smile, "
"white cartoon gloves, thin limbs and roomy lace-up sneakers. Preserve both character identities; no generic human replacing the mascot. ")
human=("Two real adults redrawn as recognizable friendly cartoon people based on the supplied real photograph: extremely tall bearded cap-wearing Hunter and shorter Dusty with soft shoulder-length wavy hair and warm smile. "
"Maintain their substantial real height difference, their recognizable likeness, body proportions and matching outfits. Do not convert either into a mascot. ")
chair=("The featured furniture must match the actual dream chair reference: huge shared double recliner, ONE continuous seat cushion and full-width continuous footrest without a central divider, two plush headrests, broad armrests, "
"wooden swing-away work surfaces with brass adjustable arms, two task lights, book pockets and charging outlets. ")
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
        ref=[photo,portrait,locked["001"]]
        prompt=common+human+c["scene"]
    elif mode=="chair":
        ref=[locked["008"],project/"references"/"dreamworks-nest-double-recliner.webp",locked["006"]]
        prompt=common+mascot+chair+c["scene"]
    else:
        ref=[locked["004"],locked["006"],locked["001"]]
        prompt=common+mascot+c["scene"]
    signature=(project/"production"/"signature-style.txt").read_text().strip()
    prompt=prompt+" "+signature
    started=time.time()
    record={"number":num,"title":c["title"],"status":"rendering"}
    with log.open("a") as f:f.write(json.dumps(record)+"\n")
    print(f"RENDER {num} {c['title']}",flush=True)
    try:
        image=model.generate_image(seed=20260113+int(num)*113,prompt=prompt,num_inference_steps=args.steps,width=args.width,height=args.height,image_paths=[str(p) for p in ref])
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
