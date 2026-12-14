"""Récupère les séances des cinémas parisiens (Allociné) et écrit data.json."""
import html as htmllib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from math import asin, cos, radians, sin, sqrt
from zoneinfo import ZoneInfo

BASE = "https://www.allocine.fr"
PARIS_ID = "115755"   # identifiant de Paris sur Allociné
NB_JOURS = 7
PAUSE = 0.4           # secondes entre deux requêtes (politesse)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Accept": "text/html,application/json,*/*",
}
AFFICHES = {}         # titre du film -> adresse de l'affiche
DUREES = {}           # titre du film -> durée au format 1h34
GENRES = {}           # titre du film -> liste de genres
GEOCODAGE = "https://api-adresse.data.gouv.fr/search/"
IDFM = "https://data.iledefrance-mobilites.fr/api/explore/v2.1/catalog/datasets/arrets-lignes/records"
LIEUX_FICHIER = "lieux.json"
ETAT_FICHIER = "etat.json"
JOURNAL_FICHIER = "journal.json"
GENRES_LISTE_FICHIER = "genres_liste.json"
RAYON = 600           # mètres autour du cinéma pour chercher métro et bus
_exemple_affiche = [False]
_diag = [False]
UGC_URL = "https://www.ugc.fr/cinemas-acceptant-ui.html"
UGC_FICHIER = "ugc_illimite.json"
JOURS_FR = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def get(url):
    for essai in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code} : {url[:150]}")
            if e.code in (400, 404):
                if e.code == 400:
                    print("  Réponse :", e.read()[:200])
                return None
            time.sleep(5 * (essai + 1))
        except Exception as e:  # réseau, délai dépassé...
            print(f"  Erreur ({e}) : {url}")
            time.sleep(2)
    return None


def decouvrir_salles():
    """Liste les cinémas de Paris depuis les pages de liste d'Allociné."""
    salles = {}
    for page in range(1, 21):
        txt = get(f"{BASE}/salle/cinemas-pres-de-{PARIS_ID}/?page={page}")
        if not txt:
            break
        ids = re.findall(r"csalle=([A-Z]\d{4})", txt)
        nouveaux = [i for i in dict.fromkeys(ids) if i not in salles]
        for i in nouveaux:
            m = re.search(r'csalle=%s\.html"[^>]*>\s*([^<]{2,80}?)\s*<' % i, txt)
            salles[i] = htmllib.unescape(m.group(1)) if m else i
        print(f"Liste page {page} : {len(nouveaux)} nouveau(x) cinéma(s)")
        if not nouveaux:
            break
        time.sleep(PAUSE)
    return salles


def seances_salle(id_salle, jour):
    """Retourne (infos_salle, liste_de_séances) pour un cinéma et un jour."""
    seances, infos, page = [], {}, 1
    while True:
        txt = get(f"{BASE}/_/showtimes/theater-{id_salle}/d-{jour}/p-{page}/")
        time.sleep(PAUSE)
        if not txt:
            break
        try:
            data = json.loads(txt)
        except ValueError:
            print(f"  Réponse inattendue (pas du JSON) pour {id_salle} : {txt[:150]!r}")
            break
        resultats = data.get("results") or []
        if not _diag[0]:
            _diag[0] = True
            print("  Diagnostic Allociné : clés =", list(data.keys()),
                  "| theater =", json.dumps(data.get("theater"), ensure_ascii=False)[:300],
                  "| clés du 1er résultat =", list(resultats[0].keys()) if resultats else None)
        if not infos:
            t = data.get("theater") or (resultats[0].get("theater") if resultats else None)
            if isinstance(t, dict):
                loc = t.get("location") or {}
                infos = {"nom": t.get("name"),
                         "adresse": " ".join(x for x in [loc.get("address"), loc.get("zip")] if x),
                         "cp": str(loc.get("zip") or "")}
        for res in resultats:
            film = res.get("movie") or {}
            titre = film.get("title") or film.get("originalTitle") or "?"
            poster = film.get("poster")
            url_affiche = poster.get("url") if isinstance(poster, dict) else poster
            if isinstance(url_affiche, str) and url_affiche.startswith("http"):
                AFFICHES.setdefault(titre, url_affiche)
            duree = formater_duree(film.get("runtime") or film.get("duration"))
            if duree:
                DUREES.setdefault(titre, duree)
            genres_film = extraire_genres(film.get("genre"))
            if genres_film:
                GENRES.setdefault(titre, genres_film)
            horaires = res.get("showtimes") or {}
            for cle, version in (("original", "VO"), ("original_st", "VO"),
                                 ("dubbed", "VF"), ("local", "VF"), ("multiple", "VF")):
                for st in horaires.get(cle) or []:
                    debut = st.get("startsAt") or ""
                    if len(debut) < 16 or debut[:10] != jour:
                        continue
                    seances.append({"cinema": id_salle, "date": jour, "heure": debut[11:16],
                                    "film": titre, "version": version})
        pag = data.get("pagination") or {}
        if page >= int(pag.get("totalPages") or 1):
            break
        page += 1
    return infos, seances


