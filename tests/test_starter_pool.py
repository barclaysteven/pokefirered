"""Checks for the starters offered in Oak's safari and the rival's answers."""
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADER = (ROOT / "include/starter_pool.h").read_text()
BEATS = {"TYPE_FIRE": "TYPE_GRASS", "TYPE_GRASS": "TYPE_WATER", "TYPE_WATER": "TYPE_FIRE"}
SLOT_TYPE = {"GRASS": "TYPE_GRASS", "WATER": "TYPE_WATER", "FIRE": "TYPE_FIRE"}


def lines():
    """[(slot, [three species]), ...] for every region, in table order."""
    rows = re.findall(r"\[STARTER_SLOT_(\w+)\]\s*= \{(SPECIES_[^}]*)\}", HEADER)
    return [(slot, [s.strip() for s in species.split(",")]) for slot, species in rows]


def first_type(species):
    info = (ROOT / "src/data/pokemon/species_info.h").read_text()
    block = info[info.index(f"[{species}] ="):]
    return re.search(r"\.types = \{(\w+)", block).group(1)


class Pool(unittest.TestCase):
    def test_nine_lines_matching_their_slot_type(self):
        self.assertEqual(len(lines()), 9)
        self.assertEqual(len({s for _, line in lines() for s in line}), 27)
        for slot, line in lines():
            for species in line:
                self.assertEqual(first_type(species), SLOT_TYPE[slot], species)

    def test_host_rules(self):
        cc = shutil.which("cc")
        if cc is None:
            self.skipTest("no host C compiler")
        types = {"GRASS": "TYPE_GRASS", "WATER": "TYPE_WATER", "FIRE": "TYPE_FIRE"}
        for player, rival in (("GRASS", "FIRE"), ("WATER", "GRASS"), ("FIRE", "WATER")):
            self.assertEqual(BEATS[types[rival]], types[player])
        program = r"""
#include <assert.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#include "starter_pool.h"
#include "game_mode_rules.h"
int main(void)
{
    u32 i;
    u16 region, slot;

    assert(!GameModeCatchesStarter(GAME_MODE_NORMAL));
    assert(GameModeCatchesStarter(GAME_MODE_TRAINER));
    assert(GameModeCatchesStarter(GAME_MODE_EXPLORER));
    for (i = 0; i < STARTER_POOL_SIZE; i++)
    {
        assert(FindStarter(StarterPoolSpecies(i), &region, &slot));
        assert(region * STARTER_SLOT_COUNT + slot == i);
    }
    assert(!FindStarter(SPECIES_IVYSAUR, &region, &slot));
    assert(STARTER_REGION_KANTO == 0); /* old saves hold 0 */
    assert(RivalStarterSlot(STARTER_SLOT_GRASS) == STARTER_SLOT_FIRE);
    assert(RivalStarterSlot(STARTER_SLOT_WATER) == STARTER_SLOT_GRASS);
    assert(RivalStarterSlot(STARTER_SLOT_FIRE) == STARTER_SLOT_WATER);
    assert(StarterSpecies(STARTER_REGION_JOHTO, STARTER_SLOT_FIRE) == SPECIES_CYNDAQUIL);
    assert(StarterSpecies(99, 99) == SPECIES_BULBASAUR);
    assert(RivalPartySpecies(STARTER_REGION_KANTO, SPECIES_CHARIZARD) == SPECIES_CHARIZARD);
    assert(RivalPartySpecies(STARTER_REGION_HOENN, SPECIES_CHARMELEON) == SPECIES_COMBUSKEN);
    assert(RivalPartySpecies(STARTER_REGION_JOHTO, SPECIES_BLASTOISE) == SPECIES_FERALIGATR);
    assert(RivalPartySpecies(STARTER_REGION_JOHTO, SPECIES_PIDGEY) == SPECIES_PIDGEY);
    assert(RivalPartySpecies(99, SPECIES_SQUIRTLE) == SPECIES_SQUIRTLE);
    assert(UltimateMoveSlot(STARTER_REGION_HOENN, SPECIES_SCEPTILE) == STARTER_SLOT_GRASS);
    assert(UltimateMoveSlot(STARTER_REGION_HOENN, SPECIES_CHARIZARD) == STARTER_SLOT_FIRE);
    assert(UltimateMoveSlot(STARTER_REGION_KANTO, SPECIES_SCEPTILE) == STARTER_SLOT_COUNT);
    assert(UltimateMoveSlot(STARTER_REGION_JOHTO, SPECIES_CHIKORITA) == STARTER_SLOT_COUNT);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp, "t.c")
            source.write_text(program)
            binary = str(pathlib.Path(tmp, "t"))
            subprocess.run([cc, "-I", str(ROOT / "include"), str(source), "-o", binary], check=True)
            subprocess.run([binary], check=True)


class RivalParties(unittest.TestCase):
    def test_every_rival_starter_belongs_to_a_class_that_gets_swapped(self):
        # A Kanto starter on the rival under another class would not be swapped.
        trainers = (ROOT / "src/data/trainers.h").read_text()
        parties = (ROOT / "src/data/trainer_parties.h").read_text()
        kanto = {s for _, line in lines()[:3] for s in line}
        swapped = {"TRAINER_CLASS_RIVAL_EARLY", "TRAINER_CLASS_RIVAL_LATE", "TRAINER_CLASS_CHAMPION"}
        checked = 0
        for name, block in re.findall(r"\[(TRAINER_(?:RIVAL|CHAMPION)_\w+)\] = \{(.*?)\n    \}", trainers, re.S):
            party = re.search(r"(sParty_\w+)", block).group(1)
            body = parties[parties.index(party + "[]"):]
            body = body[:body.index("\n};")]
            self.assertTrue(kanto & set(re.findall(r"SPECIES_\w+", body)), name)
            self.assertIn(re.search(r"\.trainerClass = (\w+)", block).group(1), swapped, name)
            checked += 1
        self.assertEqual(checked, 27)


class SafariStory(unittest.TestCase):
    def test_only_the_safari_modes_leave_the_table(self):
        lab = (ROOT / "data/maps/PalletTown_ProfessorOaksLab/scripts.inc").read_text()
        self.assertIn("goto_if_eq VAR_RESULT, TRUE, PalletTown_ProfessorOaksLab_EventScript_LeaveForSafari", lab)

    def test_safari_has_no_way_out_but_catching(self):
        safari = json.loads((ROOT / "data/maps/PalletTown_OaksSafari/map.json").read_text())
        self.assertEqual(safari["warp_events"], [])
        self.assertIsNone(safari["connections"])


if __name__ == "__main__":
    unittest.main()
