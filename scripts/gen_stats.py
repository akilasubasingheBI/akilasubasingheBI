"""Scans every public repo, detects what it contains (Excel, Power BI, Java, Python,
HTML/CSS, JavaScript, SQL, automation ...) and writes assets/repo-stats.svg.
Anything found is counted automatically; categories with 0 repos are hidden.
Run by GitHub Actions (.github/workflows/update-stats.yml). No external services."""
import json, os, sys, urllib.request

USER = os.environ.get("GH_USER", "akilasubasingheBI")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "repo-stats.svg")

# label -> (colour, file extensions)
EXT = {
    "Excel":        ("#34D399", {".xlsx", ".xlsm", ".xls", ".xlsb"}),
    "Power BI":     ("#FACC15", {".pbix", ".pbit"}),
    "Tableau":      ("#FB923C", {".twb", ".twbx"}),
    "SQL":          ("#60A5FA", {".sql"}),
    "Python":       ("#22D3EE", {".py", ".ipynb"}),
    "Java":         ("#F97316", {".java"}),
    "HTML":         ("#F472B6", {".html", ".htm"}),
    "CSS":          ("#8B5CF6", {".css", ".scss", ".sass"}),
    "JavaScript":   ("#FDE047", {".js", ".jsx", ".mjs"}),
    "TypeScript":   ("#38BDF8", {".ts", ".tsx"}),
    "C#":           ("#A78BFA", {".cs"}),
    "C / C++":      ("#94A3B8", {".c", ".cpp", ".h", ".hpp"}),
    "PHP":          ("#818CF8", {".php"}),
    "Go":           ("#2DD4BF", {".go"}),
    "Rust":         ("#FB7185", {".rs"}),
    "Kotlin":       ("#C084FC", {".kt"}),
    "Dart / Flutter": ("#22D3EE", {".dart"}),
    "R":            ("#60A5FA", {".r", ".rmd"}),
    "VBA":          ("#4ADE80", {".bas", ".vba", ".cls"}),
    "Apps Script":  ("#4285F4", {".gs"}),
    "Notebooks":    ("#F59E0B", {".ipynb"}),
}
# repo topics / name words that mark a category
KEYWORDS = {
    "Automation": ("#E879F9", {"automation", "automate", "power-automate", "powerautomate", "workflow", "bot", "script"}),
    "Excel":      (None, {"excel", "xlsx", "spreadsheet"}),
    "Power BI":   (None, {"power-bi", "powerbi", "dax"}),
    "Python":     (None, {"python"}),
    "Java":       (None, {"java"}),
}
FALLBACK = "#64748B"

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def colour(label):
    if label in EXT: return EXT[label][0]
    if label in KEYWORDS and KEYWORDS[label][0]: return KEYWORDS[label][0]
    return FALLBACK

def main():
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"] and r["name"].lower() != USER.lower()]
    counts = {}
    def add(label): counts[label] = counts.get(label, 0) + 1
    for r in repos:
        exts = set()
        try:
            tree = get(f"https://api.github.com/repos/{USER}/{r['name']}/git/trees/{r['default_branch']}?recursive=1")
            for t in tree.get("tree", []):
                if t["type"] == "blob" and "." in t["path"]:
                    exts.add("." + t["path"].rsplit(".", 1)[1].lower())
        except Exception as e:
            print("tree failed", r["name"], e, file=sys.stderr)
        words = {t.lower() for t in r.get("topics", [])} | set(r["name"].lower().replace("_", "-").split("-"))
        found = {label for label, (_, e) in EXT.items() if exts & e and label != "Notebooks"}
        found |= {label for label, (_, kw) in KEYWORDS.items() if words & kw}
        lang = r.get("language")
        if lang and not (found & {lang}) and lang not in ("Jupyter Notebook",):
            found.add(lang)   # GitHub-detected language we have no extension rule for
        for label in found:
            add(label)
    svg(counts, len(repos))
    print(counts, "total", len(repos))

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def svg(counts, total):
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    top = items[0][1] if items else 1
    h = 110 + max(len(items), 1) * 38
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{h}" viewBox="0 0 1200 {h}" role="img" aria-label="Repository breakdown">',
         f'<defs><clipPath id="r"><rect width="1200" height="{h}" rx="20"/></clipPath></defs>',
         f'<g clip-path="url(#r)"><rect width="1200" height="{h}" fill="#0B0F19"/>',
         '<text x="40" y="52" font-family="\'JetBrains Mono\',Consolas,monospace" font-size="14" fill="#22D3EE" letter-spacing="3">// REPOSITORY BREAKDOWN</text>',
         f'<text x="1160" y="52" text-anchor="end" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="14" fill="#94A3B8">{total} public repos &#183; auto-detected</text>']
    if not items:
        s.append('<text x="40" y="110" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="16" fill="#94A3B8">No repositories detected yet.</text>')
    for i, (label, n) in enumerate(items):
        y = 90 + i * 38
        col = colour(label)
        w = max(int(700 * n / top), 22)
        s.append(f'<text x="40" y="{y+20}" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="17" font-weight="600" fill="#E2E8F0">{esc(label)}</text>')
        s.append(f'<rect x="220" y="{y+4}" width="700" height="22" rx="11" fill="#111827"/>')
        s.append(f'<rect x="220" y="{y+4}" width="0" height="22" rx="11" fill="{col}"><animate attributeName="width" from="0" to="{w}" dur="1.2s" begin="{i*0.12}s" fill="freeze"/></rect>')
        s.append(f'<text x="940" y="{y+22}" font-family="\'JetBrains Mono\',Consolas,monospace" font-size="20" font-weight="700" fill="{col}">{n}</text>')
        s.append(f'<text x="990" y="{y+22}" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="14" fill="#64748B">repo{"s" if n != 1 else ""}</text>')
    s.append(f'</g><rect x=".5" y=".5" width="1199" height="{h-1}" rx="20" fill="none" stroke="#8B5CF6" stroke-opacity=".5"/></svg>')
    with open(OUT, "w", encoding="utf8") as f:
        f.write("\n".join(s))

if __name__ == "__main__":
    main()
