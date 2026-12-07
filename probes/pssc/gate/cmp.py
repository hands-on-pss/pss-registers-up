import sys, glob, os, xml.etree.ElementTree as ET
def load(p):
    out = {}
    for tc in ET.parse(p).getroot().iter("testcase"):
        k = tc.get("classname", "") + "::" + tc.get("name")
        st = "pass"
        for c in tc:
            if c.tag in ("failure", "error"): st = c.tag
            elif c.tag == "skipped": st = "skipped"
        out[k] = st
    return out
old_dir, new_dir = sys.argv[1], sys.argv[2]
for p in sorted(glob.glob(os.path.join(new_dir, "comp-cur-*.xml"))):
    q = os.path.join(old_dir, os.path.basename(p))
    if not os.path.exists(q):
        print(os.path.basename(p), "no baseline"); continue
    a, b = load(q), load(p)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    print("%-45s old %d new %d, %d differ" % (os.path.basename(p), len(a), len(b), len(diff)))
    for k in diff[:15]:
        print("   ", k, a.get(k), "->", b.get(k))
