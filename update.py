"""Holt Titel (TMDB) + Bewertungen (OMDb) und schreibt titles.json."""
import os, json, time, datetime, gzip, io, urllib.request, urllib.parse

TMDB = os.environ["TMDB_API_KEY"]
OMDB = os.environ["OMDB_API_KEY"]
REGION = os.environ.get("REGION", "AT")
PAGES = int(os.environ.get("PAGES", "500"))      # 500 = TMDB-Maximum, bricht bei Ende der Liste selbst ab
OMDB_PER_RUN = int(os.environ.get("OMDB_PER_RUN", "900"))  # nur für Metascore, unter dem Free-Limit von 1000/Tag
EXT_PER_RUN = int(os.environ.get("EXT_PER_RUN", "4000"))   # IMDb-IDs pro Lauf von TMDB holen
MAX_AGE_DAYS = 14                                 # Bewertungen max. so alt, bevor neu geholt
PROVIDERS = {"Netflix": "8", "Disney+": "337", "Prime Video": "9|119"}
EXCLUDE_INDIAN = os.environ.get("EXCLUDE_INDIAN", "1") == "1"
INDIAN_LANGS = {"hi", "ta", "te", "ml", "kn", "bn", "mr", "pa", "gu", "or", "as", "bho", "sa"}
now = datetime.datetime.now(datetime.timezone.utc)

def is_indian(it):
    return it.get("original_language") in INDIAN_LANGS or "IN" in (it.get("origin_country") or [])

def short(text, n=260):
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0].rstrip(",;:- ")
    return cut + " …"

def get(url):
    err = None
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    print("Fehler:", url.split("?")[0], err)
    return None

def tmdb(path, **p):
    p["api_key"] = TMDB
    return get("https://api.themoviedb.org/3" + path + "?" + urllib.parse.urlencode(p))

try:
    old = {i["key"]: i for i in json.load(open("titles.json", encoding="utf-8"))["items"]}
except Exception:
    old = {}

genres = {}
for kind in ("movie", "tv"):
    g = tmdb(f"/genre/{kind}/list", language="de-DE") or {}
    genres[kind] = {x["id"]: x["name"] for x in g.get("genres", [])}

found = {}
for kind in ("movie", "tv"):
    for prov, ids in PROVIDERS.items():
        for page in range(1, PAGES + 1):
            d = tmdb(f"/discover/{kind}", watch_region=REGION, with_watch_providers=ids,
                     with_watch_monetization_types="flatrate", sort_by="popularity.desc",
                     language="de-DE", page=page)
            if not d or not d.get("results"):
                break
            for it in d["results"]:
                if EXCLUDE_INDIAN and is_indian(it):
                    continue
                key = f"{kind}-{it['id']}"
                e = found.setdefault(key, {"raw": it, "kind": kind, "providers": set()})
                e["providers"].add(prov)
            if page >= d.get("total_pages", 1):
                break

items = []
pos = {}
for key, e in found.items():
    r, kind = e["raw"], e["kind"]
    date = r.get("release_date") or r.get("first_air_date") or ""
    item = {
        "key": key, "type": "Film" if kind == "movie" else "Serie", "tmdb_id": r["id"],
        "title": r.get("title") or r.get("name"), "date": date, "year": int(date[:4]) if date[:4].isdigit() else None,
        "genres": [genres[kind].get(g) for g in r.get("genre_ids", []) if genres[kind].get(g)],
        "providers": sorted(e["providers"]), "poster": r.get("poster_path"),
        "overview": short(r.get("overview")),
    }
    prev = old.get(key, {})
    for k in ("imdb_id", "imdb", "imdb_votes", "meta", "rated", "ext_done"):
        item[k] = prev.get(k)
    item["_pos"] = pos.get(kind, 0); pos[kind] = item["_pos"] + 1
    items.append(item)

def stale(i):
    return not i["rated"] or (now - datetime.datetime.fromisoformat(i["rated"])).days >= MAX_AGE_DAYS

# 1) IMDb-IDs von TMDB (einmalig pro Titel, wird gemerkt)
n = 0
for item in items:
    if item["imdb_id"] or item.get("ext_done") or n >= EXT_PER_RUN:
        continue
    n += 1
    kind = "movie" if item["type"] == "Film" else "tv"
    ext = tmdb(f"/{kind}/{item['tmdb_id']}/external_ids")
    if ext is None:
        continue
    item["imdb_id"] = ext.get("imdb_id") or None
    item["ext_done"] = True

# 2) IMDb-Bewertungen aus dem offiziellen IMDb-Datensatz (Filme UND Serien, täglich aktuell, kein Limit)
ids = {i["imdb_id"] for i in items if i["imdb_id"]}
try:
    raw = urllib.request.urlopen("https://datasets.imdbws.com/title.ratings.tsv.gz", timeout=180).read()
    ratings = {}
    with gzip.open(io.BytesIO(raw), "rt", encoding="utf-8") as f:
        next(f)
        for line in f:
            t, r, v = line.rstrip("\n").split("\t")
            if t in ids:
                ratings[t] = (float(r), int(v))
    for i in items:
        if i["imdb_id"] in ratings:
            i["imdb"], i["imdb_votes"] = ratings[i["imdb_id"]]
    print(f"IMDb-Datensatz: {len(ratings)} von {len(ids)} Titeln bewertet.")
except Exception as e:
    print("IMDb-Datensatz nicht geladen, alte Werte bleiben:", e)

# 3) Metascore über OMDb (nur Filme, bei Serien gibt es fast nie einen)
num = lambda s: float(s) if s and s.replace(".", "").isdigit() else None
todo = sorted((i for i in items if i["type"] == "Film" and i["imdb_id"] and stale(i)),
              key=lambda i: (i["rated"] or "", -(i["imdb_votes"] or 0)))[:OMDB_PER_RUN]
for item in todo:
    o = get(f"https://www.omdbapi.com/?apikey={OMDB}&i={item['imdb_id']}")
    if o and o.get("Response") == "True":
        item["meta"] = int(num(o.get("Metascore")) or 0) or None
        item["rated"] = now.isoformat()
    elif o and "limit" in str(o.get("Error", "")).lower():
        print("OMDb-Tageslimit erreicht, der Rest folgt beim nächsten Lauf.")
        break

for i in items:
    i.pop("_pos", None)
items.sort(key=lambda i: (i["imdb"] or 0), reverse=True)
with open("titles.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now.isoformat(), "region": REGION, "items": items}, f, ensure_ascii=False)
print(f"{len(items)} Titel gespeichert, {len(todo)} Metascores angefragt.")