def extraire_genres(val):
    """Normalise le champ genre renvoyé par l'API (liste de dicts, liste de textes, ou texte)."""
    if isinstance(val, dict):
        val = val.get("name") or val.get("$") or val.get("value")
    if isinstance(val, list):
        res = []
        for x in val:
            if isinstance(x, dict):
                x = x.get("name") or x.get("$") or x.get("value")
            if isinstance(x, str) and x.strip():
                res.append(x.strip())
        return res
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []

def formater_duree(val):
    """Convertit une durée (texte ou nombre) en '1h34', ou '45 min' si moins d'une heure."""
    minutes = None
    if isinstance(val, (int, float)) and val > 0:
        minutes = round(val / 60) if val > 600 else round(val)   # secondes ou minutes
    elif isinstance(val, str):
        m = re.search(r"(\d+)\s*h\s*(\d+)?", val, re.I)
        if m:
            minutes = int(m.group(1)) * 60 + int(m.group(2) or 0)
        else:
            m = re.search(r"(\d+)\s*min", val, re.I)
            if m:
                minutes = int(m.group(1))
    if not minutes:
        return None
    h, mn = divmod(minutes, 60)
    return f"{h}h{mn:02d}" if h else f"{mn} min"


def distance_m(lat1, lon1, lat2, lon2):
    p, q = radians(lat2 - lat1) / 2, radians(lon2 - lon1) / 2
    a = sin(p) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(q) ** 2
    return 12742000 * asin(sqrt(a))


def geocoder(adresse):
    """Adresse -> (latitude, longitude, adresse normalisée) via l'API adresse.data.gouv.fr."""
    q = adresse if "paris" in adresse.lower() else adresse + " Paris"
    txt = get(GEOCODAGE + "?limit=1&q=" + urllib.parse.quote(q))
    try:
        f = json.loads(txt)["features"][0]
        lon, lat = f["geometry"]["coordinates"]
        return lat, lon, f["properties"].get("label")
    except (TypeError, ValueError, KeyError, IndexError):
        print(f"  Adresse non trouvée : {adresse}")
        return None


def coord(rec):
    pg = rec.get("pointgeo")
    try:
        if isinstance(pg, dict):
            return float(pg["lat"]), float(pg["lon"])
        return float(rec["stop_lat"]), float(rec["stop_lon"])
    except (KeyError, TypeError, ValueError):
        return None


