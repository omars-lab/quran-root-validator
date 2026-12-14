"""The review hub: a page on this computer for going through the review sheet one word at a time.

It shows each word's places as links (when a links file is given: place -> address of a reader
that marks the word there), the roots the analyser offers, and saves each answer to the answers
file the moment it is made. It listens on 127.0.0.1 only. It shows positions and roots, never
the words: the person reads each word in the reader the links open.
"""
import csv
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .answers import read_answers, save_answer


def log(ev, **kv):
    print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), f"pid={os.getpid()}", f"ev={ev}",
          *(f"{k}={v}" for k, v in kv.items()), file=sys.stderr, flush=True)


def read_rows(path):
    with open(path, encoding="utf-8") as f:
        return [{"word": int(r["word"]), "places": r["places"].split(), "count": int(r["count"]),
                 "candidates": r["candidates"].split(), "why": r["why"], "drafted": (r.get("drafted") or "").strip()}
                for r in csv.DictReader(f)]


def make_server(review, answers, links=None, port=4180):
    rows = read_rows(review)
    on_sheet = {p for r in rows for p in r["places"]}
    link_map = json.loads(open(links, encoding="utf-8").read()) if links and os.path.exists(links) else {}
    page = PAGE.encode("utf-8")

    class Hub(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, kind="application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                return self.send(200, page, "text/html; charset=utf-8")
            if self.path == "/data":
                given = {":".join(map(str, k)): v for k, v in read_answers(answers).items()}
                return self.send(200, json.dumps({"rows": rows, "links": link_map, "answers": given},
                                                 ensure_ascii=False).encode("utf-8"))
            self.send(404, b'{"error": "not found"}')

        def do_POST(self):
            if self.path != "/answer":
                return self.send(404, b'{"error": "not found"}')
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                places = body["places"]
                if not places or any(p not in on_sheet for p in places):
                    raise ValueError("a place that is not on the sheet")
                locs = [tuple(int(x) for x in p.split(":")) for p in places]
                save_answer(answers, locs, body["root"])
            except (ValueError, KeyError, TypeError) as e:
                log("answer_refused", why=json.dumps(str(e)))
                return self.send(400, json.dumps({"error": str(e)}).encode("utf-8"))
            log("answer_saved", places=len(locs), first=places[0])
            self.send(200, b'{"ok": true}')

    return ThreadingHTTPServer(("127.0.0.1", port), Hub)


def serve(review, answers, links=None, port=4180):
    server = make_server(review, answers, links, port)
    log("hub_start", url=f"http://127.0.0.1:{server.server_address[1]}/", answers=answers)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("hub_stop")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Root review</title>
<style>
 body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:1.5rem auto;padding:0 1rem;color:#222}
 h1{font-size:1.3rem;margin:0} .bar{display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;margin:.6rem 0}
 .note{background:#fff8e1;border-left:4px solid #e0a800;padding:.5rem .8rem;font-size:.9rem}
 .card{border:1px solid #ccc;border-radius:8px;padding:1rem;margin-top:1rem}
 .why{color:#555} .links a{display:inline-block;margin:.15rem .3rem .15rem 0;padding:.1rem .45rem;border:1px solid #99b;border-radius:4px;text-decoration:none}
 .links a.seen{background:#eef} .places label{display:inline-block;margin-right:.6rem;font-size:.85rem}
 .roots button{font-size:1.4rem;margin:.25rem;padding:.3rem .8rem} .roots small{font-size:.8rem;color:#666;margin-right:.4rem}
 .roots bdi{letter-spacing:.3em}
 .roots button.picked{background:#2a7;color:#fff} input[type=text]{font-size:1.2rem;direction:rtl;width:12rem}
 .err{color:#b00;font-weight:bold} .done{color:#2a7} progress{width:12rem}
</style></head><body>
<h1>Root review</h1>
<div class="bar"><progress id="prog"></progress><span id="count"></span>
 <label>Show <select id="filter"><option value="open">words still open</option><option value="all">every word</option>
 <option value="several">several roots offered</option><option value="none">no root offered</option>
 <option value="disagree">places disagree</option><option value="letters">root not in the word</option>
 <option value="narrowed">sample: narrowed by its places</option><option value="spelling">sample: spelling with two roots</option></select></label></div>
<p class="note">Open a place, read the word, decide its root from your own knowledge. The reader's "same root" panel
shows today's roots, so do not copy from it. Every answer is saved the moment you give it.
Keys: 1&ndash;9 pick a root, n next word, p previous word.</p>
<p id="msg"></p><div id="card" class="card"></div>
<script>
const WHY = {several: "The analyser offers more than one root at every place. Pick the right one.",
  none: "The analyser offers no root. Type it, or say the word has none.",
  disagree: "Its places share no root, so it may be two different words. Untick places to answer a group of them on its own.",
  letters: "The one root offered is not spelled in the word. Check it before you accept it.",
  narrowed: "A check of the draft. It chose this root without a person. Decide it yourself; the draft's pick shows after you answer.",
  spelling: "A check of the draft. Another word spelled the same way got a different root. Decide this one yourself; the draft's pick shows after you answer."};
let D, list = [], at = 0;
const $ = id => document.getElementById(id);
const answered = r => r.places.every(p => D.answers[p]);
function refilter(keep) {
  const f = $("filter").value;
  list = D.rows.filter(r => f === "all" ? true : f === "open" ? !answered(r) : r.why === f);
  if (!keep) at = 0; at = Math.min(at, Math.max(list.length - 1, 0)); draw();
}
function draw() {
  const done = D.rows.filter(answered).length;
  $("prog").max = D.rows.length; $("prog").value = done;
  const checked = D.rows.filter(r => r.drafted && answered(r));
  const differ = checked.filter(r => r.places.some(p => D.answers[p] !== r.drafted)).length;
  $("count").textContent = `${done} of ${D.rows.length} words answered · ${list.length} shown`
    + (D.rows.some(r => r.drafted) ? ` · ${differ} of ${checked.length} checked differ from the draft` : "");
  const r = list[at], c = $("card");
  if (!r) { c.innerHTML = '<p class="done">Nothing left in this view.</p>'; return; }
  const seen = JSON.parse(localStorage.getItem("seen") || "{}");
  const links = r.places.map((p, i) => D.links[p]
    ? `<a href="${D.links[p]}" target="hifth" data-p="${p}" class="${seen[p] ? "seen" : ""}">${i + 1}</a>` : "");
  const cur = new Set(r.places.map(p => D.answers[p]).filter(Boolean));
  c.innerHTML = `<b>Word ${at + 1} of ${list.length}</b> (sheet row ${r.word}) · ${r.count} place${r.count > 1 ? "s" : ""}
    <p class="why">${WHY[r.why] || ""}</p>
    ${r.drafted && answered(r) ? `<p class="${r.places.every(p => D.answers[p] === r.drafted) ? "done" : "err"}">The draft had <bdi dir="rtl">${r.drafted}</bdi>${r.places.every(p => D.answers[p] === r.drafted) ? ": the same as yours." : ": not what you gave. Your answer is the one kept."}</p>` : ""}
    <div class="links">${links.slice(0, 12).join("")}${r.places.length > 12
      ? ` <a href="#" id="more">show all ${r.places.length}</a><span id="rest" hidden>${links.slice(12).join("")}</span>` : ""}</div>
    <details class="places"><summary>Answer only some places</summary>${r.places.map(p =>
      `<label><input type="checkbox" checked value="${p}"> ${p}${D.answers[p] ? " = " + D.answers[p] : ""}</label>`).join("")}</details>
    <div class="roots">${r.candidates.map((x, i) => `<button data-root="${x}" class="${cur.has(x) ? "picked" : ""}"><small>${i + 1}</small><bdi dir="rtl">${x}</bdi></button>`).join("")}</div>
    <p>Another root: <input type="text" id="typed" placeholder="letters joined by dots"> <button id="save">Save</button>
       <button id="noroot" class="${cur.has("-") ? "picked" : ""}">This word has no root</button></p>
    <p><button id="prev">&larr; Previous</button> <button id="next">Next &rarr;</button></p>`;
  c.querySelectorAll(".roots button").forEach(b => b.onclick = () => answer(b.dataset.root));
  c.querySelectorAll(".links a[data-p]").forEach(a => a.onclick = () => { seen[a.dataset.p] = 1; localStorage.setItem("seen", JSON.stringify(seen)); a.classList.add("seen"); });
  if ($("more")) $("more").onclick = e => { e.preventDefault(); $("rest").hidden = false; $("more").remove(); };
  $("save").onclick = () => answer($("typed").value.trim());
  $("noroot").onclick = () => answer("-");
  $("prev").onclick = () => { at = Math.max(at - 1, 0); draw(); };
  $("next").onclick = () => { at = Math.min(at + 1, list.length - 1); draw(); };
}
async function answer(root) {
  const r = list[at];
  const places = [...document.querySelectorAll(".places input:checked")].map(i => i.value);
  if (!places.length) { $("msg").innerHTML = '<span class="err">Tick at least one place.</span>'; return; }
  const res = await fetch("/answer", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({places, root})});
  if (!res.ok) { $("msg").innerHTML = `<span class="err">Not saved: ${(await res.json()).error}</span>`; return; }
  places.forEach(p => D.answers[p] = root);
  const same = root === r.drafted;
  $("msg").innerHTML = `<span class="done">Saved for ${places.length} place${places.length > 1 ? "s" : ""}.</span>`
    + (r.drafted ? ` <span class="${same ? "done" : "err"}">The draft had <bdi dir="rtl">${r.drafted}</bdi>${same
      ? ": the same as yours." : ": not what you gave. Your answer is the one kept."}</span>` : "");
  if ($("filter").value === "open") refilter(true); else draw();
}
document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT" && e.target.type === "text") return;
  const r = list[at]; if (!r) return;
  if (e.key === "n") $("next").click(); else if (e.key === "p") $("prev").click();
  else if (/^[1-9]$/.test(e.key) && r.candidates[+e.key - 1]) answer(r.candidates[+e.key - 1]);
});
$("filter").onchange = () => refilter(false);
fetch("/data").then(r => r.json()).then(d => { D = d; refilter(false); })
  .catch(e => { $("card").innerHTML = `<p class="err">Could not load the sheet: ${e}</p>`; });
</script></body></html>
"""
