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
# defender type -> attacking types that are super effective against it
WEAK_TO = {
    "NORMAL": "FIGHTING", "FIRE": "WATER GROUND ROCK", "WATER": "ELECTRIC GRASS",
    "GRASS": "FIRE ICE POISON FLYING BUG", "ELECTRIC": "GROUND", "ICE": "FIRE FIGHTING ROCK STEEL",
    "FIGHTING": "FLYING PSYCHIC", "POISON": "GROUND PSYCHIC", "GROUND": "WATER GRASS ICE",
    "FLYING": "ELECTRIC ICE ROCK", "PSYCHIC": "BUG GHOST DARK", "BUG": "FIRE FLYING ROCK",
    "ROCK": "WATER GRASS FIGHTING GROUND STEEL", "GHOST": "GHOST DARK", "DRAGON": "ICE DRAGON",
    "DARK": "FIGHTING BUG", "STEEL": "FIRE FIGHTING GROUND",
}
RESISTS = {
    "FIRE": "FIRE GRASS ICE BUG STEEL", "WATER": "FIRE WATER ICE STEEL", "ICE": "ICE",
    "GROUND": "POISON ROCK ELECTRIC", "FLYING": "GRASS FIGHTING BUG GROUND",
    "PSYCHIC": "FIGHTING PSYCHIC", "STEEL": "NORMAL GRASS ICE FLYING PSYCHIC BUG ROCK DRAGON STEEL POISON",
}
IMMUNE = {"FLYING": "GROUND", "STEEL": "POISON", "DARK": "PSYCHIC", "GHOST": "NORMAL FIGHTING"}


def read(path):
    return (ROOT / path).read_text()


def table(name):
    body = HEADER[HEADER.index(name):]
    return re.findall(r"SPECIES_\w+", body[:body.index("\n};")])


def types(species):
    info = read("src/data/pokemon/species_info.h")
    block = info[info.index(f"[{species}] ="):]
    pair = re.search(r"\.types = \{TYPE_(\w+), TYPE_(\w+)\}", block).groups()
    return set(pair)


def effectiveness(attack, defender):
    result = 1.0
    for kind in types(defender):
        if attack in IMMUNE.get(kind, "").split():
            return 0.0
        if attack in WEAK_TO[kind].split():
            result *= 2
        if attack in RESISTS.get(kind, "").split():
            result /= 2
    return result


def attacks_at_level_5(species):
    pointers = read("src/data/pokemon/level_up_learnset_pointers.h")
    name = re.search(rf"\[{species}\]\s*=\s*(\w+)", pointers).group(1)
    learnsets = read("src/data/pokemon/level_up_learnsets.h")
    body = learnsets[learnsets.index(name + "[]"):]
    body = body[:body.index("LEVEL_UP_END")]
    known = [m for level, m in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+),\s*(\w+)\)", body) if int(level) <= 5][-4:]
    moves = read("src/data/battle_moves.h")
    return [m for m in known if int(re.search(r"\.power = (\d+)", moves[moves.index(f"[{m}] ="):]).group(1))]


class Pool(unittest.TestCase):
    def test_two_species_of_each_row_type(self):
        pool = table("sStarterPool[")
        self.assertEqual(len(set(pool)), 34)
        order = ("NORMAL FIRE WATER GRASS ELECTRIC ICE FIGHTING POISON GROUND FLYING "
                 "PSYCHIC BUG GEODUDE GHOST DRAGON DARK STEEL").replace("GEODUDE", "ROCK").split()
        for row, kind in enumerate(order):
            for species in pool[2 * row:2 * row + 2]:
                # Taillow is Normal/Flying and Gligar Ground/Flying: either type counts.
                self.assertIn(kind, types(species), species)

    def test_rival_advantage_except_the_known_neutral_picks(self):
        # The counters are chosen per type, so a row's second species can dodge
        # its counter. Changing that list means the pool or counters changed.
        pool, counters = table("sStarterPool["), table("sRivalCounter[")
        neutral = [s for i, s in enumerate(pool)
                   if max(effectiveness(kind, s) for kind in types(counters[i // 2])) < 2]
        self.assertEqual(neutral, ["SPECIES_SNORUNT", "SPECIES_GLIGAR", "SPECIES_POOCHYENA", "SPECIES_BELDUM"])

    def test_every_starter_can_attack(self):
        tackled = {"SPECIES_ABRA", "SPECIES_RALTS"}
        for species in set(table("sStarterPool[") + table("sRivalCounter[")):
            self.assertEqual(not attacks_at_level_5(species), species in tackled, species)

    def test_host_rules(self):
        cc = shutil.which("cc")
        if cc is None:
            self.skipTest("no host C compiler")
        program = r"""
#include <assert.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#include "starter_pool.h"
#include "game_mode_rules.h"
int main(void)
{
    u32 type, option;
    u16 id;

    assert(!GameModeCatchesStarter(GAME_MODE_NORMAL));
    assert(GameModeCatchesStarter(GAME_MODE_TRAINER));
    assert(GameModeCatchesStarter(GAME_MODE_EXPLORER));
    for (type = 0; type < STARTER_TYPE_COUNT; type++)
    {
        for (option = 0; option < STARTER_OPTION_COUNT; option++)
        {
            id = StarterCatchId(sStarterPool[type][option]);
            assert(IsStarterCatchId(id));
            assert(StarterSpecies(id, 0) == sStarterPool[type][option]);
            assert(RivalLineForCatch(id) != 0); /* every counter has a line */
            assert(RivalLineForCatch(id)->stages[0] == sRivalCounter[type]);
        }
    }
    assert(StarterCatchId(SPECIES_PIDGEY) == 0);
    /* No catch, as in Normal mode and older saves: nothing changes. */
    assert(StarterSpecies(0, STARTER_SLOT_FIRE) == SPECIES_CHARMANDER);
    assert(RivalPartySpecies(0, SPECIES_BLASTOISE) == SPECIES_BLASTOISE);
    assert(RivalPartySpecies(999, SPECIES_SQUIRTLE) == SPECIES_SQUIRTLE);
    /* The stage carries over whichever Kanto line the party was written with. */
    id = StarterCatchId(SPECIES_MAKUHITA);
    assert(RivalPartySpecies(id, SPECIES_SQUIRTLE) == SPECIES_ABRA);
    assert(RivalPartySpecies(id, SPECIES_CHARIZARD) == SPECIES_ALAKAZAM);
    assert(RivalPartySpecies(id, SPECIES_PIDGEY) == SPECIES_PIDGEY);
    assert(RivalPartySpecies(StarterCatchId(SPECIES_MAREEP), SPECIES_VENUSAUR) == SPECIES_DONPHAN);
    assert(StarterNeedsTackle(SPECIES_ABRA) && StarterNeedsTackle(SPECIES_RALTS));
    assert(!StarterNeedsTackle(SPECIES_EEVEE));
    assert(UltimateMoveSlot(StarterCatchId(SPECIES_TREECKO), SPECIES_SCEPTILE) == STARTER_SLOT_GRASS);
    assert(UltimateMoveSlot(StarterCatchId(SPECIES_TREECKO), SPECIES_CHARIZARD) == STARTER_SLOT_FIRE);
    assert(UltimateMoveSlot(0, SPECIES_SCEPTILE) == STARTER_SLOT_COUNT);
    assert(UltimateMoveSlot(StarterCatchId(SPECIES_EEVEE), SPECIES_SWAMPERT) == STARTER_SLOT_COUNT);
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
        kanto = set(table("sKantoStarterLines["))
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