def arrets_autour(lat, lon):
    """Arrêts Île-de-France Mobilités dans RAYON mètres. Retourne [(distance, enregistrement)]."""
    dlat = RAYON / 111000
    dlon = dlat / cos(radians(lat))
    essais = [
        f"within_distance(pointgeo, geom'POINT({lon} {lat})', {RAYON}m)",
        f"stop_lat>{lat - dlat} and stop_lat<{lat + dlat} and stop_lon>{lon - dlon} and stop_lon<{lon + dlon}",
    ]
    for where in essais:
        recs, offset = [], 0
        while offset < 1000:
            txt = get(IDFM + "?limit=100&offset=%d&where=%s" % (offset, urllib.parse.quote(where)))
            if not txt:
                break
            try:
                lot = json.loads(txt).get("results") or []
            except ValueError:
                break
            recs += lot
            if len(lot) < 100:
                break
            offset += 100
        if recs:
            if not _exemple_affiche[0]:
                _exemple_affiche[0] = True
                print("  Exemple d'arrêt reçu :", json.dumps(recs[0], ensure_ascii=False)[:300])
            res = []
            for r in recs:
                c = coord(r)
                if c:
                    res.append((distance_m(lat, lon, c[0], c[1]), r))
            return res
    return []


def mode_arret(rec):
    return (rec.get("mode") or "").lower().replace("é", "e")


def cle_ligne(x):
    m = re.match(r"\d+", x)
    return (int(m.group()) if m else 999, x)


def meilleur(rows, modes):
    """Arrêt le plus proche parmi les modes donnés : {nom, lignes, m}, ou None."""
    cand = sorted([(d, r) for d, r in rows if mode_arret(r) in modes], key=lambda x: x[0])
    if not cand:
        return None
    d0, r0 = cand[0]
    nom = r0.get("stop_name")
    lignes = {str(r.get("shortname") or r.get("route_short_name") or "").strip()
              for d, r in cand if r.get("stop_name") == nom and d <= d0 + 150}
    return {"nom": nom, "lignes": sorted(lignes - {""}, key=cle_ligne), "m": int(round(d0, -1))}


def enrichir_lieux(cinemas):
    """Position, métro et bus les plus proches de chaque cinéma. Résultat mis en cache dans lieux.json."""
    lieux = charger_lieux()
    for id_salle, c in cinemas.items():
        adr = c.get("adresse") or ""
        l = lieux.get(id_salle) or {}
        if l.get("source") != adr:
            l = {}
        if "lat" not in l and adr:
            g = geocoder(adr)
            if g:
                l.update({"lat": g[0], "lon": g[1], "adresse": g[2] or adr})
            time.sleep(0.2)
        if "lat" in l and not l.get("transports"):
            rows = arrets_autour(l["lat"], l["lon"])
            l["metro"], l["bus"] = meilleur(rows, {"metro"}), meilleur(rows, {"bus"})
            l["transports"] = bool(l["metro"] or l["bus"])
        l["source"] = adr
        lieux[id_salle] = l
    with open(LIEUX_FICHIER, "w", encoding="utf-8") as f:
        json.dump(lieux, f, ensure_ascii=False)
    return lieux


def adresse_depuis_page(id_salle):
    """Plan B : lit l'adresse sur la page Allociné du cinéma (données structurées, sinon texte)."""
    txt = get(f"{BASE}/seance/salle_gen_csalle={id_salle}.html")
    time.sleep(PAUSE)
    if not txt:
        return None
    m = re.search(r'"streetAddress"\s*:\s*"([^"]+)"[^}]*?"postalCode"\s*:\s*"(\d{5})"', txt)
    if m:
        return htmllib.unescape(f"{m.group(1)} {m.group(2)}")
    texte = htmllib.unescape(re.sub(r"<[^>]+>", " ", txt))
    m = re.search(r"(\d{1,3}(?:\s?(?:bis|ter))?,?\s+(?:[\wÀ-ÿ'’.,\-]+\s+){1,8}?)(750\d{2})\s+Paris", texte)
    if m:
        return re.sub(r"\s+", " ", f"{m.group(1)} {m.group(2)}").strip(" ,")
    return None


