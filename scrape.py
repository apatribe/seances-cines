"""Récupère les séances des cinémas parisiens (Allociné) et écrit data.json."""
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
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


def get(url):
    for essai in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code} : {url}")
            if e.code == 404:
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
        sys.exit(1)

    cinemas, toutes = {}, []
    for id_salle, nom_liste in salles.items():
        infos, s = seances_salle(id_salle, jours[0])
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

    if not toutes:
        print("ERREUR : aucune séance récupérée.")
        sys.exit(1)

    toutes.sort(key=lambda x: (x["date"], x["heure"], x["film"]))
    films = {x["film"] for x in toutes}
    affiches = {t: u for t, u in AFFICHES.items() if t in films}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"maj": datetime.now(tz).isoformat(timespec="minutes"), "jours": jours,
                   "cinemas": cinemas, "seances": toutes,
                   "affiches": affiches}, f, ensure_ascii=False)
    print(f"OK : {len(cinemas)} cinémas, {len(toutes)} séances, {len(affiches)} affiches")


if __name__ == "__main__":
    main()
