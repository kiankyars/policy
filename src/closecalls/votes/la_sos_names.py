"""Louisiana: which government a proposition belongs to, read from the short titles of the Secretary of State.

The words before the dashes name the government, in ever-changing abbreviations: "8th Wd. Fire Prot. Dist. No. 1",
"FPD#1 of Wd 8", "Ward Eight Fire Protection Dist. No. One". government() turns all of them into one name, so that a
district's votes can be followed through the years. Used by la_sos.py.
"""
from __future__ import annotations

import re

_UNITS = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
          "eighteen nineteen").split()
_WORDS = {w: i for i, w in enumerate(_UNITS, 1)}
for _t, _n in (("twenty", 20), ("thirty", 30), ("forty", 40), ("fifty", 50), ("sixty", 60)):
    _WORDS[_t] = _n
    _WORDS |= {f"{_t}{gap}{u}": _n + i for i, u in enumerate(_UNITS[:9], 1) for gap in "- "}
_ORDINALS = {w: i for i, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh".split(), 1)}
_ORDINALS["forth"] = 4
_WORDNUM = "|".join(sorted(_WORDS, key=len, reverse=True))

_D = r"(?:D(?:is(?:t(?:r?ict|rtict|rit)?|rtict|rict)?|st|t|s)?\b\.?)"          # "District" in any of its shortenings
_SVC = r"(?:S(?:er(?:v(?:ice)?)?|vc|rv|rvc|ev|evice)?\b\.?)"
_EXPAND = [(re.compile(p), r) for p, r in [
    (r"\bP ?/ ?[Ww]\b-?|\bPW(?=[A-Z]{2}\b)|\bPW\b-? ?|\bP W\b|\bParish ?-?wide\b", "Parishwide "),
    (r"\bW(?:ar)?d\.? ?-?(?:[Ww]ide|w)\b|\bWdw(?:ide)?\b|\bWd ?W\b|\bWards? ?wide\b|\bW/W\b|\bWW(?= ?Sch)|\bWard Ward ?[Ww]ide\b", "Wardwide"),
    (r"\bWSD\b", "Wardwide School District"),
    (r"\bNumber\b|\bNum\b\.?|\bNos?\b\.?(?=[ #]*[\dA-Z]\b|[ #]*\d)|#", "No."),
    # initials and whole phrases
    (r"\bDDD\b|\bD(?:own)?to?wn(?:to)?w?n?\.? ?Dev(?:el(?:op(?:ment)?)?)?\b\.? ?" + _D + r"?", "Downtown Development District"),
    (r"\b(?:E|Economic) & (?:I|Industrial) DD\b", "Economic and Industrial Development District"),
    (r"\bL(?:aw|\.)? ?Enf(?:or(?:ce(?:ment)?)?)?\b\.? ?(?:Sub-? ?" + _D + r"|S\. ?D\.|Subdist\b\.?)(?=[ /]|$)", "Law Enforcement Sub-District"),
    (r"\bLED\b|\bLaw Enf(?:orce(?:ment)?)?\b\.? ?" + _D + r"(?=[ /,(]|$)|\bLaw Enforcement(?=$)", "Law Enforcement District"),
    (r"\bJud(?:icial)?\b\.? Enf(?:orce(?:ment)?)?\b\.? ?" + _D, "Judicial Enforcement District"),
    (r"\b(?:Vol(?:unteer)?\b\.? )?(?:F\. ?P\. ?D\.?|FPD|Fire PD|FD|VFD)(?![a-z])|\bF\.? ?P\.? " + _D, "Fire Protection District"),
    (r"\b(?:Vol(?:unteer)?\b\.? )?F(?:ire|\.)\.? ?(?:P(?:r(?:o(?:t(?:ect(?:ion)?)?|ection)?|t)?)?\b\.? ?)?" + _D
     + r"(?![a-z])", "Fire Protection District"),
    (r"\bFire Pro(?:t(?:ect(?:ions?)?)?)?\b\.?(?! District)|\bFire(?=$| No\.)|\bVolunteer(?=$)", "Fire Protection District"),
    (r"\bCGDD\b", "Consolidated Gravity Drainage District"),
    (r"\bG(?:rav(?:ity)?)?\b\.? ?-?(?=Sub)", ""),
    (r"\bG\.? ?D\.? ?D(?![a-z])\.?|\bGD " + _D + r"|\bGrav(?:ity)?\b\.? ?(?:D\. ?D\.|DD|D(?:r(?:ai)?n?(?:age)?)?\b\.? ?" + _D
     + r"?)(?![a-z])", "Gravity Drainage District"),
    (r"\bSub-? ?(?:D\. ?D\.|D(?:rai?n(?:age)?)\b\.? ?" + _D + r"?)(?![a-z])", "Sub-Drainage District"),
    (r"\bSub-? ?R(?:oa)?d\b\.? ?" + _D + r"?(?![a-z])", "Sub-Road District"),
    (r"\bSub-? ?D(?:is|)t(?:rict)?\b\.?|\bSub-? ?D\b\.?", "Sub-District"),
    (r"\bD\. ?D(?![a-z])\.?|\bD\. " + _D + r"|\bDD(?![a-z])|\bDr(?:ai)?n?(?:age)?\b\.? ?" + _D + r"(?![a-z])", "Drainage District"),
    (r"\bHSD\b|\bHosp(?:ital)?\b\.? ?(?:S\.? ?D(?![a-z])\.?|(?:" + _SVC + r" ?)?" + _D + r"(?![a-z]))|\bHosp(?:ital)?\b\.? " + _SVC + r"(?=\.? ?(?:Dist|No\.|$))",
     "Hospital Service District"),
    (r"\bCSD(?![a-z])|\bCons?\.? SD\b", "Consolidated School District"),
    (r"\bS\. ?D\.|\bSD(?![a-z])|\bSch(?:l|ool)?s?\b\.? ?(?:Bd\. ?|Board )?" + _D + r"(?![a-z])", "School District"),
    (r"\bCons?(?:ol(?:id(?:ated)?)?)?\b\.?(?= )", "Consolidated"),
    (r"\bSp(?:ec|c)(?:ial)?\b\.?", "Special"),
    (r"\bAmb(?:u(?:lance)?)?\b\.?[- ]?(?:" + _SVC + r"[- ]?)?(?:" + _D + r")?(?![a-z])|\bASD\b", "Ambulance Service District"),
    (r"\bWater (?:&|and) Sewer(?:age)? Com(?:m(?:ission)?)?\b\.?", "Water and Sewer Commission"),
    (r"\bWW? ?D(?![a-z])|\b(?:W(?:a?t(?:er|r)?)?\.? ?[Ww]o?r?w?r?ks?|Wtw|Waterw(?:or)?ks?)\b\.? ?" + _D + r"?|\bWW (?=D)" + _D,
     "Waterworks District"),
    (r"\bWater " + _D, "Water District"),
    (r"\bSew(?:er(?:age)?)?\b\.? ?" + _D + r"(?![a-z])|\bSewer(?=$)", "Sewerage District"),
    (r"\bGarba(?:r)?ge (?:Serv(?:ice)?\b\.? |Disp\b\.? )?" + _D, "Garbage District"),
    (r"\bR(?:oa)?d\b\.? Light(?:ing)?\b\.? ?" + _D + r"?(?![a-z])", "Road Lighting District"),
    (r"\bLight(?:ing)?\b\.? ?" + _D + r"(?![a-z])|\bLight\.(?= No\.)", "Lighting District"),
    (r"\bRD(?![a-z])|\bR(?:oa)?d\b\.? ?" + _D + r"(?![a-z])", "Road District"),
    (r"\bRec(?:re?at?(?:ion|on)?)?\b\.? ?(?:" + _D + r"(?![a-z])|(?=No\.))", "Recreation District "),
    (r"\bCom(?:m(?:unications?)?)?\b\.? ?" + _D + r"(?![a-z])|\bCommuni\. " + _D, "Communications District"),
    (r"\bMosq(?:uito)?\b\.? (?:Con(?:trol)?|Consolidated)\b\.? " + _D, "Mosquito Control District"),
    (r"\bMosq(?:uito)?\b\.? Abat(?:e(?:ment)?)?\b\.? ?(?:" + _D + r")?(?![a-z])", "Mosquito Abatement District"),
    (r"\bAssess(?:ment)?\b\.? " + _D, "Assessment District"), (r"\bSpecial Taxing " + _D, "Special Taxing District"),
    (r"\bSales ?Tax " + _D + r"|\bSalesTax ?" + _D, "Sales Tax District"),
    (r"\bSubdiv(?:ision)?\b\.?|\bSubd(?:v)?\b\.?|\bSub-Division\b|\bSub\b\.?(?= )", "Subdivision"),
    (r"\bC(?:r|rim|rime)\b\.? ?P(?:rev(?:en(?:t(?:ion)?)?)?|rv(?:ntn)?)\b\.?", "Crime Prevention"),
    (r"\bN(?:eigh(?:bor(?:hood)?)?|br?hd)\b\.?", "Neighborhood"),
    (r"\bI(?:mp(?:rov(?:e(?:ment)?)?|r?v?)?)?\b\.?(?= ?(?:" + _D + r"(?![a-z])|&|and|$))", "Improvement"),
    (r"\bSec(?:ur(?:ity)?)?\b\.?", "Security"),
    (r"\bDev(?:el(?:op(?:ment)?)?)?\b\.?(?= ?" + _D + r"(?![a-z]))", "Development"),
    (r"\bEcon(?:om(?:ic)?)?\b\.?", "Economic"),
    (r"\bInd(?:us(?:t(?:rial)?)?)?\b\.?(?= )", "Industrial"),
    (_D + r"(?=(?: No\.| \d| of\b| ?$| ?\(|,| Prop| [A-Z]\b|/))", "District"),
    (r"\bW(?:ar)?ds?\b\.?|\bWrds\b\.?|\bW(?=[- ]?\d)", "Ward"),
]]

# Place names the state shortens, spelled out so that one district keeps one name through the years.
_NAMES = [(re.compile(p), r) for p, r in [
    (r"\bN\. ?W\.|\bNW\b", "Northwest"), (r"\bN\. ?E\.|\bNE\b", "Northeast"), (r"\bS\. ?W\.|\bSW\b", "Southwest"),
    (r"\bN\. ?O\b\.?", "New Orleans"), (r"\bE\b\.?(?= ?(?:[A-Z][a-z]|STLN|MRHS))", "East "),
    (r"\bW\b\.?(?= ?(?:[A-Z][a-z]|VRNN|ASCN))", "West "), (r"\bN\b\.?(?= ?(?:[A-Z][a-z]|LAFX))", "North "),
    (r"\bS\b\.?(?= ?(?:[A-Z][a-z]|BEAU|\d+(?:st|nd)))|\bSo\.(?= )", "South "), (r"\bBk\b\.?", "Bank"), (r"\bCen(?:t)?\b\.", "Central"),
    (r"\bP(?:ar|sh)\b\.?|\bP\.(?= Comm)", "Parish"), (r"\bAsc(?:n)?\b\.?|\bASCN\b", "Ascension"),
    (r"\bLafx\b\.?|\bLAFX\b|\bLaf\b\.", "Lafourche"), (r"\bSTLN\b|\bSt\. Land\b\.?", "St. Landry"), (r"\bVRML\b", "Vermilion"),
    (r"\bCALC-CAMN\b", "Calcasieu-Cameron"), (r"\bCamn\b\.?", "Cameron"),
    (r"\bAcad-Evng\b|\bAcadia-Evang\b\.?|\bAcadia & Evangeline\b", "Acadia-Evangeline"), (r"\bMRHS\b", "Morehouse"),
    (r"\bOuach\b\.?", "Ouachita"), (r"\bBSSR\b|\bBoss\b\.", "Bossier"), (r"\bFrmvl\b\.?", "Farmerville"), (r"\bEBR\b", "East Baton Rouge"),
    (r"\bWbr\b", "West Baton Rouge"), (r"\bJeff\b\.?", "Jefferson"), (r"\bL(?:k|ke)\b\.?", "Lake"), (r"\bPk\b\.?", "Park"),
    (r"\bR(?:vr|iv)\b\.?", "River"), (r"\bHwy\b\.?", "Highway"), (r"\bMet\b\.", "Metairie"), (r"\bPLQM\b|\bPlaq(?:u)?\b\.?", "Plaquemine"),
    (r"\bB ?Mallet\b|\bBayou M\.", "Bayou Mallet"), (r"\bNez\b\.?", "Nezpique"), (r"\bHurst\b\.", "Hurstville"), (r"\bEst\b\.?", "Estates"),
    (r"\bConc\b\.", "Concord"), (r"\bBnvl\b|\bBien\b\.", "Bienville"), (r"\bFel\b\.", "Feliciana"), (r"\bV(?:RNN|rnn|ern)\b\.?", "Vernon"),
    (r"\bBEAU\b", "Beauregard"), (r"\bTRBN\b", "Terrebonne"), (r"\bIBVL\b", "Iberville"), (r"\bCLBN\b", "Claiborne"),
    (r"\bEVNG\b|\bEvang\b\.", "Evangeline"), (r"\bFRNK\b|\bF\. P\.(?= School)", "Franklin"), (r"\bMDSN\b", "Madison"), (r"\bUn\b\.", "Union"),
    (r"\bRd\b\.", "Road"), (r"\bCro\b", "Croche"), (r"\bCrouche\b", "Croche"), (r"\bLongpoint\b", "Long Point"),
    (r"\bRigollette\b", "Rigolette"), (r"\bDurald\b", "Duralde"), (r"\bTamm?\b\.?", "Tammany"), (r"\bWash\b\.", "Washington"),
    (r"\bWeb\b\.", "Webster"), (r"\bAvoy\b\.", "Avoyelles"), (r"\bGeorgetwn\b\.?", "Georgetown"), (r"\bCrossrds\b\.?", "Crossroads"),
    (r"\bLake Oak\b", "Lake Oaks"), (r"\bdes Jon(?:c|s)\b|\bdes Johns\b", "des Jonc"), (r"\bSummmerville\b", "Summerville"),
    (r"-Rose\.", "-Rosefield"), (r"\bCom\b(?= Ed)|\bComm?\b\.?(?= Sch)", "Community"), (r"\bNatch\b\.?", "Natchitoches"),
    (r"\bGuey\b\.?", "Gueydan"), (r"\bCommision\b", "Commission"), (r"\bSarepta-shongaloo\b", "Sarepta-Shongaloo"),
]]


def _tidy(s: str) -> str:
    """Open up run-together words: 'FireProt.Dist.#3ofW7' -> 'Fire Prot. Dist. #3 of W7'."""
    s = s.replace("\u2019", "'").replace("`", "'").replace("\u00ad", "-")
    s = re.sub(r"\b(Mc|De|La|Le|Du|Mac)(?=[A-Z][a-z])", r"\1~", s)                    # DeRidder and McNary stay whole
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s).replace("~", "")
    s = re.sub(r"(?<=[A-Za-z]{2}[.,])(?=[A-Za-z(#])|(?<=[a-z)])(?=[#(])", " ", s)
    s = re.sub(r"(?<=\d)(?=of\b|/?W\d|/?Wd|/?Rd)|(?<=\bof)(?=W\d)", " ", s)
    s = re.sub(r"\b(D|Dis|Dist)(?=\d|#|No\b)", r"\1. ", re.sub(r"\bNo(?=\d)", "No. ", s))
    s = re.sub(r"\bGravit\b", "Gravity", re.sub(r"\bD(?:tst|isrict|isrtict|istrit)\b", "Dist", s))
    s = re.sub(r"\bG(?=Sub-)", "", s)
    s = re.sub(r"\s*&\s*", " & ", s)
    return re.sub(r"\s+", " ", s).strip()


