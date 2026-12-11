import argparse
import json
import os
import sys
from pathlib import Path


# ==================================================
# 1. TRANSPORTLAAG - OFFLINE EN LIVE DATA INLADEN
# ==================================================

def laad_lokaal(input_pad=Path("input.json")):
    resultaat = {
        "source": "offline",
        "data_type": "synthetic",
        "status": None,
        "ok": False,
        "error": None
    }

    try:
        ruwe_tekst = input_pad.read_text(
            encoding="utf-8"
        )
    except FileNotFoundError:
        resultaat["error"] = "FILE_NOT_FOUND"
        return resultaat
    except OSError:
        resultaat["error"] = "FILE_READ_ERROR"
        return resultaat
    except UnicodeError:
        resultaat["error"] = "ENCODING_ERROR"
        return resultaat

    resultaat["raw"] = ruwe_tekst

    try:
        resultaat["items"] = json.loads(ruwe_tekst)
    except json.JSONDecodeError:
        resultaat["error"] = "SYNTAX_JSON"
        return resultaat

    resultaat["ok"] = True
    return resultaat


def laad_live(endpoint, params=None):
    import requests

    resultaat = {
        "source": "live",
        "data_type": "testdata",
        "status": None,
        "ok": False,
        "error": None
    }

    base_url = os.getenv("P04_BASE_URL", "https://jsonplaceholder.typicode.com")
    url = base_url.rstrip("/") + endpoint

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )
    except requests.exceptions.Timeout:
        resultaat["error"] = "TIMEOUT"
        return resultaat
    except requests.exceptions.ConnectionError:
        resultaat["error"] = "CONNECTION_ERROR"
        return resultaat
    except requests.exceptions.RequestException:
        resultaat["error"] = "REQUEST_ERROR"
        return resultaat

    resultaat["status"] = response.status_code
    resultaat["raw"] = response.text

    if response.status_code == 404:
        resultaat["error"] = "STATUS_404"
        return resultaat

    if response.status_code != 200:
        resultaat["error"] = "STATUS_ERROR"
        return resultaat

    try:
        resultaat["items"] = response.json()
    except requests.exceptions.JSONDecodeError:
        resultaat["error"] = "SYNTAX_JSON"
        return resultaat

    resultaat["ok"] = True
    return resultaat


# ==================================================
# 2. VALIDATIELAAG - DATACONTRACT CONTROLEREN
# ==================================================

def geldig_artikel(check_berichten):

    if not isinstance(check_berichten, list):
        print("FOUT: De data is geen lijst.")
        return False

    for item in check_berichten:

        if not isinstance(item, dict):
            print("FOUT: Item is geen dictionary.")
            return False

        if (
            "id" not in item
            or "userId" not in item
            or "title" not in item
            or "body" not in item
        ):
            print("FOUT: Verplichte sleutels ontbreken.")
            return False

        if (
            type(item["id"]) is not int
            or type(item["userId"]) is not int
            or type(item["title"]) is not str
            or type(item["body"]) is not str
        ):
            print("FOUT: Verkeerd datatype.")
            return False

        if item["id"] <= 0 or item["userId"] <= 0:
            print("FOUT: id en userId moeten positief zijn.")
            return False

        if (
            item["title"].strip() == ""
            or item["body"].strip() == ""
        ):
            print("FOUT: title en body mogen niet leeg zijn.")
            return False

    return True


# ==================================================
# 3. VERWERKINGSLAAG - CLASSIFICEREN EN TELLEN
# ==================================================

def categorieer(tekst):

    tekst = tekst.strip().lower()

    if "levering" in tekst and "factuur" in tekst:
        return "handmatig"
    elif "factuur" in tekst:
        return "factuur"
    elif "levering" in tekst:
        return "levering"
    else:
        return "overig"


def maak_bericht_overzicht(lijst_berichten):

    overzicht = []

    for item in lijst_berichten:
        overzicht.append({
            "id": item["id"],
            "categorie": categorieer(item["body"])
        })

    return overzicht


def tel_categorie(geclassificeerde_berichten):

    telling = {}

    for item in geclassificeerde_berichten:
        indeling = item["categorie"]
        telling[indeling] = telling.get(indeling, 0) + 1

    return telling


# ==================================================
# C4. TWEE MARKDOWN-PRESENTATIES VAN HETZELFDE RESULTAAT
# ==================================================

