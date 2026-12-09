import sys, glob, json
from pypdf import PdfWriter, PdfReader
from pypdf.generic import TextStringObject, NameObject, ArrayObject, DictionaryObject, FloatObject, NullObject
src, dst = sys.argv[1], sys.argv[2]
EN = len(sys.argv) > 3 and sys.argv[3] == "en"
SITE = "mosheb-design.github.io"
# Phone PDF apps (e.g. Google Drive's viewer) put a link's target point in the MIDDLE of the screen.
# Measured on Moshe's phone: the page (293pt wide) fills 1080px, the viewer area is 1670px tall, and the target
# landed 835px (= half the area = 226pt) too high. Aiming 226pt below the page top puts the title at the top.
# Desktop viewers jump exactly, so no offset there.
CENTER_OFFSET = {"phone": 226.0, "desktop": 0.0}
NAMES = [("desktop", "portfolio-en-desktop.pdf"), ("phone", "portfolio-en-phone.pdf")] if EN else [("desktop", "portfolio-desktop.pdf"), ("phone", "portfolio-phone.pdf")]
for name, title in NAMES:
    pairs = json.load(open(f"{src}/{name}-order.json"))          # [["/index.html", "משה בריח"], ["/projects/flatfold.html", "FLATFOLD"], ...]
    order = [p for p, _ in pairs]
    page_of = {p.split("/")[-1]: i for i, p in enumerate(order)}  # one PDF page per site page
    projects_top_pt = json.load(open(f"{src}/{name}-00-projects-top.json")) * 0.75   # CSS px -> PDF points
    w = PdfWriter()
    for f in sorted(glob.glob(f"{src}/{name}-[0-9][0-9].pdf")):
        for pg in PdfReader(f).pages:
            w.add_page(pg)
    internal = external = 0
    for pg in w.pages:
        for ref in (pg.get("/Annots") or []):
            a = ref.get_object(); act = a.get("/A")
            if not act or "/URI" not in act:
                continue
            uri = str(act["/URI"])
            if "/files/" in uri:                                 # a downloadable file (the diploma): open it from the live site
                act[NameObject("/URI")] = TextStringObject(f"https://{SITE}/files/" + uri.split("/files/")[-1].split("?")[0])
                external += 1
                continue
            if SITE in uri or "localhost:8765" in uri or uri.startswith("projects/") or uri.startswith("../"):
                target = uri.split("?")[0].split("#")[0].rstrip("/").split("/")[-1] or "index.html"
                i = page_of.get(target, 0)
                # "back to all projects" lands on the projects list of the first page, not on its top
                below_top = projects_top_pt if "#projects" in uri else 0.0
                # jump to the top of the project's page, keeping the current zoom (the variant that worked on his phone)
                a[NameObject("/A")] = DictionaryObject({
                    NameObject("/S"): NameObject("/GoTo"),
                    NameObject("/D"): ArrayObject([w.pages[i].indirect_reference, NameObject("/XYZ"), NullObject(),
                                                   FloatObject(float(w.pages[i].mediabox.top) - below_top - CENTER_OFFSET[name]), NullObject()]),
                })
                internal += 1
            else:
                external += 1
    for i, (p, h1) in enumerate(pairs):                          # bookmarks for offline navigation
        w.add_outline_item(("Moshe Bariach – Industrial Designer" if EN else "משה בריח – מעצב תעשייתי") if i == 0 else h1, i)
    w.add_metadata({"/Title": "Moshe Bariach – Portfolio", "/Author": "Moshe Bariach"} if EN else {"/Title": "תיק עבודות – משה בריח", "/Author": "משה בריח"})
    w.page_mode = "/UseOutlines"
    with open(f"{dst}/{title}", "wb") as fh:
        w.write(fh)
    print(title, len(w.pages), "pages |", internal, "links now inside the file |", external, "contact links kept")
