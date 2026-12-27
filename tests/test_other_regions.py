"""Johto and Hoenn: wild distribution, legendary encounters and evolutions."""
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text()


SPECIES = {name: int(num) for name, num in re.findall(
    r"#define (SPECIES_\w+)\s+(\d+)\s*$", read("include/constants/species.h"), re.M)}
LEGENDARIES = {"SPECIES_" + n for n in (
    "RAIKOU ENTEI SUICUNE LUGIA HO_OH CELEBI REGIROCK REGICE REGISTEEL "
    "LATIAS LATIOS KYOGRE GROUDON RAYQUAZA JIRACHI DEOXYS").split()}
LATER = {s for s, n in SPECIES.items() if 152 <= n <= 411 and "OLD_UNOWN" not in s}


def generated():
    return read("src/data/pokemon/later_gen_pools.h")


def pools(scope):
    """{(map, kind): [species]} for the 'Sevii' or 'World' table."""
    text = generated()
    arrays = {name: re.findall(r"SPECIES_\w+", body) for name, body in re.findall(
        r"(sLater\w+)\[\] = \{(.*?)\};", text, re.S)}
    table = re.search(r"g%sLaterPools\[\] = \{(.*?)\n\};" % scope, text, re.S).group(1)
    return {(m, k): arrays[a] for m, k, a in re.findall(
        r"\{(MAP_\w+), (ENCOUNTER_\w+), (sLater\w+),", table)}


def kanto_wild():
    """Species in the Kanto lists that wild areas draw from."""
    text = read("src/data/pokemon/type_groups.h")
    groups = dict(re.findall(r"(gTypeGroup_\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S))
    live = set(re.findall(r"\{MAP_\w+, ENCOUNTER_\w+, (gTypeGroup_\w+)", text))
    return {s for g in live for s in re.findall(r"SPECIES_\w+", groups[g])}


def evolutions():
    result = {}
    for entry in re.split(r"\n\s*(?=\[SPECIES_)", read("src/data/pokemon/evolution.h")):
        source = re.match(r"\[(SPECIES_\w+)\]", entry.strip())
        if source:
            result[source.group(1)] = re.findall(r"EVO_\w+,\s*\w+,\s*(SPECIES_\w+)", entry)
    return result


def reachable(wild):
    evos, have = evolutions(), set(wild)
    while True:
        new = {d for s in have for d in evos.get(s, [])} - have
        if not new:
            return have
        have |= new


class Distribution(unittest.TestCase):
    def test_every_later_species_is_obtainable(self):
        for scope in ("Sevii", "World"):
            wild = {s for pool in pools(scope).values() for s in pool}
            wild |= kanto_wild()  # e.g. Golbat leads on to Crobat
            wild.add("SPECIES_UNOWN")  # Tanoby chambers keep their own slots
            self.assertEqual(sorted(LATER - LEGENDARIES - reachable(wild), key=SPECIES.get), [], scope)

    def test_no_kanto_or_legendary_species_in_the_pools(self):
        for scope in ("Sevii", "World"):
            for key, pool in pools(scope).items():
                self.assertTrue(set(pool) <= LATER - LEGENDARIES, (scope, key))

    def test_sevii_table_stays_on_the_islands(self):
        for name, _ in pools("Sevii"):
            self.assertRegex(name, r"^MAP_(MT_EMBER|(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN)_ISLAND)")

    def test_world_table_reaches_kanto(self):
        self.assertTrue(any(m == "MAP_ROUTE1" for m, _ in pools("World")))

    def test_generated_file_is_current(self):
        out = subprocess.run([sys.executable, str(ROOT / "generate_later_gen_pools.py"), "--stdout"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        self.assertEqual(out, generated())


class LegendaryEncounters(unittest.TestCase):
    def table(self):
        return re.findall(r"\{(SPECIES_\w+), (MAP_\w+), (ENCOUNTER_\w+), (\d+), (FLAG_\w+)\}",
                          read("src/data/pokemon/special_encounters.h"))

    def test_each_legendary_once_with_its_own_flag(self):
        rows = [r for r in self.table() if r[0] != "SPECIES_MEW"]
        self.assertEqual(sorted(r[0] for r in rows), sorted(LEGENDARIES))
        flags = [r[4] for r in rows]
        self.assertEqual(len(flags), len(set(flags)))

    def test_every_island_has_one_on_a_map_with_that_terrain(self):
        data = read("src/data/pokemon/type_groups.h")
        have = set(re.findall(r"\{(MAP_\w+), (ENCOUNTER_\w+),", data))
        islands = set()
        for species, name, kind, _, _ in self.table():
            if species == "SPECIES_MEW":
                continue
            self.assertIn((name, kind), have, species)
            islands.add("ONE" if "MT_EMBER" in name else name.split("_")[1])
        self.assertEqual(islands, {"ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN"})

    def test_roaming_beast_is_not_started(self):
        for path in (ROOT / "data/maps").rglob("scripts.inc"):
            self.assertNotIn("special InitRoamer", path.read_text(), path)


class Evolutions(unittest.TestCase):
    def test_nothing_needs_a_link_clock_or_contest(self):
        self.assertIsNone(re.search(r"EVO_(TRADE|FRIENDSHIP_DAY|FRIENDSHIP_NIGHT|BEAUTY)",
                                    read("src/data/pokemon/evolution.h")))

    def test_needed_stones_are_sold(self):
        shop = read("data/maps/CeladonCity_DepartmentStore_4F/scripts.inc")
        for stone in set(re.findall(r"EVO_ITEM, (ITEM_\w+)", read("src/data/pokemon/evolution.h"))):
            self.assertIn(f".2byte {stone}\n", shop)


if __name__ == "__main__":
    unittest.main()
