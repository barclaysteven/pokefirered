"""Normal mode rules: one-time legendaries, Mew, and a completable Kanto dex."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text()


SPECIES = {name: int(num) for name, num in re.findall(
    r"#define (SPECIES_\w+)\s+(\d+)\s*$", read("include/constants/species.h"), re.M)}
TYPE_GROUPS = read("src/data/pokemon/type_groups.h")
GROUPS = {name: re.findall(r"SPECIES_\w+", body) for name, body in re.findall(
    r"(gTypeGroup_\w+)\[\]\s*=\s*\{(.*?)\};", TYPE_GROUPS, re.S)}
# every pool a wild encounter can actually draw from
LIVE = {g for g in re.findall(r"\{MAP_\w+, ENCOUNTER_\w+, (gTypeGroup_\w+)", TYPE_GROUPS)}
LIVE.add("gTypeGroup_Rock")
WILD = {s for g in LIVE for s in GROUPS[g]}
LEGENDARIES = {"SPECIES_ARTICUNO", "SPECIES_ZAPDOS", "SPECIES_MOLTRES",
               "SPECIES_MEWTWO", "SPECIES_MEW"}


def script_species():
    """Species handed out by map scripts, prize counters and in-game trades."""
    found = set()
    for path in (ROOT / "data/maps").rglob("scripts.inc"):
        found |= set(re.findall(r"(?:givemon|giveegg|setwildbattle) (SPECIES_\w+)", path.read_text()))
    found |= set(re.findall(r"setvar VAR_TEMP_1, (SPECIES_\w+)",
                            read("data/maps/CeladonCity_GameCorner_PrizeRoom/scripts.inc")))
    found |= set(re.findall(r"\.species = (SPECIES_\w+)", read("src/data/ingame_trades.h")))
    return found


class Legendaries(unittest.TestCase):
    def test_none_are_in_wild_pools(self):
        self.assertEqual(sorted(WILD & LEGENDARIES), [])

    def test_no_pool_was_emptied(self):
        self.assertEqual(sorted(g for g in LIVE if not GROUPS[g]), [])

    def test_mew_is_one_time_and_obeys(self):
        wild = read("src/wild_encounter.c")
        self.assertIn("MON_DATA_MODERN_FATEFUL_ENCOUNTER", wild)
        self.assertIn("{SPECIES_MEW, MAP_VICTORY_ROAD_1F,", read("src/data/pokemon/special_encounters.h"))
        self.assertIn("RecordSpecialEncounterOutcome();", read("src/battle_setup.c"))


class KantoDex(unittest.TestCase):
    def test_all_151_are_obtainable(self):
        evolutions = {}
        for entry in re.split(r"\n\s*(?=\[SPECIES_)", read("src/data/pokemon/evolution.h")):
            source = re.match(r"\[(SPECIES_\w+)\]", entry.strip())
            if source:
                evolutions[source.group(1)] = re.findall(r"EVO_\w+,\s*\w+,\s*(SPECIES_\w+)", entry)
        have = WILD | script_species() | {"SPECIES_MEW"}  # Mew: Victory Road
        while True:
            new = {d for s in have for d in evolutions.get(s, [])} - have
            if not new:
                break
            have |= new
        missing = [s for s, n in SPECIES.items() if 1 <= n <= 151 and s not in have]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
