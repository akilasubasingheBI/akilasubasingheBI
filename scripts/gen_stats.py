"""Counts public repos per category and writes assets/repo-stats.svg.
Run by GitHub Actions (see .github/workflows/update-stats.yml). No external services."""
import json, os, sys, urllib.request

USER = os.environ.get("GH_USER", "akilasubasingheBI")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "repo-stats.svg")

# category -> (label, colour, file extensions, topic/name keywords)
CATS = [
    ("Excel",      "#34D399", {".xlsx", ".xlsm", ".xls", ".xlsb"}, {"excel", "xlsx", "spreadsheet"}),
    ("Power BI",   "#FACC15", {".pbix", ".pbit"},                  {"power-bi", "powerbi", "power_bi", "dax"}),
    ("Java",       "#FB923C", {".java"},                           {"java"}),
    ("HTML",       "#F472B6", {".html", ".htm"},                   {"html"}),
    ("Automation", "#8B5CF6", {".gs"},                             {"automation", "automate", "power-automate", "apps-script"}),
    ("Python",     "#22D3EE", {".py", ".ipynb"},                   {"python"}),
    ("SQL",        "#60A5FA", {".sql"},                            {"sql", "bigquery"}),
]

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"] and r["name"].lower() != USER.lower()]
    counts = {c[0]: 0 for c in CATS}
    for r in repos:
        exts = set()
        try:
            tree = get(f"https://api.github.com/repos/{USER}/{r['name']}/git/trees/{r['default_branch']}?recursive=1")
            for t in tree.get("tree", []):
                if t["type"] == "blob" and "." in t["path"]:
                    exts.add("." + t["path"].rsplit(".", 1)[1].lower())
        except Exception as e:
            print("tree failed", r["name"], e, file=sys.stderr)
        words = set(t.lower() for t in r.get("topics", [])) | set(r["name"].lower().replace("_", "-").split("-"))
        lang = (r.get("language") or "").lower()
        for label, _, e, kw in CATS:
            if (exts & e) or (words & kw) or lang == label.lower():
                counts[label] += 1
    svg(counts, len(repos))
    print(counts, "total", len(repos))

def svg(counts, total):
    rows = max(counts.values()) or 1
    h = 110 + len(CATS) * 38
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{h}" viewBox="0 0 1200 {h}" role="img" aria-label="Repository breakdown">',
         '<defs><clipPath id="r"><rect width="1200" height="%d" rx="20"/></clipPath></defs>' % h,
         f'<g clip-path="url(#r)"><rect width="1200" height="{h}" fill="#0B0F19"/>',
         '<text x="40" y="52" font-family="\'JetBrains Mono\',Consolas,monospace" font-size="14" fill="#22D3EE" letter-spacing="3">// REPOSITORY BREAKDOWN</text>',
         f'<text x="1160" y="52" text-anchor="end" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="14" fill="#94A3B8">{total} public repos &#183; auto-updated</text>']
    for i, (label, col, _, _) in enumerate(CATS):
        y = 90 + i * 38
        n = counts[label]
        w = int(700 * n / rows) if n else 0
        s.append(f'<text x="40" y="{y+20}" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="17" font-weight="600" fill="#E2E8F0">{label}</text>')
        s.append(f'<rect x="220" y="{y+4}" width="700" height="22" rx="11" fill="#111827"/>')
        if w:
            s.append(f'<rect x="220" y="{y+4}" width="0" height="22" rx="11" fill="{col}"><animate attributeName="width" from="0" to="{max(w,22)}" dur="1.2s" begin="{i*0.12}s" fill="freeze"/></rect>')
        s.append(f'<text x="940" y="{y+22}" font-family="\'JetBrains Mono\',Consolas,monospace" font-size="20" font-weight="700" fill="{col}">{n}</text>')
        s.append(f'<text x="990" y="{y+22}" font-family="\'Segoe UI\',system-ui,sans-serif" font-size="14" fill="#64748B">repo{"s" if n != 1 else ""}</text>')
    s.append('</g><rect x=".5" y=".5" width="1199" height="%d" rx="20" fill="none" stroke="#8B5CF6" stroke-opacity=".5"/></svg>' % (h - 1))
    with open(OUT, "w", encoding="utf8") as f:
        f.write("\n".join(s))

if __name__ == "__main__":
    main()
