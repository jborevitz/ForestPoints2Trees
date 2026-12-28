#!/usr/bin/env python3
"""Pack the viewer and one site into a single .html file that opens without a web server."""
import base64
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pack(out, site, data_dir, photo_colour_first=True):
    """site: one entry of sites.json, as a dict. Its surveys' .json and .bin are read from data_dir."""
    html = (ROOT / "docs/index.html").read_text()
    files = {}
    for s in site["surveys"]:
        for ext in ("json", "bin"):
            f = f"{site['id']}_{s['date']}.{ext}"
            files["data/" + f] = base64.b64encode(gzip.compress((Path(data_dir) / f).read_bytes(), 6)).decode()
    files["sites.json"] = base64.b64encode(gzip.compress(json.dumps([site]).encode())).decode()
    shim = ("<script>{const F=" + json.dumps(files) + ";window.fetch=async p=>{const b=atob(F[p]),a=new Uint8Array(b.length);"
            "for(let i=0;i<a.length;i++)a[i]=b.charCodeAt(i);return new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip')))}}</script>")
    for a, b in (("<script>\nconst $=", shim + "\n<script>\nconst $="),
                 ("history.replaceState(null,'','#'+site.id);", "")):
        assert html.count(a) == 1, a
        html = html.replace(a, b)
    if photo_colour_first:
        assert "if(site.colour_by=='height')mode=1;" in html
        html = html.replace("if(site.colour_by=='height')mode=1;", "if(site.colour_by=='height')mode=0;")
    Path(out).write_text(html)
    return Path(out).stat().st_size