def expand(s: str) -> str:
    s = _tidy(s)
    s = re.sub(rf"\b({'|'.join(_ORDINALS)}) (?=W(?:ar)?d)", lambda m: f"{_ORDINALS[m[1].lower()]}th ", s, flags=re.I)
    s = re.sub(rf"(?<!-)\b({_WORDNUM})\b(?=$|[ ,)(])", lambda m: str(_WORDS[m[1].lower()]), s, flags=re.I)
    for rx, r in _EXPAND:
        s = rx.sub(r, s)
    s = re.sub(r"\bNo\.\s*(?:No\.\s*)*", "No. ", s)
    s = re.sub(r"\bDistrict(?: ?District\b\.?)+", "District", s)
    s = re.sub(r"(?<=District)(?=\w)|(?<=District)\.|(?<=District) ?D(?=No\.| ?\d)", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ,-")


PARISH = {"De Soto": "DeSoto", "Lasalle": "LaSalle", "St. John The Baptist": "St. John the Baptist"}      # sheet name -> usual name

# (name of the kind of district, district_kind), most specific first
_KINDS = [("Sub-Road District", "road"), ("Road Lighting District", "road"), ("Lighting District", "road"), ("Road District", "road"),
          ("Fire Protection District", "fire"), ("Sub-Drainage District", "water_sewer"), ("Gravity Drainage District", "water_sewer"),
          ("Drainage District", "water_sewer"), ("Waterworks District", "water_sewer"), ("Water and Sewer Commission", "water_sewer"),
          ("Water District", "water_sewer"), ("Sewerage District", "water_sewer"), ("Garbage District", "water_sewer"),
          ("Hospital Service District", "hospital"), ("Ambulance Service District", "ambulance"), ("Recreation District", "park"),
          ("Law Enforcement Sub-District", "law_enforcement"), ("Law Enforcement District", "law_enforcement"),
          ("Judicial Enforcement District", "law_enforcement"), ("Communications District", "communications"),
          ("Mosquito Abatement District", "mosquito"), ("Mosquito Control District", "mosquito"), ("Cemetery District", "cemetery"),
          ("Library District", "library"), ("Airport District", "airport"), ("Special Taxing District", "sales_tax"), ("Sales Tax District", "sales_tax"),
          ("Assessment District", "assessor"), ("School District", "school")]

# Districts with a name of their own: (pattern on the whole title, name, kind). {parish} is filled in.
_NAMED = [(re.compile(p), n, k) for p, n, k in [
    (r"Capital Area Transit System \((City of [\w ]+)\)|\"CATS\" (City of [\w ]+?) --", "Capital Area Transit System, {1}", "transit"),
    (r"Capital Area Transit", "Capital Area Transit System", "transit"),
    (r"BREC|Rec(?:reation|\.) (?:and|&) Park Comm", "Recreation and Park Commission for the Parish of East Baton Rouge", "park"),
    (r"Crescent City", "Crescent City Connection", "road"),
    (r"Bayou Vermilion Dist|Bayou Vrml", "Bayou Vermilion District", "water_sewer"),
    (r"Bayou Laf\w+ F", "Bayou Lafourche Fresh Water District", "water_sewer"),
    (r"Teche-V", "Teche-Vermilion Fresh Water District", "water_sewer"),
    (r"Amite Riv", "Amite River Basin Drainage and Water Conservation District", "water_sewer"),
    (r"L(?:a?ke|k\.?) Borgne", "Lake Borgne Basin Levee District", "levee"),
    (r"S(?:\.|outh) Lafourche Levee", "South Lafourche Levee District", "levee"),
    (r"N(?:\.|orth) ?(?:Lafourche|Lafx|LAFX) (?:C|Lev)", "North Lafourche Conservation, Levee and Drainage District", "levee"),
    (r"Iberia ?Par ?Levee|^Levee, Hurricane", "Iberia Parish Levee, Hurricane and Conservation District", "levee"),
    (r"PW Levee & Conserv", "Terrebonne Levee and Conservation District", "levee"),
    (r"PW Levee District", "St. Mary Levee District", "levee"),
    (r"^(St\. Tammany|Orleans|Algiers|West Jefferson) Levee", "{1} Levee District", "levee"),
    (r"Squirrel Run", "Squirrel Run Levee and Drainage District", "levee"),
    (r"Cypress-Black", "Cypress-Black Bayou Recreation and Water Conservation District", "park"),
    (r"L(?:ake|k\.?) ?Bruin", "Lake Bruin Recreation and Water Conservation District", "park"),
    (r"Mill Creek Rec", "Mill Creek Recreation and Water Conservation District", "park"),
    (r"Grand Bayou Res", "John K. Kelly Grand Bayou Reservoir District", "park"),
    (r"Niblett", "Niblett's Bluff Park Commission", "park"),
    (r"Sulphur Parks?", "Sulphur Parks and Recreation District", "park"),
    (r"Rec(?:\.|reation) & Parks Dist", "{parish} Parish Recreation and Parks District", "park"),
    (r"Evang\.-Ville Platte Rec", "Evangeline-Ville Platte Recreation District", "park"),
    (r"Jackson Par(?:ish |\.)Rec|^Recreation Board|Jack\. Par\. Rec|^Parishwide Recreation Bd", "Jackson Parish Recreation District", "park"),
    (r"Cons\. Jefferson Rec|^Con\w*\.? ?Rec\w*[./&]? ?& ?Com\w*\.? ?C?|^Con\w*\. Rec/Comm|^Con\.Rec\.&|^Cons\. Rec\. & Comm",
     "Jefferson Consolidated Recreation and Community Center and Playground District", "park"),
    (r"W\. Jeff\. Cons\. Rec", "West Jefferson Consolidated Recreation and Community Center District", "park"),
    (r"E\. Jeff\.? P", "East Jefferson Park and Community Center and Playground District", "park"),
    (r"Sub-D\w*\.? ?(?:No\. ?|#)?(\d+)/Cons\. ?Rec", "Sub-District No. {1} of Consolidated Recreation and Community Center District", "park"),
    (r"(?:Northshore|N\. ?Shore) Harbor", "Northshore Harbor Center District", "park"),
    (r"E\. ?St\. ?Tam\w*\.? Events", "East St. Tammany Events Center District", "park"),
    (r"Grand Isle Port", "Grand Isle Port Commission", "port"), (r"(?:TRBN|Terrebonne) Port", "Terrebonne Port Commission", "port"),
    (r"Lake Providence Port", "Lake Providence Port Commission", "port"), (r"Twin Parish Port", "Twin Parish Port District", "port"),
    (r"Caddo-Bossier Port|^P/W Port Commission", "Caddo-Bossier Port Commission", "port"), (r"Vinton Harbor", "Vinton Harbor and Terminal District", "port"),
    (r"^E\. Cameron P", "East Cameron Port, Harbor and Terminal District", "port"),
    (r"^W\. Cameron P", "West Cameron Port, Harbor and Terminal District", "port"),
    (r"Chennault", "Chennault International Airport Authority", "airport"),
    (r"Florida Par|Fla\. Par\. Juv", "Florida Parishes Juvenile Justice District", "law_enforcement"),
    (r"Juv(?:enile|\.) Just(?:ice|\.) Comm", "{parish} Parish Juvenile Justice Commission", "law_enforcement"),
    (r"Fourth Judicial Dist", "Fourth Judicial District", "law_enforcement"),
    (r"Forty-Second Jud", "Forty-Second Judicial District", "law_enforcement"),
    (r"14th J\.D", "Fourteenth Judicial Enforcement District", "law_enforcement"),
    (r"G\.? ?B\.? ?Cooley", "G.B. Cooley Hospital Service District", "hospital"),
    (r"Merryville ?Hosp", "Merryville Hospital Service District", "hospital"),
    (r"Emerg\w*\.? Med\w*\.? Serv\w*\.? D", "{parish} Parish Emergency Medical Service District", "ambulance"),
    (r"Hammond (?:Downtown|Dwntwn)|City of Hammond DDD", "Hammond Downtown Development District", "economic_development"),
    (r"Shreveport.*(?:DDD|Downtown Dev)", "Shreveport Downtown Development District", "economic_development"),
    (r"^(?:DDD|Downtown Dev)", "Baton Rouge Downtown Development District", "economic_development"),
    (r"^Com\w*\.? Core Sub-Dist", "Commercial Core Sub-District of Lafayette Centre Development District", "economic_development"),
    (r"^French Quarter Economic|^Subdist\.? ?No\. ?1 ?French", "French Quarter Economic Development District", "economic_development"),
    (r"N\. ?O(?:\.|rleans) (?:Reg\. )?Bus", "New Orleans Regional Business Park", "economic_development"),
    (r"E(?:ast|\.) N(?:ew Orleans|\.O\.) Neigh", "East New Orleans Neighborhood Advisory Commission", "economic_development"),
    (r"^N\. Lafourche Rev", "North Lafourche Revenue District", "sales_tax"),
    (r"^N(?:\.|orth)? ?Web\w*\.? (?:Parish )?Ind", "North Webster Parish Industrial District", "economic_development"),
    (r"^S\. ?Webster", "South Webster Parish Industrial District", "economic_development"),
    (r"^L'ville/Vern", "Leesville-Vernon Industrial District", "economic_development"),
    (r"^(E|W)(?:ast|est|\.) Ouachita Economic", "{1} Ouachita Economic Development District", "economic_development"),
    (r"^(Hopkins Street|Southside|North) Economic", "{1} Economic Development District", "economic_development"),
    (r"^Hammond Area Econ", "Hammond Area Economic and Industrial Development District", "economic_development"),
    (r"E & I DD|Economic & Industrial DD", "{parish} Parish Economic and Industrial Development District", "economic_development"),
    (r"^(?:PW )?Econ\w*\.? Dev", "{parish} Parish Economic Development District", "economic_development"),
    (r"^Industrial District", "{parish} Parish Industrial District", "economic_development"),
    (r"^Versailles Ind", "Versailles Industrial Park", "economic_development"),
    (r"^East Baton Rouge\|.*Capital Improve", "East Baton Rouge Capital Improvements District", "other"),
    (r"^Insp\w*\.? ?Gen", "Inspector General Special Services Funding District", "other"),
    (r"^(?:Jefferson Parish )?Special Services District", "Jefferson Parish Special Services District", "other"),
    (r"Houma Area Conv", "Houma Area Convention and Visitors Bureau", "other"),
    (r"BR Area Conv|Visit Baton Rouge", "Baton Rouge Area Convention and Visitors Commission", "other"),
    (r"Shreveport-Bossier Conv", "Shreveport-Bossier Convention and Tourist Bureau", "other"),
    (r"MDSN Parish Tourist", "Madison Parish Tourist Commission", "other"),
    (r"Plqm\. Par", "Plaquemines Parish Courthouse District", "law_enforcement"),
    (r"Justice Center Dist", "{parish} Parish Justice Center District", "law_enforcement"),
    (r"Veterans Mem", "Veterans Memorial District of Ward 10", "other"),
    (r"^Special Assessment Dist", "Orleans Parish Assessment District", "assessor"),
    (r"Eden Isle", "Eden Isle Community Service District", "other"),
    (r"^Belle (Maison|Savanne)", "Belle {1} Subdivision", "road"),
    (r"^Lakeview Street", "Lakeview Street Maintenance District", "road"),
    (r"^Rural Rd\. & Str", "Sales Tax District No. 2", "sales_tax"),
    (r"^Solid Waste Disposal Sale", "Sales Tax District No. 2", "sales_tax"),
    (r"^Community Library|^S(?:\.|outh)? St\. ?Land\w*\.? Comm\w*\.? Lib", "South St. Landry Community Library District", "library"),
    (r"^E(?:\.|ast) (?:Bank|Bk\.) Con", "East Bank Consolidated Special Service Fire Protection District", "fire"),
    (r"^Consolidated Fire Protections of South Cameron", "Consolidated Fire Protection District of South Cameron", "fire"),
    (r"^S(?:\.|outh) ?(?:Second|2nd)\.? ?(?:Wd|Ward)", "South Second Ward Fire Protection District", "fire"),
    (r"^Lafayette Rural Fire", "Lafayette Rural Fire Protection District", "fire"),
    (r"^(?:S\.|South) Cameron Cons", "South Cameron Consolidated Waterworks District No. 1", "water_sewer"),
    (r"^Jeff\w*\.? ?Davis Central W|^Central Waterworks", "Jefferson Davis Central Waterworks District", "water_sewer"),
    (r"^Woodland W", "Woodland West Subdivision Special Services District", "neighborhood"),
    (r"^Waterworks Sub", "Sub-District No. W of Waterworks District No. 12 of Ward 3", "water_sewer"),
    (r"^Rec ?D#1- ?Cullen", "Recreation District No. 1 (Cullen Heights Park)", "park"),
    (r"^Sixth Wd\.& Crowley", "Crowley Ward 6 Drainage District", "water_sewer"),
    (r"^Water ?(?:&|and) ?Wastewater D", "Water and Wastewater District No. 1", "water_sewer"),
    (r"^Cons\. Utilities Dist", "Consolidated Utilities District No. 1", "water_sewer"),
    (r"^Special Education Dist", "Special Education District No. 1", "school"),
    (r"^Special Service Dist", "Special Service District No. 1", "other"),
    (r"^Fire Protection Sales Tax Dist\. No\. (\d+)", "Fire Protection Sales Tax District No. {1}", "fire"),
    # Parish-wide questions that name their district only after the dashes, or not at all. "BOC" is a district's board of
    # commissioners, never the parish council; the name comes from the district's other votes or the agenda of that election.
    (r"^Jackson\|.*Ambulance Ser\.Dist", "Jackson Parish Ambulance Service District", "ambulance"),
    (r"^(?:Jackson|East Carroll)\|Parishwide -- .*Hosp\.Svc", "{parish} Parish Hospital Service District", "hospital"),
    (r"^(?:St\. Charles|St\. Helena)\|Parishwide -- .*(?:Hsp|Hosp)\.", "Hospital Service District No. 1", "hospital"),
    (r"^Red River\|Parishwide -- FPD|^East Feliciana\|Parishwide -- \$48", "{parish} Parish Fire Protection District", "fire"),
    (r"^Assumption\|Parishwide -- .*Cons\. FPD", "Consolidated Fire Protection District", "fire"),
    (r"^Tensas\|Parishwide -- .*FPD No\. 1", "Fire Protection District No. 1", "fire"),
    (r"^St\. Bernard\|Parishwide -- Garbage Dist", "Garbage District No. 1", "water_sewer"),
    (r"^St\. Bernard\|Parishwide -- Road Dist", "Road District No. 1", "road"),
    (r"^St\. Bernard\|Parishwide -- Rd\. Light", "Road Lighting District No. 1", "road"),
    (r"^Ouachita\|Parishwide -- .*Mosq", "Mosquito Abatement District No. 1", "mosquito"),
    (r"^(?:St\. John the Baptist|Livingston|Allen)\|(?:PW|Parishwide).*Mos(?:q|\.)", "{parish} Parish Mosquito Abatement District", "mosquito"),
    (r"^(?:DeSoto|West Feliciana)\|Parishwide -- .*Comm\w*\.? Dist|^St\. Charles\|.*Communication District|^Red River\|Parishwide -- 5% Service",
     "{parish} Parish Communications District", "communications"),
    (r"^Bossier\|Parishwide -- 5% Service", "Communications District No. 1", "communications"),
    (r"^Plaquemines\|Parishwide -- Prop\. [BC] .*BOC", "Plaquemines Parish Courthouse District", "law_enforcement"),
    (r"^Terrebonne\|.*Military Museum", "Terrebonne Parish Veterans' Memorial District", "other"),
    (r"^Grant\|PW Board of Comm", "Grant Parish Economic Development District", "economic_development"),
    (r"^Sabine\|PW Tourist", "Sabine Parish Tourist and Recreation Commission", "other"),
    (r"^West Feliciana\|PW Tourist", "West Feliciana Parish Tourist Commission", "other"),
    (r"^Calcasieu\|Parishwide Proposition -- 5\.45 Mills", "Chennault International Airport Authority", "airport"),
    (r"^Natchitoches\|Parishwide Proposition -- 1 Mill - BOC", "Natchitoches Parish Port Commission", "port"),
    (r"^St\. Landry\|District No\. 6 PW Commiss", "Public Works Commission of District No. 6", "road"),
    (r"^Morehouse\|Parishwide -- \$17,000,000 Bond - BOC", "Morehouse Parish, district not named", "other"),
]]

# Community centre districts and neighbourhood crime-prevention or improvement districts
_CENTER = re.compile(r"C(?:om\w*)?\.? ?(?:C(?:n?t?e?r|enter|nt|)\w*\.?|&) ?(?:&|/|and)? ?P(?:l(?:a?y)\w*)?\.? ?(?:grnd|Ground)?|Playground Dist|^CC & P", re.I)
_LOCAL = re.compile(r"Crime ?Prev|Crim\. Prev|CrmPrev|Cr\. Prev|Crime Prv|CrimPrv|CrimeImp|Security|\bSec\b\.? ?(?:&|and|Neigh|Dis|Enh|Tx)|Secur\.Dist|"
                    r"Neigh\w*\.? ?(?:&? ?Imp|Assoc)|Nbrhd|Impv|Improve?\w*\.? ?(?:Dist|Dis\b|Dst)|Imp\w*\.? ?(?:&|and) (?:Sec|Beaut)|Imprv?\. ?Dist|Imp\. ?(?:Dist|Dis\b|D\b|and|&)|"
                    r"Sub\w*\.? (?:Spec|Imp)|Civic Assoc|Subdiv\.Improve|Lake Forest Estates|Kenilworth|Lk Carmel|Plantation Est|Sec-Enh", re.I)

_LOCAL_PLACES = {
    "Crime Prevention and Improvement District":
        "Capital Heights|Cross Gates|Fairwood|Forest Heights|Forest Oak|Goodwood Homesites|Greenwood|Jefferson Place/Bocage|Mayfair Park|"
        "Monticello|Old Goodwood|Old Jefferson|Park Forest East|Park Forest|Parkwood Terrace|Plantation Trace|Riverbend|Sagefield|"
        "Shenandoah|Sherwood Forest|Southern Heights|Tara|University Acres|Villa Del Rey|Wedgewood|Westminster Pine Park|"
        "Woodlawn Estates|Tall Timbers|Lakewood Crime",
    "Crime Prevention District": "Concord Estates|Melrose East|Melrose Place|Lake Terrace|Lake Vista|Lakeshore|Lakeview",
    "Crime Prevention and Development District": "South Burbank|Hermitage-Cross Creek",
    "Security District": "Audubon|Garden District|Gentilly Terrace|Maple Area|Mid-City|Touro Bouligny|Twinbrook|Upper Audubon|Upper Hurstville",
    "Security and Improvement District": "Delachaise|Eastover|Hurstville|Lakewood East|North Kenilworth|Seabrook|University Neighborhood",
    "Subdivision Improvement District": "Huntington Park|Kingswood|Lake Barrington|Lake Carmel|Lake Forest Estates|Lake Oaks|Lake Willow|"
                                        "Spring Lake|Tamaron",
    "Neighborhood Improvement District": "Bouligny|Castle Manor|Kenilworth|Lake Bullard|McKendall|Milneburg|Oak Island|Pressburg|"
                                         "Esprit|Stonebridge|Timberlane",
    "Security Enhancement District": "Old Metairie|Ferran PCH", "Subdivision Special District": "Plantation Estates",
}
_LOCAL_ALIAS = [(r"Concord(?! Est)", "Concord Estates"), (r"Hermitage", "Hermitage-Cross Creek"), (r"Jefferson P(?:L|lace|l)\.? ?/ ?Bocage", "Jefferson Place/Bocage"),
                (r"Maple Security", "Maple Area Security"), (r"Lakewood(?= (?:Crime|and))", "Lakewood"), (r"Garden Dist\b\.?", "Garden District")]

# School districts that cover the whole area run by the parish school board, although the title does not say so. Test: they
# take in at least 94% of the parish's voters in the nearest statewide election (Evangeline: 90-96%). Two are what is left
# of a parish after its city school systems: East Baton Rouge (without Baker, Zachary and Central) and Ouachita (without Monroe).
_WHOLE_PARISH = {"Assumption": "1", "Caldwell": "1", "Concordia": "10", "East Baton Rouge": "1", "East Carroll": "1", "East Feliciana": "1",
                 "Evangeline": "2", "Jackson": "1", "Jefferson": "1", "Lafayette": "1", "Lafourche": "1", "LaSalle": "1-A", "Lincoln": "1",
                 "Livingston": "5", "Madison": "2", "Morehouse": "A", "Ouachita": "1", "Plaquemines": "1", "Red River": "1",
                 "St. Bernard": "1", "St. Charles": "1", "St. James": "1", "St. John the Baptist": "1", "St. Landry": "1", "St. Mary": "5",
                 "St. Tammany": "12", "Tensas": "3", "Terrebonne": "1", "Union": "1", "West Baton Rouge": "3", "West Feliciana": "1"}
_CITY_SCHOOLS = [(r"Monroe", "City of Monroe School District"), (r"Bogalusa", "City of Bogalusa School District"),
                 (r"Zach", "Zachary Community School District"), (r"Central (?:Comm|Sch)", "Central Community School District"),
                 (r"Baker", "City of Baker School District")]
# The id list knows these merged city-parish governments only by their full names.
_CITY_NAME = {"Baton Rouge": "City-Parish of Baton Rouge-East Baton Rouge", "Lafayette": "City-Parish of Lafayette",
              "Houma": "Consolidated Government of Terrebonne", "N.O.": "New Orleans", "N.O": "New Orleans",
              # misspelt or shortened by the state
              "Beaux Bridge": "Breaux Bridge", "Loreaville": "Loreauville", "Abita Srings": "Abita Springs",
              "P. Prairie": "Pine Prairie", "Bossier": "Bossier City"}
_NOT_NAME = re.compile(r"\s*(?:[-(#]|\b(?:No\.|HRC|H\.R\.C|ABP|Prop|Fire|Local Option|Alcohol|Wet|Home Rule|S & U|Sales|Police|Street|Tax\b|Bonds?\b|Mills?\b|Millage|"
                       r"Charter|Amend|Sec\.|Section|Art\.|Library|Downtown|Special|School|Sch\b|Rec\.|Recreation|Ref\b|Referendum|Renewal|Hotel|Parcel|Sewer|"
                       r"Term|Unincorp|Mayor|Council|Water\b|Ward|Drain|Garbage|Health|Levee|Road|Tax Renewal|Public|Pub\.|Gen\.|General|\d).*)$")
# One district, several names. Each pair was joined because the same precincts voted under both names (at least three
# quarters of them), or because only the spelling differs. The parish comes first: the same name in another parish is
# another district.
_SAME = [(p, re.compile(a), b) for p, a, b in [
    ("Acadia", r"Crowley Serv\. Area (.+)", r"Crowley Service Area \1"), ("Acadia", r"Iota-Egan Oil (.+)", r"Iota-Egan Oilfield \1"),
    ("Acadia", r"Acadia Parish Hospital Service District", "Acadia-St. Landry Hospital Service District"),
    ("Acadia", r"A\. P\. (.+)", r"Acadia Parish \1"),
    ("Allen", r"(Drainage District No\. 2)", r"Kinder \1"), ("Allen", r"(School District No\. 25) of Ward 2", r"\1"),
    ("Allen", r"Oakdale (Recreation District No\. 1)", r"\1"),
    ("Ascension", r"Rural Road Sales Tax District", "Sales Tax District No. 2"),
    ("Ascension", r"West Ascension Consolidated .+", "West Ascension Consolidated Gravity Drainage District No. 1"),
    ("Assumption", r"(Gravity Drainage District No\. 8)", r"Oakridge \1"), ("Assumption", r"LA 70 Lee (?:Dr\. )?(Grav.+)", r"LA 70 Lee Drive \1"),
    ("Assumption", r"Northwest Highway70 (.+)", r"Northwest Highway 70 \1"), ("Assumption", r"Road and Drain\. (.+)", r"Road and Drainage \1"),
    ("Beauregard", r"(Sub-Road District No\. 1 of Road District)", r"\1 No. 3"),
    ("Bienville", r"North Bienville Parish (.+)", r"North Bienville \1"),
    ("Bossier", r"East-Central (Fire.+)", r"East-Central Bossier \1"), ("Bossier", r"South Bossier Parish (.+)", r"South Bossier \1"),
    ("Bossier", r"Northeast (?:Bossier Parish )?(Fire.+)", r"Northeast Bossier \1"),
    ("Caddo", r"Communications District No\. 1", "Caddo Parish Communications District"),
    ("Calcasieu", r"(Fire Protection District No\. 2)", r"\1 of Ward 3"), ("Calcasieu", r"(Fire Protection District No\. 4)", r"\1 of Ward 4"),
    ("Calcasieu", r"(Iowa Fire Protection District No\. 1)", r"\1 of Ward 8"),
    ("Calcasieu", r"Community Center and Playground District No\. 2", "Sulphur Parks and Recreation District"),
    ("Calcasieu", r"(Community Center and Playground District No\. 3)", r"\1 of Ward 7"),
    ("Calcasieu", r"(Community Center and Playground District No\. 4)", r"\1 of Ward 1"),
    ("Calcasieu", r"(Recreation District No\. 1|Gravity Drainage District No\. 5|Waterworks District No\. 9)", r"\1 of Ward 4"),
    ("Calcasieu", r"(Gravity Drainage District No\. 7)", r"\1 of Ward 8"), ("Calcasieu", r"(Gravity Drainage District No\. 8)", r"\1 of Ward 1"),
    ("Calcasieu", r"(Sewerage District No\. 11|Waterworks District No\. 8)", r"\1 of Wards 3 and 8"),
    ("Calcasieu", r"Water (District No\. 5 of Wards 3 and 8)", r"Waterworks \1"), ("Calcasieu", r"(Waterworks District No\. 7)", r"\1 of Wards 4 and 6"),
    ("Calcasieu", r"(?:Houston River )?(Waterworks District No\. 11)", r"Houston River \1 of Wards 4 and 7"),
    ("Calcasieu", r"Calcasieu Parish (Hospital Service District)", r"Calcasieu-Cameron \1"),
    ("Cameron", r"Parish Pub\. Library District", "Cameron Parish Library District"),
    ("Cameron", r"Cameron Parish (Mosquito Abatement District)", r"\1 No. 1"), ("Cameron", r"(Lower Cameron Hospital Service District) No\. 2", r"\1"),
    ("East Baton Rouge", r"Alsen.+", "Alsen-St. Irma Lee Fire Protection District No. 9"),
    ("East Baton Rouge", r"(Brownsfield Fire Protection District)", r"\1 No. 3"), ("East Baton Rouge", r"(Chaneyville Fire Protection District)", r"\1 No. 7"),
    ("East Baton Rouge", r"Eastside (Fire Protection District)", r"East Side \1 No. 5"),
    ("East Baton Rouge", r"(?:Hooper Road |East Baton Rouge Parish )(Fire Protection District)|(Fire Protection District) No\. 6",
     "Hooper Road Fire Protection District No. 6"),
    ("East Baton Rouge", r"(St\. George Fire Protection District)", r"\1 No. 2"),
    ("East Carroll", r"(Rural Fire Protection District)", r"\1 No. 1"),
    ("East Feliciana", r"Communications District No\. 1", "East Feliciana Parish Communications District"),
    ("Evangeline", r"Road(?:/| and |)?(?:Drain(?:age|\.) )?Sales Tax District No\. 1|Road Sales Tax District No\. 1", "Road and Drainage Sales Tax District No. 1"),
    ("Evangeline", r"Vid\. (.+)", r"Vidrine \1"), ("Evangeline", r"Wardwide (Ward 1 School District)", r"\1"),
    ("Grant", r"Georgetown Sch\. (No\. 16)", r"Georgetown School District \1"), ("Grant", r"Colfax (School District No\. 1)", r"\1"),
    ("Jackson", r"(Hodge Fire Protection District)", r"\1 No. 1"), ("Jackson", r"Hospital Service District No\. 1", "Jackson Parish Hospital Service District"),
    ("Livingston", r"Mosquito Abatement District No\. 2", "Mosquito Abatement Districts No. 2 and 3"),
    ("Jefferson", r"Consolidated Water (District No\. 1)", r"Consolidated Waterworks \1"),
    ("Jefferson", r"Consolidated Recreation District No\. 1", "Jefferson Consolidated Recreation and Community Center and Playground District"),
    ("Jefferson Davis", r"(Road District No\. 1[012]) of Wards? .+", r"\1"), ("Jefferson Davis", r"(Grand Marais Gravity Drainage District) No\. 1", r"\1"),
    ("Jefferson Davis", r"Welsh-Roanoke .+", "Welsh-Roanoke Consolidated School District No. 1"),
    ("Lafourche", r"Lafourche Parish (Law Enforcement Sub-District)", r"\1 No. 1"), ("Lafourche", r"Waterworks (District No\. 1)", r"Water \1"),
    ("LaSalle", r"Eden Fellowship Vol\. (.+)", r"Eden Fellowship \1"),
    ("Natchitoches", r"Natchitoches Parish (Fire Protection District)", r"\1 No. 7"),
    ("Ouachita", r"West Ouachita School District", "West Ouachita Parish School District"),
    ("Rapides", r"((?:Sub-Road District No\. \d of )?Road District No\. \S+) of Ward \d+", r"\1"),
    ("Rapides", r"(Big Island School District)", r"\1 No. 50"), ("Rapides", r".+(Consolidated School District No\. 61)", r"\1"),
    ("Rapides", r"Lec.+", "Lecompte-Lamourie-Woodworth School District No. 57"), ("Rapides", r"Rapides Parish (Fire Protection District)", r"\1 No. 18"),
    ("Sabine", r"(Road District No\. 1)", r"\1 of Ward 6"), ("Sabine", r"(Road District No\. 4)", r"\1 of Ward 7"),
    ("Sabine", r"(Road District No\. 15)", r"\1 of Ward 5"), ("Sabine", r"(Road District No\. 19)", r"\1 of Ward 8"),
    ("Sabine", r"(Sales Tax District No\. 1)", r"Many \1"), ("Sabine", r"South Sabine .+", "South Sabine Consolidated School District No. 20"),
    ("St. Charles", r"St\. Charles Parish (Hospital Service District)", r"\1 No. 1"), ("St. Helena", r"St\. Helena Parish (Hospital Service District)", r"\1 No. 1"),
    ("St. Helena", r"Subdivision Road District No\. 1", "Sub-Road District No. 1 of Road District No. 2"),
    ("St. John the Baptist", r"(Law Enforcement District) No\. 1", r"St. John the Baptist Parish \1"),
    ("St. Landry", r"1st\. (Hospital Service District)", r"\1 No. 1"), ("St. Landry", r"Bayou Mallet.+", "Bayou Mallet and Plaquemine Gravity Drainage District No. 10"),
    ("St. Landry", r"Bellevue and Coulee .+", "Bellevue and Coulee Croche Gravity Drainage District No. 20"),
    ("St. Landry", r"(Lawtell Gravity Drainage District)", r"\1 No. 11"), ("St. Landry", r"(Sub-Road District No\. 1 of Road District No\. 3)", r"\1 of Ward 1"),
    ("St. Landry", r"(Consolidated Gravity Drainage District No\. 1)", r"\1 of Ward 3"),
    ("St. Mary", r"(Sub-Drainage District No\. 1)", r"\1 of Gravity Drainage District No. 2"), ("St. Mary", r"Wrds.+", "Sales Tax District of Wards 1 to 4, 7 and 10"),
    ("St. Mary", r"Sch\. (Sales Tax District No\. 1)", r"School \1"),
    ("St. Tammany", r"(Lighting District No\. \d+)", r"Road \1"), ("St. Tammany", r"St\. Tammany Parish (Mosquito Abatement District)", r"\1 No. 2"),
    ("St. Tammany", r"East St\. Tammany Events Center District", "Northshore Harbor Center District"),
    ("St. Tammany", r"St\. Tammany Parish Juvenile Justice Commission", "Florida Parishes Juvenile Justice District"),
    ("Tangipahoa", r"Hammond (Consolidated School District No\. 1)", r"\1"), ("Tangipahoa", r"Ponchatoula .+", "Ponchatoula Area Recreation District No. 1"),
    ("Tangipahoa", r"Rural (Garbage District No\. 1)", r"\1"), ("Terrebonne", r"Fire Protection District No\. 123", "Fire Protection Districts No. 1, 2 and 3"),
    ("Union", r"Bernice (Fire.+)", r"Bernice Area \1"), ("Union", r"Spencer West (.+)", r"Spencer-West \1"),
    ("Union", r"(Hospital Service District No\. 1)(?: of Wards 3 and 4)?", r"\1 of Wards 3 and 4 and 10"),
    ("Vermilion", r"(Coulee des Jonc Drainage)", r"\1 District"), ("Vermilion", r"(Sub-Drainage .+ Gueydan) Gravity (.+)", r"\1 \2"),
    ("Vermilion", r"Hosp\. (Sales.+)", r"Hospital \1"),
    ("Vernon", r"Wardwide (.+)", r"\1"), ("Vernon", r"(Pickering School District No\. 142) of Ward 4", r"\1"),
    ("Vernon", r"Pitkin (School District No\. 144)", r"\1 of Ward 5"), ("Vernon", r"(South|West) Vernon Parish (.+)", r"\1 Vernon \2"),
    ("Washington", r"Washington Parish (Hospital Service District)", r"\1 No. 1"), ("Washington", r"Washington Parish Fire Pr\. (No\. 7)", r"Fire Protection District \1"),
    ("Webster", r"Sales Tax (School District No\. 6)", r"\1"), ("Winn", r"(School District No\. 5)", r"Winnfield \1"),
]]

_NUMBER = r"\d+(?: ?-? ?[A-J](?![A-Za-z]))?"     # 5, 5A or 5-A, but not "2 S" out of "Ward 2 Stock Law"


def _num(s: str) -> str:
    """'5A', '5-A', '05 A' -> '5-A'."""
    m = re.match(r"0*(\d+)\s*-?\s*([A-Z]?)$", s.strip())
    return f"{int(m[1])}{'-' + m[2] if m[2] else ''}" if m else s.strip()


def _sub_district(core: str, parish: str) -> tuple[str, str] | None:
    """A slice of a district with a tax of its own: 'Sub-Road District No. 1 of Road District No. 11-A'."""
    m = re.search(rf"(?<!Enforcement )\bSub-(Road |Drainage |)District ?(?:No\. ?)?\"?({_NUMBER}|[A-J]\b)?\"?(.*)$", core)
    if not m:
        return None
    rest = re.sub(r"^(?:\s*(?:of\b|/|-|,)\s*)+", "", m[3]).strip()
    kind = m[1].strip() or ("Road" if "Road" in rest else "Drainage")
    parent = _district(rest, parish) if re.search(r"[A-Z][a-z]", rest) else None
    n = re.search(rf"{_NUMBER}|\b[A-J]\b", rest)
    whole = parent[0] if parent else f"{kind} District No. {_num(n[0])}" if n else f"{kind} District"
    return (f"Sub-{kind} District{' No. ' + _num(m[2]) if m[2] else ''}{' of ' + whole if rest else ''}",
            "road" if kind == "Road" else "water_sewer")


def _district(core: str, parish: str) -> tuple[str, str] | None:
    """'Benton Fire Protection District No.4' -> ('Benton Fire Protection District No. 4', 'fire')."""
    if got := _sub_district(core, parish):
        return got
    area = re.search(r"(?:of )?\bS(?:er|r)\w*\.? ?A(?:rea|\.)? ?(?:No\. ?)?(\d+)\b(?: of)?,?", core)
    if area:
        core = re.sub(r"\s+", " ", core.replace(area[0], " ")).strip(" ,")
        core = re.sub(r"\bFire D\.? ?(?=No)", "Fire Protection District ", core)
    hit = next(((n, k, m) for n, k in _KINDS if (m := re.search(re.escape(n), core))), None)
    if not hit:
        return None
    name, kind, m = hit
    text = f"{core[:m.start()]} | {core[m.end():]}"
    ward = r"(\d+)(?:st|nd|rd|th) Ward\b|\bWards? ?(?:No\. ?)?((?:\d+(?:\s*(?:,|&|and|-)\s*(?:and )?)?)+)"
    wards = [n for w in re.finditer(ward, text) for n in re.findall(r"\d+", w[0])]
    text = re.sub(rf",? ?\b(?:of |in )?(?:{ward})", " ", text)
    before, after = (x.strip(" ,/&") for x in text.split("|"))
    n = re.match(rf"(?:No\. ?|-? ?)?\"?({_NUMBER}|I{{2,3}}|[A-J])\"?(?![A-Za-z])", after)
    number = _num({"I": "1", "II": "2", "III": "3"}.get(n[1], n[1])) if n else ""
    base = re.sub(r"\bOld\b|\bParishwide\b|\s*[-/,]\s*$", " ", before)
    base = re.sub(r"\s*&\s*", " and ", base)
    base = re.sub(r"\s+", " ", base).strip(" ,-")
    if re.fullmatch(rf"(?i)(?:{re.escape(parish)}(?: Parish)?|Parish|Public|Pub\.|PJ|PC|BOC|District [\d&, ]+|)", base):
        base = "" if number or wards else f"{parish} Parish"
    listed = f"Ward{'s' if len(wards) > 1 else ''} {' and '.join(wards)}"
    if wards and not number:
        base = f"{base} {listed}".strip()
    full = f"{base} {name}{' No. ' + number if number else ''}{' of ' + listed if wards and number else ''}".strip()
    return full + (f", Service Area No. {area[1]}" if area else ""), kind


def government(title: str, parish: str) -> tuple[str, str, str | None]:
    """(name, gov_type, district_kind) from the state's title. One district keeps one name through the years."""
    name, gov_type, kind = _government(title, parish)
    if gov_type == "special_district":
        name = next((m.expand(same) for p, rx, same in _SAME if p == parish and (m := rx.fullmatch(name))), name)
        if kind == "other":
            kind = next((k for n, k in _KINDS if n in name), kind)
    return name, gov_type, kind


def _government(title: str, parish: str) -> tuple[str, str, str | None]:
    county = f"{parish} Parish"
    if "Educational Facilities Imp" in title:               # a taxing district that the school board runs for the whole parish
        return f"{county} School District", "school_district", None
    if parish == "East Baton Rouge" and title.startswith("Mosquito Abatement, Etc."):         # a tax of the parish, as its later votes show
        return county, "county", None
    head, tail = re.split(r"\s*--\s*", title, maxsplit=1)
    if re.match(r"of W|GDD|Gravity|Fire Dist|Fire Prot|Service Dist|Dist\. #|Cons\. Dist|Water Cons|Consolidated School|Ctr\./Play|Dist\. of P/W|Third W", tail) \
            or re.fullmatch(r"Stock Law|Alcoholic Beverages?|Incorporation", head):
        head += " " + re.split(r"\s+-+\s+", tail)[0]
    if m := re.search(r"\bService Area (\d+)$", tail):
        head += f" Service Area {m[1]}"
    e = expand(head)
    for rx, r in _NAMES:
        e = rx.sub(r, e)
    e = re.sub(r"\s+", " ", e)
    wards = " ".join(re.findall(r"\((?:Ward[ \d,&-]+)\)", e))
    core = re.sub(r"\([^)]*\)|\"[^\"]{4,}\"", " ", e) + " " + wards.strip("()")
    core = re.sub(r"\bProp(?:osition|\.|s\b\.?)?\.? ?(?:No\. ?)?(?:\d+|[A-Z]\b)?.*$|(?<!District )\bNo\. ?\d+ of \d+\b|\s- No\. ?\d+$|"
                  r"\b(?:Tax )?(?:Renewal|Continuation|Renwl)\b.*$", "", core)
    core = re.sub(r"\s+", " ", core).strip(" ,-")
    whole = re.search(r"\bParishwide\b", e) is not None

    for rx, name, kind in _NAMED:
        m = rx.search(title) or rx.search(f"{parish}|{title}")
        if m:
            name = name.format(*[title] + [g for g in m.groups() if g][:1] + [""], parish=parish)
            return re.sub(r"^([EW]) ", lambda w: {"E": "East ", "W": "West "}[w[1]], name), "special_district", kind

    # Schools first: "City of Bogalusa School District" is not the city.
    if re.search(r"School|Sch\b|\bSchools\b|Ed\w*\.? (?:Fac|Imp)|\bParishwide ?S\.?B\b|Community SB|^SB\b", core) or (
            whole and re.search(r"\bS\.?B\.?(?=\s*(?:-|$|,|/))|\bSch(?:ool)?\.? B", tail) and not re.search(r"District", core)):
        if not re.search(r"Law Enf|Hospital", core):
            if parish in ("Ouachita", "Washington", "East Baton Rouge"):
                for rx, name in _CITY_SCHOOLS:
                    if re.search(rx, core):
                        return name, "school_district", None
            n = re.search(r"(?:District|No\.) ?-?(?:No\. ?)?(\d+ ?-? ?[A-Z]?|[A-Z])\b", core)
            number = _num(n[1]) if n else ""
            named = re.search(rf"{re.escape(parish)}(?: Parish)?|^Parish|^School (?:Board|District$)|Ed\w*\.? Fac|^Public School", core)
            if "Except" not in head and "Ex." not in head and (
                    (whole and not re.search(r"\bExcept|\bEx\.", title)) or (named and not number and not re.match(r"(?:East|West) (?!Baton|Carroll|Fel)", core))
                    or (number and _WHOLE_PARISH.get(parish) == number and not re.match(r"(?:Ruston|Ward|\d|Special|High|Spec)", core))):
                return f"{county} School District", "school_district", None
            got = _district(core, parish)
            return got[0] if got else core, "special_district", "school"

    m = re.match(r"(?i)(?:HRC Amendment )?(?:City|Town|Village|Twn|Vill\.)(?: ?of (.+)$| (Donaldsonville|Independence|South Mansfield)\b)|"
                 r"(Bossier City)|(Mandeville)(?= HRC)|(Shreveport|Slidell|Hammond)\b", core)
    if m and not re.match(r"Hammond (?:Area|Cons)", core):
        name = _NOT_NAME.sub("", next(g for g in m.groups() if g)).strip(" ,-.")
        return _CITY_NAME.get(name, name), "municipality", None
    if q := re.search(r"\((Quitman)\)", tail):
        return q[1], "municipality", None

    if re.search(r"Incorp(?:oration|\.) |^Inc\. Village", head):
        place = re.sub(r"^Incorp(?:oration|\.)(?: of)?|^Inc\.|\bTown of\b|\bVillage(?: of)?\b", "", head).strip()
        return f"Proposed municipality of {place}", "special_district", "other"

    if _CENTER.search(head) and not whole:
        n = re.search(r"(?:No\. ?|District ?|D-)(\d+)", core)
        w = re.search(r"Ward ?-? ?(\d+)", core)
        return ("Community Center and Playground District" + (f" No. {n[1]}" if n else "") + (f" of Ward {w[1]}" if w else ""),
                "special_district", "park")
    if _LOCAL.search(head):
        place = core
        for a, b in _LOCAL_ALIAS:
            place = re.sub("^" + a, b, place)
        for suffix, places in _LOCAL_PLACES.items():
            for p in places.split("|"):
                if re.match(re.escape(p), place, re.I):
                    return f"{p.removesuffix(' Crime')} {suffix}", "special_district", "neighborhood"
        if re.match("Broadmoor", place):
            return ("Broadmoor Neighborhood Improvement District" if parish == "Orleans" else
                    "Broadmoor Crime Prevention and Improvement District"), "special_district", "neighborhood"

    if parish == "Orleans" and whole and ("District" not in core or "Police and Fire" in head):       # the city of New Orleans is the parish
        return "New Orleans", "municipality", None
    # A parish proposition may name a service in brackets; that is its purpose, not a separate district.
    if got := _district(core, parish):
        return got[0], "special_district", got[1]
    if whole or re.search(r"Parish Council|Parish Commission|^Police Jury\b(?! ?(?:District|Ward))|^HRC|^Home Rule|^Council on Aging|^Library|"
                          r"^General Obligation|^PJ |^PC|^PWPC|^P/w|^Tax Cont|^Offtrack|^Off Track|^LA State Racing|^Local Option|^Riverboat|"
                          r"Caddo Comm|Parish Library|^Burton|^Parish$|^Parish of |Vermilion Parish Comm|^Sunday Alcohol|^Alcohol|^$", core):
        if re.search(r"\bSheriff\b", tail, re.I) and not re.search(r"\bP\.?J\b|Council", tail):
            return f"{county} Law Enforcement District", "special_district", "law_enforcement"
        if re.search(r"-\s*Assessor", tail):
            return f"{county} Assessment District", "special_district", "assessor"
        if re.search(r"-\s*DA\b", tail):
            return f"{county} Judicial Enforcement District", "special_district", "law_enforcement"
        if parish == "Orleans":
            return "New Orleans", "municipality", None
        return county, "county", None

    # Voting areas inside a parish: wards, election districts, unincorporated land.
    if re.match(r"Unincorp", core) and "District" not in core:
        return f"{county}, unincorporated area", "special_district", "other"
    if m := re.match(r"Ward (\d+) (Farmerville|Spearsville|Unincorp)", core):
        return f"Ward {m[1]}, {'unincorporated area' if m[2] == 'Unincorp' else m[2]}", "special_district", "other"
    m = re.search(rf"\b(Tax Ward|Ward|Election Di\w+|Voting District|Police Jury District|Police Jury Ward|Elec\. District|District)[ .]*(?:No\. ?)?({_NUMBER})", core)
    n = m or re.search(r"\b(\d+)th Ward", core)
    if n:
        k, n = (m[1], _num(m[2])) if m else ("Ward", n[1])
        if re.search(r"Public Works|Road Comm|Pub\b|Commiss", core):
            return f"Public Works Commission of District No. {n}", "special_district", "road"
        if "Cemetery" in core:
            return f"Ward {n} Cemetery District", "special_district", "cemetery"
        k = "Ward" if k.endswith("Ward") else "Voting District" if k.startswith("Voting") else "Election District" if k.startswith("Ele") else "Police Jury District"
        return f"{k} {n}", "special_district", "other"
    return core, "special_district", "other"
