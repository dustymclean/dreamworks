#!/usr/bin/env python3
"""Approve one or more locally rendered candidates and auto-publish to the DreamWorks GitHub gallery.
Calling this script IS an explicit approval of the named art. It never publishes other candidates.
"""
import argparse, json, pathlib, shutil, subprocess, re, html, hashlib
from PIL import Image

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("numbers",nargs="+",help="Only reviewed and approved drawing numbers, e.g. 002 or 029")
ap.add_argument("--studio",type=pathlib.Path,default=pathlib.Path.home()/"dreamworks-coloring-studio")
args=ap.parse_args()
studio=args.studio.resolve()
repo=studio/"project"
book=repo/"love-story"
def run(*args):
    return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
if "dustymclean/dreamworks" not in run("remote","get-url","origin").lower():
    raise SystemExit("Unexpected Git remote; no upload.")
if run("branch","--show-current")!="main" or run("status","--porcelain"):
    raise SystemExit("Use a clean, dedicated DreamWorks main checkout. No changes were made.")
print(run("pull","--ff-only","origin","main"))
planpath=book/"production"/"render-plan.json"
plan=json.loads(planpath.read_text())
ids={n.zfill(3) for n in args.numbers}
chapters=plan["chapters"]
chosen=[c for c in chapters if c["number"] in ids]
if len(chosen)!=len(ids): raise SystemExit("Unknown chapter number.")
for c in chosen:
    if c["status"]!="pending-review": raise SystemExit("Do not overwrite approved art: "+c["number"])
    f=studio/"review-candidates"/(c["slug"]+".png")
    if not f.is_file(): raise SystemExit("Candidate missing: "+str(f))
    with Image.open(f) as im: im.verify()
# No writes until every requested candidate was validated.
rootpath=repo/"README.md"; idxpath=book/"README.md"; chpath=book/"chapters.md"; printer=book/"print-book.html"
root=rootpath.read_text(); idx=idxpath.read_text(); ch=chpath.read_text()
changed=[rootpath,idxpath,chpath,printer,planpath]
for c in chosen:
    n=c["number"]; slug=c["slug"]; title=c["title"]; safe=html.escape(title)
    dest=book/"drawings"/(slug+".png")
    if dest.exists(): raise SystemExit("Destination already exists: "+str(dest))
    shutil.copy2(studio/"review-candidates"/(slug+".png"),dest)
    changed.append(dest)
    c.update(status="approved-local-render",asset_ext="png",sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
    # root gallery: allow only the exact cell with this chapter prefix.
    prefix=f"<strong>Drawing {n} — {safe}</strong><br>"
    old=prefix+"<em>New illustration pending approval</em><br>"
    webpath=f"love-story/drawings/{slug}.png"
    new=prefix+f'<a href="{webpath}"><img src="{webpath}" width="350" alt="{safe}"></a><br><a href="{webpath}">Open full-size picture</a> · '
    if old in root:
        root=root.replace(old,new,1)
    else:
        pattern=re.escape(prefix)+r'.*?(?=<a href="love-story/[^"]+\.md">Read the little story</a>)'
        root,matched=re.subn(pattern,lambda _:new,root,count=1,flags=re.S)
        if matched!=1: raise SystemExit("Expected review gallery cell missing: "+n)
    line=f"| {n} | [{title}]({slug}.md) | Pending approval |"
    idx=idx.replace(line,f"| {n} | [{title}]({slug}.md) | [View full-size](drawings/{slug}.png) |",1)
    section_start=ch.index(f"## {c['date_heading']}")
    section_end=ch.find("\n## ",section_start+3)
    if section_end<0: section_end=len(ch)
    section=ch[section_start:section_end]
    section=section.replace("*New illustration awaiting approval.*",f"![Drawing {n}: {title}](drawings/{slug}.png)",1)
    section=section.replace(f"[Read individually]({slug}.md)",f"[Read individually]({slug}.md) · [Open full-size artwork](drawings/{slug}.png)",1)
    ch=ch[:section_start]+section+ch[section_end:]
    fp=book/(slug+".md")
    txt=fp.read_text().replace("*New illustration awaiting approval.*",f"![Drawing {n}: {title}](drawings/{slug}.png)\n\n[Open full-size artwork](drawings/{slug}.png)",1)
    fp.write_text(txt); changed.append(fp)
count=sum(c["status"].startswith("approved") for c in chapters)
pending=len(chapters)-count
root=re.sub(r"\*\*50 stories · .*?\*\*",f"**50 stories · {count} approved illustrations · {pending} redraws in progress.**",root,count=1)
root=re.sub(r"Print the (?:four|\d+) approved pages",f"Print the {count} approved pages",root,count=1)
idx=re.sub(r"\d+ approved illustrations\. \d+ awaiting replacement and review\.",f"{count} approved illustrations. {pending} awaiting replacement and review.",idx,count=1)
rootpath.write_text(root); idxpath.write_text(idx); chpath.write_text(ch); planpath.write_text(json.dumps(plan,indent=2,ensure_ascii=False)+"\n")
p=printer.read_text()
a=p.index('<section class="sheet">'); b=p.index('<section class="meet">',a)
sheets=[]
for c in chapters:
    if c["status"].startswith("approved"):
        n=c["number"]; title=html.escape(c["title"]); ext=c.get("asset_ext","webp"); slug=c["slug"]
        sheets.append(f'<section class="sheet"><h1>{n} — {title}</h1><img src="drawings/{slug}.{ext}" alt="{title}"><p>{html.escape(c["story"])}</p></section>')
p=p[:a]+"".join(sheets)+p[b:]
p=re.sub(r"Only approved art is included\. \d+ illustrations are awaiting approval\.",f"Only approved art is included. {pending} illustrations are awaiting approval.",p)
printer.write_text(p)
run("add","--",*[str(f.relative_to(repo)) for f in changed])
print(run("commit","-m","Approve and publish DreamWorks drawings "+", ".join(sorted(ids))))
print(run("push","origin","HEAD:main"))
remote=run("ls-remote","origin","refs/heads/main").split()[0]
local=run("rev-parse","HEAD")
if remote!=local:raise SystemExit("Push verification did not match. Inspect GitHub before retrying.")
print("Published and verified:",", ".join(sorted(ids)),local)
