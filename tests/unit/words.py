"""Every line the player can read exists in Danish, with the same placeholders in the same order. Usage: python3 -I tests/unit/words.py"""
import glob, json, os, re, sys
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
bad = 0
def fail(text):
    global bad; bad += 1; print(" FAIL ", text)
def marks(s): return re.findall(r"%[sd]", s)
for path in sorted(glob.glob(root + "/server_content/cases/*.json")):
    if re.search(r"\.[a-z]{2}\.json$", path): continue
    case = json.load(open(path)); there = path[:-5] + ".da.json"
    if not os.path.exists(there): fail("no Danish for " + os.path.basename(path)); continue
    danish = json.load(open(there)); said = set()
    READ = {"title", "text", "objective", "alone", "bring", "label", "wrong_suspect", "wrong_motive", "solved", "unsolved"}
    def walk(v, key=""):
        if isinstance(v, dict):
            for k, x in v.items(): walk(x, "text" if key in ("suspects", "motives", "hints") else k)
        elif isinstance(v, list):
            for x in v: walk(x, "text" if key == "chain" else key)
        elif isinstance(v, str) and key in READ: said.add(v)
    walk(case)
    for line in sorted(said - set(danish)): fail(f"{os.path.basename(path)}: {line[:70]}")
    for line in sorted(set(danish) - said - {"No answer"}): fail(f"{os.path.basename(there)} has a line nobody says: {line[:70]}")
    for english, translation in danish.items():
        if not translation.strip() or marks(english) != marks(translation): fail(f"{os.path.basename(there)}: invalid translation: {english[:70]}")
    print(f"  ok   {os.path.basename(path)}: {len(said)} lines")
words = json.load(open(root + "/game/assets/words/da.json"))
for english, danish in words.items():
    if marks(english) != marks(danish): fail("placeholders differ: " + english)
# What the interface says through the calls that translate.
calls = re.compile(r'(?:\btr|label|paragraph|button|heading|_small|_tab|_row|_slider|_switch|_choice|_say|_answer|_field|_head|toast|_title|set_status|_toggle)\((?:list, )?"((?:[^"\\]|\\.)*)"')
categories = re.search(r"const CATEGORY := (\{.*?\})", open(root + "/game/scripts/client/screens.gd").read(), re.S)
used = set(json.loads(categories.group(1)).values())
# The rucksack reads the two spells from the hero's kit, outside the UI scripts.
kit = open(root + "/game/scripts/player/kit.gd").read()
spells = re.search(r"const SPELLS := (\{.*?\n\})", kit, re.S)
used.update(re.findall(r'"name": "([^"]+)"', spells.group(1)))
for path in glob.glob(root + "/game/scripts/client/*.gd") + [root + "/game/scripts/core/client_main.gd"]:
    used |= {m for m in calls.findall(open(path).read()) if re.search("[A-Za-z]{2}", m)}
for line in sorted(used - set(words) - {"WHITEOUT", "ZEROES JOURNEY"}): fail("interface: " + line)
print(f"  ok   interface: {len(used)} calls, {len(words)} lines")
print("PASS" if not bad else f"FAIL {bad}"); sys.exit(bool(bad))
