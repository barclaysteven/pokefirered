"""Data and rule checks for the fork's type-based encounters.

Run from the repo root:  python3 -m unittest discover -s tests
"""
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text()


SPECIES = {name: int(num) for name, num in re.findall(
    r"#define (SPECIES_\w+)\s+(\d+)\s*$", read("include/constants/species.h"), re.M)}
TYPE_GROUPS = read("src/data/pokemon/type_groups.h")
GROUPS = {name: re.findall(r"SPECIES_\w+", body) for name, body in re.findall(
    r"(gTypeGroup_\w+)\[\]\s*=\s*\{(.*?)\};", TYPE_GROUPS, re.S)}
ROWS = re.findall(r"\{\s*(MAP_\w+),\s*(ENCOUNTER_\w+),\s*(gTypeGroup_\w+)", TYPE_GROUPS)


class SpeciesData(unittest.TestCase):
    def test_every_referenced_species_has_stats(self):
        defined = set(re.findall(r"\[(SPECIES_\w+)\]\s*=", read("src/data/pokemon/species_info.h")))
        sources = ["src/data/trainer_parties.h", "src/roamer.c",
                   "data/maps/FiveIsland_WaterLabyrinth/scripts.inc"]
        used = {s for path in sources for s in re.findall(r"SPECIES_\w+", read(path))}
        used -= {"SPECIES_NONE", "SPECIES_EGG"}
        self.assertEqual(sorted(used - defined), [])


class EncounterTable(unittest.TestCase):
    def test_every_wild_map_has_a_row(self):
        kinds = {"land_mons": "ENCOUNTER_LAND", "water_mons": "ENCOUNTER_WATER",
                 "fishing_mons": "ENCOUNTER_FISHING"}
        data = json.loads(read("src/data/wild_encounters.json"))
        wanted = {(entry["map"], kind)
                  for entry in data["wild_encounter_groups"][0]["encounters"]
                  for key, kind in kinds.items() if key in entry}
        have = {(m, kind) for m, kind, _ in ROWS}
        self.assertEqual(sorted(wanted - have), [])

    def test_no_duplicate_rows(self):
        keys = [(m, kind) for m, kind, _ in ROWS]
        self.assertEqual(sorted({k for k in keys if keys.count(k) > 1}), [])

    def test_pools_are_kanto_only_without_mew(self):
        bad = {s for pool in GROUPS.values() for s in pool if not 1 <= SPECIES[s] <= 150}
        self.assertEqual(sorted(bad), [])

    def test_fishing_pools_start_with_magikarp(self):
        for m, kind, group in ROWS:
            if kind == "ENCOUNTER_FISHING":
                self.assertEqual(GROUPS[group][0], "SPECIES_MAGIKARP", m)


class Evolutions(unittest.TestCase):
    def test_no_evolution_needs_a_trade(self):
        self.assertNotIn("EVO_TRADE", read("src/data/pokemon/evolution.h"))


class Rules(unittest.TestCase):
    """Compiles the pure C helpers for the host and checks their output."""

    def test_level_and_rod_rules(self):
        cc = shutil.which("cc")
        if cc is None:
            self.skipTest("no host C compiler")
        program = r"""
#include <assert.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#include "type_encounter_rules.h"
int main(void)
{
    u32 roll;
    for (roll = 0; roll < 65536; roll++)
    {
        u8 mid = TypeEncounterLevel(20, roll);
        u8 low = TypeEncounterLevel(1, roll);
        u8 high = TypeEncounterLevel(100, roll);
        assert(mid >= 18 && mid <= 22);
        assert(low >= 2 && low <= 3);
        assert(high >= 98 && high <= 100);
    }
    assert(TypeEncounterLevel(20, 0) == 18);
    assert(TypeEncounterLevel(20, 4) == 22);
    assert(TypeEncounterRodPoolSize(7, 0) == 1);
    assert(TypeEncounterRodPoolSize(7, 1) == 4);
    assert(TypeEncounterRodPoolSize(7, 2) == 7);
    assert(TypeEncounterRodPoolSize(1, 1) == 1);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp, "rules.c")
            binary = pathlib.Path(tmp, "rules")
            source.write_text(program)
            subprocess.run([cc, "-Wall", "-Werror", "-I", str(ROOT / "include"),
                            str(source), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    unittest.main()