def charger_lieux():
    if os.path.exists(LIEUX_FICHIER):
        try:
            with open(LIEUX_FICHIER, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            pass
    return {}


def norm_titre(texte):
    """Titre simplifié pour comparer : minuscules, sans accents, sans (précisions) ni ponctuation."""
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode().lower()
    t = t.replace("&", " and ")
    t = re.sub(r"[\(\[\{][^\)\]\}]*[\)\]\}]", " ", t)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def lire_films(chemin="films.txt"):
    """Lit films.txt : un titre par ligne (# = commentaire)."""
    entrees = []
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8-sig") as f:
            for ligne in f:
                ligne = ligne.split("#", 1)[0].strip()
                if ligne:
                    entrees.append(ligne)
    return entrees


def correspond(entree, film):
    """Un titre de films.txt correspond à un film de la programmation (titre identique,
    ou titre en 2 mots ou plus suivi d'une précision : « Le Mépris » ~ « Le Mépris restauré »)."""
    e, f = norm_titre(entree), norm_titre(film)
    return bool(e and f) and (f == e or (len(e.split()) >= 2 and f.startswith(e + " ")))


def films_suivis(seances, entrees):
    """{titre de films.txt: [séances]} pour les films de ta liste présents dans la programmation."""
    res = {}
    for e in entrees:
        trouvees = [s for s in seances if correspond(e, s["film"])]
        if trouvees:
            res[e] = trouvees
    return res


def genres_de_la_liste(entrees):
    """Genres des films de films.txt, pour suggérer des films similaires.
    Cherche chaque titre sur Allociné une seule fois puis met en cache
    (genres_liste.json). Un film introuvable est mis en cache vide."""
    cache = {}
    if os.path.exists(GENRES_LISTE_FICHIER):
        try:
            with open(GENRES_LISTE_FICHIER, encoding="utf-8") as f:
                charge = json.load(f)
            if isinstance(charge, dict):
                cache = charge
        except ValueError:
            cache = {}
    for e in entrees:
        if e in cache:
            continue
        genres = []
        txt = get(f"{BASE}/_/search/movies/?q=" + urllib.parse.quote(e) + "&limit=5")
        time.sleep(PAUSE)
        try:
            res = json.loads(txt).get("results") or []
        except (ValueError, AttributeError):
            res = []
        for r in res[:5]:
            titre = r.get("title") or r.get("originalTitle") or ""
            if correspond(e, titre):
                genres = extraire_genres(r.get("genre"))
                break
        cache[e] = genres
    with open(GENRES_LISTE_FICHIER, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    return {e: g for e, g in cache.items() if g}


def date_fr(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{JOURS_FR[d.weekday()]} {d.day} {MOIS_FR[d.month - 1]}"


def bloc_film(seances, cinemas):
    """Texte d'alerte pour un film : une ligne par cinéma avec les jours et horaires."""
    lignes = []
    for titre in dict.fromkeys(s["film"] for s in seances):
        lignes.append(f"**{titre}**")
        par_cinema = {}
        for s in seances:
            if s["film"] == titre:
                h = s["heure"] + (" VO" if s["version"] == "VO" else "")
                par_cinema.setdefault(s["cinema"], {}).setdefault(s["date"], []).append(h)
        for cid, jours in par_cinema.items():
            nom = (cinemas.get(cid) or {}).get("nom", cid)
            detail = " · ".join(f"{date_fr(j)} : {', '.join(sorted(h))}" for j, h in sorted(jours.items()))
            lignes.append(f"- {nom} — {detail}")
        lignes.append("")
    return "\n".join(lignes)


def lire_ugc(html):
    """Cinémas listés sur la page UGC illimité : {clé: {nom, cp}}. Lit le texte de la page :
    pour chaque ligne « code postal + ville », le nom est avant (même ligne ou 2 lignes plus haut)."""
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html)
    t = re.sub(r"(?i)<br\s*/?>|</?(p|div|li|ul|a|h\d|span|section|article|strong|b)\b[^>]*>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    lignes = [re.sub(r"\s+", " ", htmllib.unescape(x)).strip() for x in t.splitlines()]
    lignes = [x for x in lignes if x]
    cin = {}
    for i, l in enumerate(lignes):
        m = re.fullmatch(r"(?:(.*?)\s+)?(\d{5})\s+([A-Za-zÀ-ÿ'’\- ]{2,})", l)
        if not m:
            continue
        prefixe, cp = m.group(1), m.group(2)
        nom = prefixe if prefixe else (lignes[i - 2] if i >= 2 else "")
        if not nom or re.search(r"\d{5}", nom):
            continue
        cin[norm_titre(nom) + "|" + cp] = {"nom": nom.strip(" ,"), "cp": cp}
    return cin


def surveiller_ugc(sections):
    """Compare la liste des cinémas UGC illimité avec celle de la veille ; ajoute une alerte si elle change."""
    html = get(UGC_URL)
    if not html:
        print("UGC illimité : page inaccessible, vérification ignorée")
        return
    actuel = lire_ugc(html)
    print(f"UGC illimité : {len(actuel)} cinémas lus sur la page")
    if len(actuel) < 20:
        print("  Lecture douteuse (page changée ou bloquée) : liste non mise à jour")
        return
    ancien = {}
    if os.path.exists(UGC_FICHIER):
        try:
            with open(UGC_FICHIER, encoding="utf-8") as f:
                ancien = json.load(f).get("cinemas", {})
        except ValueError:
            ancien = {}
    if ancien:
        ajoutes = [v for k, v in actuel.items() if k not in ancien]
        retires = [v for k, v in ancien.items() if k not in actuel]
        if len(ajoutes) + len(retires) > 0.3 * len(ancien):
            sections.append(("page UGC illimité modifiée",
                             "### Page des cinémas UGC illimité\n\nLa page a changé de forme : je ne peux pas "
                             f"comparer avec la veille ({len(ajoutes)} ajouts et {len(retires)} retraits apparents). "
                             f"Vérifie la page : {UGC_URL}\n"))
        elif ajoutes or retires:
            txt = "### Cinémas partenaires UGC illimité : changements\n\n"
            for titre, liste in (("Ajoutés", ajoutes), ("Retirés", retires)):
                if liste:
                    txt += f"**{titre}**\n" + "".join(f"- {v['nom']} ({v['cp']})\n" for v in liste) + "\n"
            sections.append(("liste UGC illimité modifiée", txt + f"Source : {UGC_URL}\n"))
    with open(UGC_FICHIER, "w", encoding="utf-8") as f:
        json.dump({"maj": datetime.now().isoformat(timespec="minutes"), "cinemas": actuel}, f, ensure_ascii=False)


def ecrire_etat(statut, message="", details=None):
    """Écrit etat.json (le site affiche un bandeau si la mise à jour a échoué)
    et ajoute une entrée au journal, gardé en mémoire sur 90 exécutions."""
    tz = ZoneInfo("Europe/Paris")
    entree = {"maj": datetime.now(tz).isoformat(timespec="minutes"),
              "statut": statut, "message": message}
    if details:
        entree.update(details)
    with open(ETAT_FICHIER, "w", encoding="utf-8") as f:
        json.dump(entree, f, ensure_ascii=False)
    journal = []
    if os.path.exists(JOURNAL_FICHIER):
        try:
            with open(JOURNAL_FICHIER, encoding="utf-8") as f:
                charge = json.load(f)
            if isinstance(charge, list):
                journal = charge
        except ValueError:
            journal = []
    journal.append(entree)
    with open(JOURNAL_FICHIER, "w", encoding="utf-8") as f:
        json.dump(journal[-90:], f, ensure_ascii=False)

def ecrire_alerte(sections):
    """Écrit le titre et le texte de l'e-mail d'alerte (envoyé ensuite par GitHub)."""
    titre = "Alerte cinéma : " + ", ".join(t for t, _ in sections)
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
    with open("alerte_titre.txt", "w", encoding="utf-8") as f:
        f.write(titre)
    with open("alerte_corps.md", "w", encoding="utf-8") as f:
        f.write((f"@{owner}\n\n" if owner else "") + "\n".join(c for _, c in sections))
    print("Alerte préparée :", titre)


def charger_data():
    if os.path.exists("data.json"):
        try:
            with open("data.json", encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            pass
    return None


def lire_choix():
    """Lit cinemas.txt : une ligne par cinéma, 'CODE  Nom'. Retourne {code: nom}."""
    choix = {}
    if os.path.exists("cinemas.txt"):
        with open("cinemas.txt", encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.split("#", 1)[0].strip()
                if not ligne:
                    continue
                morceaux = ligne.split(None, 1)
                if re.fullmatch(r"[A-Z]\d{4}", morceaux[0]):
                    choix[morceaux[0]] = morceaux[1] if len(morceaux) > 1 else ""
                else:
                    print(f"Ligne ignorée dans cinemas.txt : {ligne!r}")
    return choix


def ecrire_liste(salles):
    """Écrit liste_cinemas.txt : tous les cinémas trouvés, à copier dans cinemas.txt."""
    if not salles:
        return
    with open("liste_cinemas.txt", "w", encoding="utf-8") as f:
        for code, nom in sorted(salles.items(), key=lambda x: x[1].lower()):
            f.write(f"{code}  {nom}\n")


def main():
    tz = ZoneInfo("Europe/Paris")
    aujourdhui = datetime.now(tz).date()
    jours = [(aujourdhui + timedelta(days=i)).isoformat() for i in range(NB_JOURS)]

    ancien_data = charger_data()
    disponibles = decouvrir_salles()
    ecrire_liste(disponibles)
    choisis = lire_choix()
    if choisis:
        salles, filtrer_paris = choisis, False
        print(f"{len(salles)} cinémas choisis dans cinemas.txt")
    else:
        salles, filtrer_paris = disponibles, True
        print(f"cinemas.txt est vide : tous les cinémas de Paris trouvés ({len(salles)})")
    if not salles:
        print("ERREUR : aucun cinéma à traiter (Allociné bloque peut-être les requêtes).")
        ecrire_etat("erreur", "aucun cinéma récupéré (Allociné bloque peut-être les requêtes)")
        sys.exit(1)

    cinemas, toutes = {}, []
    nb_vides = 0
    deja = charger_lieux()
    for id_salle, nom_liste in salles.items():
        infos, s = seances_salle(id_salle, jours[0])
        if not infos.get("adresse"):
            memo = deja.get(id_salle) or {}
            adr = memo.get("source") if "lat" in memo else None
            adr = adr or adresse_depuis_page(id_salle)
            if adr:
                cpm = re.search(r"\b\d{5}\b", adr)
                infos = {**infos, "adresse": adr, "cp": infos.get("cp") or (cpm.group() if cpm else "")}
            else:
                print(f"  Adresse introuvable pour {nom_liste or id_salle}")
        cp = infos.get("cp", "")
        if filtrer_paris and cp and not cp.startswith("75"):
            continue  # hors Paris intra-muros
        for jour in jours[1:]:
            _, plus = seances_salle(id_salle, jour)
            s += plus
        nom = (nom_liste if choisis else infos.get("nom")) or infos.get("nom") or nom_liste or id_salle
        cinemas[id_salle] = {"nom": nom, "adresse": infos.get("adresse", "")}
        # supprime les doublons éventuels
        vus = set()
        for x in s:
            cle = (x["date"], x["heure"], x["film"], x["version"])
            if cle not in vus:
                vus.add(cle)
                toutes.append(x)
        print(f"{nom} : {len(vus)} séances")
        if not vus:
            nb_vides += 1

    if not toutes:
        print("ERREUR : aucune séance récupérée.")
        ecrire_etat("erreur", "aucune séance récupérée")
        sys.exit(1)

    # Moisson douteuse ? On garde la dernière version valide de data.json.
    ancien_nb = len((ancien_data or {}).get("seances") or [])
    if ancien_nb and len(toutes) < 0.3 * ancien_nb:
        print(f"ERREUR : seulement {len(toutes)} séances contre {ancien_nb} la veille : données douteuses, data.json inchangé.")
        ecrire_etat("erreur", f"seulement {len(toutes)} séances contre {ancien_nb} la veille",
                     {"cinemas": len(cinemas), "seances": len(toutes)})
        sys.exit(1)

    # Échec partiel : trop de cinémas sans séance, mais les données restent publiables.
    statut = "ok"
    if nb_vides * 3 > len(cinemas):
        statut = "partiel"
        print(f"Attention : {nb_vides} cinémas sur {len(cinemas)} sans séance")

    toutes.sort(key=lambda x: (x["date"], x["heure"], x["film"]))
    films = {x["film"] for x in toutes}
    affiches = {t: u for t, u in AFFICHES.items() if t in films}
    durees = {t: d for t, d in DUREES.items() if t in films}
    try:
        lieux = enrichir_lieux(cinemas)
    except Exception as e:  # ne jamais bloquer les séances à cause des lieux
        print(f"Lieux : erreur ({e})")
        lieux = {}
    if not os.path.exists(LIEUX_FICHIER):
        with open(LIEUX_FICHIER, "w", encoding="utf-8") as f:
            f.write("{}")
    print(f"Lieux : {sum('lat' in l for l in lieux.values())} cinémas localisés, "
          f"{sum(bool(l.get('metro')) for l in lieux.values())} avec métro, "
          f"{sum(bool(l.get('bus')) for l in lieux.values())} avec bus")

    entrees = lire_films()
    presents = films_suivis(toutes, entrees)
    sections = []
    if ancien_data and presents:
        avant = films_suivis(ancien_data.get("seances", []), entrees)
        nouveaux = [e for e in presents if e not in avant]
        if nouveaux:
            texte = "### Films de ta liste de retour à l'affiche\n\n" + "\n".join(
                bloc_film(presents[e], cinemas) for e in nouveaux)
            sections.append((f"{len(nouveaux)} film(s) de ta liste à l'affiche", texte))
    print(f"Ta liste : {len(entrees)} films, {len(presents)} à l'affiche cette semaine")
    suivis = sorted({s["film"] for ss in presents.values() for s in ss})
    absents = [e for e in entrees if e not in presents]
    genres_liste = {}
    try:
        genres_liste = genres_de_la_liste(entrees)
    except Exception as e:  # la suggestion de films similaires ne doit rien bloquer
        print(f"Genres de la liste : erreur ({e})")
    # Complète avec les genres des films de la liste déjà à l'affiche.
    for e in entrees:
        if e in genres_liste:
            continue
        for t, g in GENRES.items():
            if correspond(e, t):
                genres_liste[e] = g
                break
    genres_affiches = {t: g for t, g in GENRES.items() if t in films}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"maj": datetime.now(tz).isoformat(timespec="minutes"), "jours": jours,
                   "cinemas": cinemas, "seances": toutes,
                   "affiches": affiches, "durees": durees,
                   "suivis": suivis, "absents": absents,
                   "genres": genres_affiches, "genres_liste": genres_liste}, f, ensure_ascii=False)
    print(f"OK : {len(cinemas)} cinémas, {len(toutes)} séances, "
          f"{len(affiches)} affiches, {len(durees)} durées")
    try:
        surveiller_ugc(sections)
    except Exception as e:  # une panne de cette vérification ne doit rien bloquer
        print(f"UGC illimité : erreur ({e})")
    if not os.path.exists(UGC_FICHIER):
        with open(UGC_FICHIER, "w", encoding="utf-8") as f:
            f.write("{}")
    if sections:
        ecrire_alerte(sections)
    message = f"{len(cinemas)} cinémas, {len(toutes)} séances"
    if statut == "partiel":
        message += f" ({nb_vides} cinémas sans séance)"
    ecrire_etat(statut, message, {"cinemas": len(cinemas), "seances": len(toutes)})


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # crash imprévu : le site doit quand même le signaler
        print(f"ERREUR imprévue : {e}")
        try:
            ecrire_etat("erreur", f"crash du script : {e}")
        except Exception:
            pass
        raise