def maak_markdown_briefings(resultaat):
    """Geef een managementbriefing en een compacte briefing terug."""
    if resultaat["ok"] is not True:
        raise ValueError("Geen briefing voor een mislukte verwerking.")

    te_beoordelen = [
        bericht
        for bericht in resultaat["berichten"]
        if bericht["categorie"] in {"handmatig", "overig"}
    ]
    regels_met_ids = [
        f"- ID {bericht['id']} — {bericht['categorie']}"
        for bericht in te_beoordelen
    ]

    if te_beoordelen:
        vervolgstap = (
            "Laat een klantenservicemedewerker demo-triage uitvoeren. "
            f"Aantal te beoordelen berichten: {len(te_beoordelen)}. "
            "Bij deze testdata is geen klantactie nodig."
        )
    else:
        regels_met_ids = ["Geen berichten geselecteerd voor menselijke beoordeling."]
        vervolgstap = "Voor deze testdata is geen menselijke beoordeling nodig."

    totaal = f"Er zijn {resultaat['aantal_berichten']} berichten verwerkt."
    bronregels = [
        f"- Bronmodus: {resultaat['source']}",
        f"- Datatype: {resultaat['data_type']}",
        "- Verwerkingsstatus: geslaagd",
    ]
    tellingen = resultaat["aantallen"]
    tabelrijen = [f"| {categorie} | {aantal} |" for categorie, aantal in tellingen.items()]
    telregels = [f"- {categorie}: {aantal}" for categorie, aantal in tellingen.items()]
    if not tellingen:
        telregels = ["Geen categorieën met verwerkte berichten."]

    managementregels = [
        "# Operationele managementbriefing",
        "",
        "## Samenvatting",
        "",
        totaal,
        "",
        *bronregels,
        "",
        "## Menselijke vervolgstap",
        "",
        vervolgstap,
        "",
        "## Berichten voor menselijke beoordeling",
        "",
        *regels_met_ids,
        "",
        "## Aantallen per categorie",
        "",
    ]
    if tellingen:
        managementregels.extend(["| Categorie | Aantal |", "| --- | ---: |", *tabelrijen])
    else:
        managementregels.extend(telregels)

    compacte_regels = [
        "# Compacte briefing",
        "",
        totaal,
        "",
        *bronregels,
        "",
        "## Aantallen per categorie",
        "",
        *telregels,
        "",
        "## Berichten voor menselijke beoordeling",
        "",
        *regels_met_ids,
        "",
        "## Menselijke vervolgstap",
        "",
        vervolgstap,
    ]

    return "\n".join(managementregels) + "\n", "\n".join(compacte_regels) + "\n"


# ==================================================
# 4. GEMEENSCHAPPELIJKE PIPELINE
# ==================================================

