"""Subcategory rules: Chocolate / Non-chocolate candy / Gum and mints / Mixed candy / Other. enrich.py calls classify() for every product.
Walmart gives the category path on every tile and product page. A candy shelf (Food > Candy > Chocolate) decides first.
The product name decides on brand and season shelves (Candy > Shop by Brand > Kisses, Christmas Candy) and outside candy categories.
classify() returns (group, group_basis); group_basis is the reason, so the user can audit or re-tag."""
import re

GROUPS = ["Chocolate", "Non-chocolate candy", "Gum and mints", "Mixed candy", "Other"]
GUM = r"\b(chewing gum|bubble ?gum|gum|bubble yum|hubba bubba|orbit|trident|dubble bubble)\b"
MINT = r"\b(mints|breath mints?|mint candies|altoids|tic ?tac|breath savers)\b"
CHOC = (r"\b(chocolates?|cocoa|truffles?|fudge|candy bars?|peanut butter cups?|reeses|kit ?kat|kisses|hersheys?|m ?& ?m ?s|snickers|twix|"
        r"milky way|butterfinger|nestle crunch|crunch bar|rolo|milk duds|whoppers|almond joy|mounds|york|heath|krackel|goodbar|take ?5|"
        r"whatchamacallit|lindor|lindt|ghirardelli|ferrero|kinder|russell stover|3 musketeers|100 grand|toblerone|cadbury|godiva|dove promises)\b")
NONCHOC = (r"\b(gumm(y|ies|i)|chewy|chews|hard candy|lollipops?|suckers?|sour|licorice|taffy|jelly beans?|candy canes?|caramels?|"
           r"cotton candy|marshmallows?|gum ?drops?|toffee|rock candy|candy corn|peeps|skittles|starburst|twizzlers|jolly rancher|nerds|"
           r"airheads|hi ?chew|swedish fish|sour patch|haribo|trolli|albanese|red vines|werthers|life ?savers|laffy taffy|now and later|"
           r"mike and ike|jelly belly|good (&|and) plenty|mentos)\b")
MIX = r"\b(variety|assort(ed|ment)|mix(ed)?|sampler|bulk candy)\b"
CANDY_CAT = r"\b(candy|candies|chocolates?|gum|mints?|confection\w*)\b"
OTHER_CAT = (r"\b(baking|frozen|ice cream|breakfast|cereal|beverages?|coffee|dairy|pantry|spreads?|cookies|crackers|chips|popcorn|pretzels|nuts|"
             r"protein|meal|deli|bakery|health|beauty|personal care|household|toys?|home|clothing|pets?|pharmacy|books?|movies|music)\b")


def by_name(name, candy_shelf):
    has = lambda pat: re.search(pat, name)
    if has(GUM): return "Gum and mints", f"Gum and mints: name says '{has(GUM).group(0)}'"
    choc, non = has(CHOC), has(NONCHOC)
    if choc and non and has(MIX): return "Mixed candy", f"Mixed candy: assortment with '{choc.group(0)}' and '{non.group(0)}' (name)"
    if choc: return "Chocolate", f"Chocolate: name says '{choc.group(0)}'"
    if has(MINT): return "Gum and mints", f"Gum and mints: name says '{has(MINT).group(0)}'"
    if non: return "Non-chocolate candy", f"Non-chocolate candy: name says '{non.group(0)}'"
    if candy_shelf or re.search(r"\b(candy|candies)\b", name): return "Mixed candy", "Mixed candy: candy with no type in the name"
    return "Other", "Other: no candy type in the name"


def classify(p):
    name = re.sub(r"['’]", "", (p.get("name") or "").lower())
    cat = p.get("category") or ""
    leaf, low = cat.split(" > ")[-1], cat.lower()
    if cat and re.search(CANDY_CAT, low):
        if re.search(r"\b(gum|mints?|breath)\b", low): return "Gum and mints", f"Gum and mints: Walmart category {leaf}"
        if re.search(r"\bchocolates?\b", low) and not re.search(OTHER_CAT, low): return "Chocolate", f"Chocolate: Walmart category {leaf}"
        if re.search(NONCHOC, low): return "Non-chocolate candy", f"Non-chocolate candy: Walmart category {leaf}"
        if not re.search(OTHER_CAT, low): return by_name(name, True)        # brand, season or bulk shelf: the name decides
    if cat and re.search(OTHER_CAT, low): return "Other", f"Other: Walmart category {leaf}"   # baking, spreads, toys, home and other shelves
    return by_name(name, False)
