"""Evolutions into non-Kanto species wait for the National Dex."""
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text()


class EvolutionLock(unittest.TestCase):
    def test_rule(self):
        cc = shutil.which("cc")
        if cc is None:
            self.skipTest("no host C compiler")
        program = r"""
#include <assert.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#include "game_mode_rules.h"
int main(void)
{
    assert(!EvolutionIsLocked(151, 0));  /* Mew, the last Kanto species */
    assert(EvolutionIsLocked(152, 0));
    assert(!EvolutionIsLocked(152, 1));
    assert(!EvolutionIsLocked(0, 0));    /* no evolution at all */
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp, "lock.c")
            binary = pathlib.Path(tmp, "lock")
            source.write_text(program)
            subprocess.run([cc, "-Wall", "-Werror", "-I", str(ROOT / "include"),
                            str(source), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_every_evolution_lookup_applies_it(self):
        source = read("src/pokemon.c")
        start = source.index("u16 GetEvolutionTargetSpecies(")
        body = source[start:source.index("\n}\n", start)]
        self.assertIn("EvolutionIsLocked(targetSpecies, IsNationalPokedexEnabled())", body)
        # a single exit, apart from the Everstone's "no evolution"
        self.assertEqual(re.findall(r"return (\w+);", body), ["0", "targetSpecies"])


if __name__ == "__main__":
    unittest.main()
