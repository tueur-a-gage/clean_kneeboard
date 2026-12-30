"""Mods de kneeboards connus, définis dans config.json : leur nom, le préfixe de leurs cartes,
et si l'utilisateur a choisi de conserver ces cartes."""
from dataclasses import asdict, dataclass

# Clés de config.json : les mods, et l'ancienne liste de préfixes des versions 1.4 et précédentes
CLE_MODS = "mods"
CLE_PREFIXES = "prefixes_conserves"


@dataclass(frozen=True)
class Mod:
    nom: str
    prefixe: str
    actif: bool = False  # ses cartes sont conservées


# Liste écrite dans config.json quand il n'en contient pas. L'utilisateur la modifie ensuite :
# un mod qu'il en retire ne revient pas. Aucun n'est actif d'avance.
MODS_LIVRES = (
    Mod("Minsky Day", "04_AD_Day"),
    Mod("Minsky Night", "04_AD_Night"),
)


def prefixes_actifs(mods):
    return [mod.prefixe for mod in mods if mod.actif]


# Le mod décrit par un élément de la liste « mods », ou None s'il est mal saisi.
# « actif » peut manquer : le mod est alors connu, mais pas conservé.
def lire_mod(element):
    if not isinstance(element, dict):
        return None
    nom, prefixe, actif = element.get("nom"), element.get("prefixe"), element.get("actif", False)
    if not (isinstance(nom, str) and nom.strip() and isinstance(prefixe, str) and prefixe.strip()
            and isinstance(actif, bool)):
        return None
    return Mod(nom.strip(), prefixe.strip(), actif)


# Renvoie les mods bien saisis, et le problème des autres (vide si tout va bien)
def lire_mods(elements):
    mods = [lire_mod(element) for element in elements]
    invalides = [str(numero) for numero, mod in enumerate(mods, 1) if mod is None]
    erreur = ""
    if invalides:
        erreur = (f"config.json : dans « {CLE_MODS} », élément(s) {', '.join(invalides)} ignoré(s). Un mod a un "
                  "« nom » et un « prefixe » entre guillemets, et « actif » vaut true ou false.")
    return [mod for mod in mods if mod], erreur


# Renvoie le contenu de config.json avec la liste des mods, et le problème qui empêche de
# l'écrire tel quel (vide si tout va bien). La liste livrée est ajoutée si elle manque. Les anciens
# préfixes y sont reportés : ils activent leur mod, ou en deviennent un s'il n'est pas connu.
def convertir(contenu):
    elements, erreurs = contenu.get(CLE_MODS), []
    if not isinstance(elements, list):
        if CLE_MODS in contenu:
            erreurs.append(f"config.json : « {CLE_MODS} » doit être une liste entre crochets.")
        elements = [asdict(mod) for mod in MODS_LIVRES]
    elements = list(elements)

    prefixes = contenu.get(CLE_PREFIXES, [])
    if not isinstance(prefixes, list):
        erreurs.append(f"config.json : « {CLE_PREFIXES} » doit être une liste entre crochets.")
        prefixes = []
    valides = [p.strip() for p in prefixes if isinstance(p, str) and p.strip()]
    if len(valides) < len(prefixes):
        erreurs.append(f"config.json : « {CLE_PREFIXES} » contient un préfixe vide "
                       "ou qui n'est pas un texte entre guillemets.")
    for prefixe in valides:
        connu = False
        for i, element in enumerate(elements):
            mod = lire_mod(element)
            if mod and mod.prefixe.lower() == prefixe.lower():
                elements[i] = {**element, "actif": True}
                connu = True
        if not connu:
            elements.append(asdict(Mod(prefixe, prefixe, True)))

    converti = {cle: valeur for cle, valeur in contenu.items() if cle != CLE_PREFIXES}
    return {**converti, CLE_MODS: elements}, " ".join(erreurs)


# La liste de config.json où l'état de ce mod est à jour. Les autres éléments, même mal saisis,
# ne changent pas. Un mod absent de la liste y est ajouté.
def modifier_mod(elements, mod):
    def est_ce_mod(element):
        lu = lire_mod(element)
        return lu and (lu.nom, lu.prefixe) == (mod.nom, mod.prefixe)

    if not any(est_ce_mod(element) for element in elements):
        return [*elements, asdict(mod)]
    return [{**element, "actif": mod.actif} if est_ce_mod(element) else element for element in elements]
