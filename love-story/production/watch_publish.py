#!/usr/bin/env python3
"""Watch completed local art and upload only named review candidates to the main DreamWorks GitHub repository.
Does not publish any private references, evidence, credentials, logs, or unrelated files.
"""
import argparse, pathlib, json, hashlib, html, re, shutil, subprocess,time,sys
from PIL import Image
ap=argparse.ArgumentParser()
ap.add_argument("--studio",type=pathlib.Path,default=pathlib.Path.home()/"dreamworks-coloring-studio")
ap.add_argument("--once",action="store_true")
args=ap.parse_args()
studio=args.studio.expanduser().resolve()
repo=studio/"publisher"
source=studio/"review-candidates"
url="https://github.com/dustymclean/dreamworks.git"
def git(*a):
    return subprocess.check_output(["git","-C",str(repo),*a],text=True,stderr=subprocess.STDOUT).strip()
if not repo.exists():
    subprocess.check_call(["git","clone","--depth","1",url,str(repo)])
if "dustymclean/dreamworks" not in git("remote","get-url","origin").lower() or git("branch","--show-current")!="main":
    raise SystemExit("Invalid publishing repository; refusing to write.")
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def valid(p):
    if not p.is_file():return False
    try:
        with Image.open(p) as im: im.verify()
        return True
    except Exception:return False
def publish_cycle():
    if git("status","--porcelain"):raise RuntimeError("Publisher checkout is dirty; inspect before retrying.")
    git("pull","--ff-only","origin","main")
    book=repo/"love-story"
    plan=json.loads((book/"production"/"render-plan.json").read_text())
    target=book/"review-candidates"
    target.mkdir(exist_ok=True)
    changed=[]
    known=[]
    # Only explicitly inspected, hash-matched files can leave the Mac.
    reviewed_file=studio/"publication-review.json"
    reviewed=json.loads(reviewed_file.read_text()) if reviewed_file.is_file() else {}
    portrait="00-dusty-and-hunter-floral-portrait.png"
    for name,c in [(portrait,None)]+[(p["slug"]+".png",p) for p in plan["chapters"] if p["status"]=="pending-review"]:
        p=source/name
        d=target/name
        if valid(p) and reviewed.get(name)==digest(p):
            if not d.is_file() or digest(p)!=digest(d):
                shutil.copy2(p,d); changed.append(d)
        if d.is_file(): known.append((name,c))
    if not changed:return False
    rootpath=repo/"README.md"
    root=rootpath.read_text()
    textview=["# DreamWorks — Illustration review","", "New local renders are published only after visual inspection. These are review candidates, not approved final artwork. Click any image to enlarge it. [Official book gallery](../../README.md).",""]
    if any(c is None for _,c in known):
        textview+=["## Dusty and Hunter — first human portrait",f'<a href="{portrait}"><img src="{portrait}" width="460" alt="Draft cartoon portrait of Dusty and Hunter"></a>',""]
    cards=[]
    bynum={c["number"]:(name,c) for name,c in known if c is not None}
    for n,(name,c) in sorted(bynum.items()):
        title=html.escape(c["title"],quote=False); p=f"love-story/review-candidates/{name}"
        prefix=f"<strong>Drawing {n} — {title}</strong><br>"
        old=prefix+"<em>New illustration pending approval</em><br>"
        new=prefix+f'<a href="{p}"><img src="{p}" width="350" alt="{title} — review candidate"></a><br><em>New drawing — awaiting approval</em><br><a href="{p}">Open full-size preview</a> · '
        if old in root:root=root.replace(old,new,1)
        elif p not in root:
            raise RuntimeError("No pending gallery slot for "+n)
        cards.append(f'<td width="50%" valign="top"><strong>{n} — {title}</strong><br><a href="{name}"><img src="{name}" width="350" alt="{title} — review candidate"></a><br><a href="../{c["slug"]}.md">Read the little story</a></td>')
    marker="<!-- candidate-review-link -->"
    if marker not in root:
        root=root.replace("[Read the continuing love story]",marker+'\n[Review the newly rendered drawings and first portrait](love-story/review-candidates/) · [Read the continuing love story]',1)
    rootpath.write_text(root)
    changed.append(rootpath)
    textview+=["## New numbered illustrations","<table>"]
    for i in range(0,len(cards),2):
        textview.append("<tr>"+"".join(cards[i:i+2])+("</td>" if False else "")+"</tr>")
    textview+=["</table>",""]
    view=target/"README.md";view.write_text("\n".join(textview));changed.append(view)
    files=[str(p.relative_to(repo)) for p in changed]
    # Do not use git add -A; whitelist precisely the intended files.
    git("add","--",*files)
    git("-c","user.name=dustymclean","-c","user.email=168149925+dustymclean@users.noreply.github.com","commit","-m",f"Upload {len(changed)-2} new DreamWorks review illustration(s)")
    print(git("push","origin","HEAD:main"),flush=True)
    actual=git("ls-remote","origin","refs/heads/main").split()[0]
    if actual!=git("rev-parse","HEAD"): raise RuntimeError("Remote head verification mismatch; stop before retrying.")
    print("Published and verified:",len(known),"review assets",actual,flush=True)
    return True
while True:
    try:publish_cycle()
    except subprocess.CalledProcessError as e:
        print("Git error:",e.output,flush=True)
        raise SystemExit("Stopped to avoid overwriting or retrying uncertain publication.")
    except Exception as e:
        print("Publisher:",e,flush=True)
        raise
    if args.once:break
    time.sleep(30)