def run(bron, bestandsnaam, endpoint="/posts", params=None, *, input_pad=Path("input.json")):

    # Stap 1: Expliciet een databron kiezen.

    if bron == "offline":
        geladen = laad_lokaal(input_pad)

    elif bron == "live":
        geladen = laad_live(endpoint, params)

    else:
        raise ValueError("Onbekende bron")


    # Stap 2: Metadata overnemen.

    resultaat = {
        "source": geladen["source"],
        "data_type": geladen["data_type"],
        "status": geladen["status"],
        "ok": geladen["ok"],
        "error": geladen["error"]
    }


    # Stap 3: Alleen verwerken bij succesvol inladen.

    if geladen["ok"]:

        berichten = geladen["items"]

        if not geldig_artikel(berichten):

            resultaat["ok"] = False
            resultaat["error"] = "CONTRACT_SHAPE"

        else:

            # Extra inhoudscontrole voor een gefilterde API.

            if bron == "live" and params is not None:

                verwachte_user = params.get("userId")

                if verwachte_user is not None:

                    for item in berichten:

                        if item["userId"] != verwachte_user:
                            resultaat["ok"] = False
                            resultaat["error"] = "CONTENT_ERROR"
                            break


            # Dezelfde verwerking voor beide bronnen.

            if resultaat["ok"]:

                overzicht = maak_bericht_overzicht(berichten)
                aantallen = tel_categorie(overzicht)

                if sum(aantallen.values()) != len(berichten):

                    resultaat["ok"] = False
                    resultaat["error"] = "COUNT_ERROR"

                else:

                    resultaat["aantal_berichten"] = len(berichten)
                    resultaat["aantallen"] = aantallen
                    resultaat["berichten"] = overzicht


    # Stap 4: Outputmap aanmaken.

    output_map = Path("output")
    output_map.mkdir(exist_ok=True)


    # Stap 5: Ruwe input afzonderlijk bewaren.

    if "raw" in geladen:

        ruw_pad = output_map / (bestandsnaam + "_raw.txt")

        ruw_pad.write_text(
            geladen["raw"],
            encoding="utf-8"
        )


    # Stap 6: Succesresultaat of foutmetadata bewaren.

    output_pad = output_map / (bestandsnaam + ".json")

    output_pad.write_text(
        json.dumps(
            resultaat,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


    # Stap 7: Werkelijke uitvoer tonen in de terminal.

    print()
    print("RUN:", bestandsnaam)
    print(json.dumps(resultaat, indent=4, ensure_ascii=False))
    print("Bestand:", output_pad)

    return resultaat


# ==================================================
# 5. I4 - ÉÉN RUN MET EEN EIGEN UITVOERNAAM
# ==================================================

def main():
    parser = argparse.ArgumentParser(description="Voer één I4-briefingproef uit.")
    standaard_bron = os.getenv("P04_MODE", "offline")
    parser.add_argument("bron", nargs="?", choices=("offline", "live"), default=standaard_bron)
    parser.add_argument("naam", help="Nieuwe uitvoernaam zonder extensie")
    parser.add_argument("--input", type=Path, help="Lokaal JSON-bestand (standaard input.json)")
    parser.add_argument("--endpoint", help="Live API-pad (standaard /posts)")
    argumenten = sys.argv[1:]
    if not argumenten:
        try:
            bron = input(f"Bron [offline/live, standaard {standaard_bron}]: ").strip().lower() or standaard_bron
            if bron not in ("offline", "live"):
                parser.error("Kies offline of live.")
            naam = input("Nieuwe uitvoernaam zonder extensie: ").strip()
            argumenten = [bron, naam]

            if bron == "offline":
                invoer = input("JSON-bestand [standaard input.json]: ").strip()
                if invoer:
                    argumenten.extend(["--input", invoer])
            else:
                endpoint = input("API-pad [standaard /posts]: ").strip()
                if endpoint:
                    argumenten.extend(["--endpoint", endpoint])
        except EOFError:
            parser.error("Geef bron en naam als argumenten wanneer invoer via de terminal ontbreekt.")

    args = parser.parse_args(argumenten)
    if args.bron not in ("offline", "live"):
        parser.error("P04_MODE moet offline of live zijn.")

    if not args.naam or any(not (teken.isalnum() or teken in "-_") for teken in args.naam):
        parser.error("Gebruik alleen letters, cijfers, koppeltekens of underscores in de naam.")
    if args.bron == "live" and args.input is not None:
        parser.error("--input hoort bij offline.")
    if args.bron == "offline" and args.endpoint is not None:
        parser.error("--endpoint hoort bij live.")
    if args.endpoint is not None and not args.endpoint.startswith("/"):
        parser.error("Het endpoint moet met / beginnen.")

    output_map = Path("output")
    briefing_pad = output_map / f"{args.naam}.md"
    uitvoerpaden = (
        briefing_pad,
        output_map / f"{args.naam}.json",
        output_map / f"{args.naam}_raw.txt",
    )
    for pad in uitvoerpaden:
        if pad.exists() or pad.is_symlink():
            parser.error(f"{pad} bestaat al. Kies een nieuwe uitvoernaam.")

    endpoint = args.endpoint or "/posts"
    params = {"userId": 1} if args.bron == "live" and endpoint == "/posts" else None
    resultaat = run(
        args.bron,
        args.naam,
        endpoint,
        params,
        input_pad=args.input or Path("input.json"),
    )
    if resultaat["ok"] is not True:
        print(f"Geen nieuwe briefing aangemaakt: {briefing_pad}")
        return 1

    briefing, _ = maak_markdown_briefings(resultaat)
    with briefing_pad.open("x", encoding="utf-8") as bestand:
        bestand.write(briefing)
    print(f"Geschreven: {briefing_pad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())