"""Subcategory rules: Care / Styling / Other. enrich.py calls classify() for every product.
A product page's Amazon category path decides first; the product name decides for products whose page was not read.
classify() returns (group, group_basis); group_basis is the reason, so the user can audit or re-tag."""
import re

DRY = r"\bdry shampoo"
HEAT = r"heat[- ]?protect|thermal protect|heat (styling )?spray|heat shield"
LEAVE_IN = r"\bleave[- ]?in\b"
COLOUR = r"\b(hair dye|dye(?![- ]free)|permanent (hair )?colou?r|hair colou?r( kit)?|bleach|lightener|developer|root touch|hair chalk|semi[- ]permanent)\b"
COLOUR_CARE = r"\b(shampoo|conditioner|mask|masque)\b"   # colour-care shampoos and colour-depositing masks are Care
STYLING = (r"\b(gel|hair ?spray|texturi[sz]ing spray|texture spray|sea salt spray|mousse|wax|paste|pomade|clay|putty|"
           r"styling cream|curl cream|curl defin\w*|defining cream|edge control|setting spray|volumi[sz]ing spray|texture powder|styling powder|blow[- ]?dry (spray|primer|lotion|cream))\b")
STYLING_WEAK = r"\b(cream|foam|powder|frizz|volumi[sz]er|styling)\b"   # only when no Care word is in the name
CARE = (r"\b(shampoo|conditioner|co-?wash|mask|masque|treatment|leave[- ]in|hair oil|oil|serum|scalp|bond (repair|builder|maintenance)|"
        r"reconstructor|detangl\w*|hair growth|hair loss|thinning hair)\b")
OTHER = r"\b(brush(es)?|dryer|straightener|flat iron|curling (iron|wand)|clips?|scrunchies?|headbands?|bonnet|wigs?|extensions?|rollers?|clippers?|trimmer|chews|gummies|capsules|tablets|softgels|supplement)\b"

def by_category(cat, name):
    parts = cat.split(" > "); leaf = parts[-1]; sub = " > ".join(parts[2:]) if len(parts) > 2 else cat
    has = lambda pat: re.search(pat, name)
    if has(DRY): return "Styling", "Styling: name says 'dry shampoo'"
    if has(r"\b(chews|gummies|capsules|tablets|softgels|supplement)\b"): return "Other", "Other: ingestible supplement (name)"
    if "Hair Coloring Products" in cat:
        if has(COLOUR_CARE) and not has(r"\bdye\b"): return "Care", f"Care: colour-care or colour-depositing product (Amazon category {leaf})"
        return "Other", f"Other: colour (Amazon category {leaf})"
    if "Hair Perms, Relaxers" in cat: return "Other", f"Other: form (Amazon category {leaf})"
    if any(s in cat for s in ("Styling Tools & Appliances", "Hair Accessories", "Hair Cutting Tools", "Hair Extensions, Wigs")):
        return "Other", f"Other: tool or accessory (Amazon category {leaf})"
    if "Styling Products" in cat:
        if leaf == "Serums" and not has(HEAT): return "Care", "Care: serum without heat protection (Amazon category Styling Products > Serums)"
        return "Styling", f"Styling: Amazon category {sub}"
    if "Shampoo & Conditioner" in cat or (leaf == "Shampoo" and "Bathing" in cat): return "Care", f"Care: Amazon category {leaf}"
    if any(s in cat for s in ("Hair Masks", "Hair Treatment Oils", "Scalp Treatments", "Detanglers", "Hair Loss Products", "Sets & Kits")):
        return "Care", f"Care: Amazon category {sub}"
    return None

def by_name(name):
    has = lambda pat: re.search(pat, name)
    if has(DRY): return "Styling", "Styling: name says 'dry shampoo'"
    if has(LEAVE_IN): return "Care", "Care: name says 'leave-in'"
    if has(HEAT): return "Styling", "Styling: name says heat protection"
    if has(COLOUR) and (not has(COLOUR_CARE) or has(r"\bdye\b(?![- ]free)")): return "Other", f"Other: colour (name says '{has(COLOUR).group(0)}')"
    if has(OTHER): return "Other", f"Other: tool, accessory or supplement (name says '{has(OTHER).group(0)}')"
    if has(STYLING): return "Styling", f"Styling: name says '{has(STYLING).group(0)}'"
    if has(CARE): return "Care", f"Care: name says '{has(CARE).group(0)}'"
    if has(STYLING_WEAK): return "Styling", f"Styling: name says '{has(STYLING_WEAK).group(0)}'"
    return "Other", "Other: no Care or Styling product type in the name"

def classify(p):
    name, cat = (p.get("name") or "").lower(), p.get("category") or ""
    return (cat and by_category(cat, name)) or by_name(name)
