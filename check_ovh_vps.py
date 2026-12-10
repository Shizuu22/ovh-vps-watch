#!/usr/bin/env python3
"""
Surveille le stock des VPS OVHcloud dans les datacenters français
et envoie une notification (ntfy.sh) dès qu'un VPS est commandable.

Utilise uniquement l'API publique OVH (aucun compte, aucune clé) :
  - GET /order/catalog/public/vps          -> liste des offres
  - GET /vps/order/rule/datacenter         -> stock par datacenter

Variables d'environnement :
  NTFY_TOPIC     (obligatoire pour être alerté) nom secret de votre canal ntfy
  NTFY_SERVER    défaut : https://ntfy.sh
  PLAN_FILTER    mots à chercher dans le nom des offres, séparés par des virgules
                 (défaut : "2027" = toute la gamme VPS 2027)
  DATACENTERS    datacenters à surveiller (défaut : GRA,SBG,RBX,PAR = France)
  OVH_SUBSIDIARY défaut : FR
"""

import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://eu.api.ovh.com/1.0"
SUBSIDIARY = os.environ.get("OVH_SUBSIDIARY", "FR")
PLAN_FILTER = [w.strip().lower() for w in os.environ.get("PLAN_FILTER", "2027").split(",") if w.strip()]
DATACENTERS = {d.strip().upper() for d in os.environ.get("DATACENTERS", "GRA,SBG,RBX,PAR").split(",") if d.strip()}
NTFY_SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
ORDER_URL = "https://www.ovhcloud.com/fr/vps/"

DC_NAMES = {
    "GRA": "Gravelines",
    "SBG": "Strasbourg",
    "RBX": "Roubaix",
    "PAR": "Paris",
}


def get_json(path, params=None):
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "ovh-vps-watch/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def watched_plans(catalog):
    """Offres VPS dont le planCode ou le nom contient un des mots de PLAN_FILTER."""
    plans = []
    for p in catalog.get("plans", []):
        code = p.get("planCode", "")
        name = p.get("invoiceName", "") or code
        haystack = f"{code} {name}".lower()
        if any(w in haystack for w in PLAN_FILTER):
            plans.append((code, name))
    return plans


def is_available(status):
    return bool(status) and status.lower() not in ("out-of-stock", "unavailable", "outofstock")


def check_plan(plan_code):
    """Renvoie la liste des datacenters français disponibles pour cette offre."""
    data = get_json("/vps/order/rule/datacenter", {"ovhSubsidiary": SUBSIDIARY, "planCode": plan_code})
    found = []
    for dc in data.get("datacenters", []):
        short = (dc.get("datacenter") or "").upper()
        code = (dc.get("code") or "").lower()
        in_france = short in DATACENTERS or any(d.lower() in code for d in DATACENTERS)
        if not in_france:
            continue
        linux = dc.get("linuxStatus") or dc.get("status")
        if is_available(linux):
            found.append({
                "dc": short,
                "name": DC_NAMES.get(short, short),
                "days": dc.get("daysBeforeDelivery"),
            })
    return found


def notify(title, message):
    if not NTFY_TOPIC:
        print("NTFY_TOPIC non défini : pas de notification envoyée.")
        return
    req = urllib.request.Request(
        f"{NTFY_SERVER}/{urllib.parse.quote(NTFY_TOPIC)}",
        data=message.encode("utf-8"),
        headers={
            "Title": title.encode("utf-8"),
            "Priority": "urgent",
            "Tags": "rotating_light,fr",
            "Click": ORDER_URL,
            "Actions": f"view, Commander chez OVH, {ORDER_URL}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        print(f"Notification envoyée (HTTP {resp.status}).")


def main():
    catalog = get_json("/order/catalog/public/vps", {"ovhSubsidiary": SUBSIDIARY})
    plans = watched_plans(catalog)

    if not plans:
        all_names = sorted({p.get("invoiceName") or p.get("planCode") for p in catalog.get("plans", [])})
        print(f"Aucune offre ne correspond à PLAN_FILTER={PLAN_FILTER}. Offres existantes :")
        for n in all_names:
            print("  -", n)
        sys.exit(1)

    print(f"Datacenters surveillés : {', '.join(sorted(DATACENTERS))}")
    print(f"{len(plans)} offre(s) surveillée(s).")

    hits = []
    for code, name in plans:
        try:
            dcs = check_plan(code)
        except Exception as e:  # une offre en erreur ne doit pas bloquer les autres
            print(f"  ! {name} ({code}) : erreur {e}")
            continue
        state = ", ".join(f"{d['name']} ({d['dc']})" for d in dcs) if dcs else "rupture"
        print(f"  - {name} ({code}) : {state}")
        for d in dcs:
            hits.append((name, d))

    if hits:
        lines = []
        for name, d in hits:
            delay = f", livraison ~{d['days']} j" if d.get("days") else ""
            lines.append(f"• {name} — {d['name']}{delay}")
        notify("VPS OVH dispo en France !", "\n".join(lines) + "\n\nCommandez vite : " + ORDER_URL)
    else:
        print("Rien de disponible en France pour l'instant.")


if __name__ == "__main__":
    main()
