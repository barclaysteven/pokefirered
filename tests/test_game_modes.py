"""Checks for the game modes chosen during Professor Oak's intro."""
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class NationalDexStoryGates(unittest.TestCase):
    def test_scripts_only_ask_whether_the_story_awarded_the_dex(self):
        # A script using IsNationalPokedexEnabled would treat Trainer/Explorer
        # as post-game. On Indigo Plateau that blocks the Elite Four for good.
        offenders = [str(p.relative_to(ROOT)) for p in (ROOT / "data").rglob("*.inc")
                     if p.name != "specials.inc" and "IsNationalPokedexEnabled" in p.read_text()]
        self.assertEqual(offenders, [])


class IntroMenu(unittest.TestCase):
    def test_intro_asks_for_the_mode_and_saves_it(self):
        intro = (ROOT / "src/oak_speech.c").read_text()
        self.assertIn("gOakSpeech_Text_AskGameMode", intro)
        self.assertIn("gSaveBlock2Ptr->gameMode = input;", intro)


def window_tiles(path, marker):
    """(first, last + 1) video tiles of the window template following marker."""
    text = (ROOT / path).read_text()
    block = text[text.index(marker):]
    block = block[:block.index("}")]
    fields = {k: int(v, 0) for k, v in re.findall(r"\.(width|height|baseBlock) = (\w+)", block)}
    return fields["baseBlock"], fields["baseBlock"] + fields["width"] * fields["height"]


class IntroWindowMemory(unittest.TestCase):
    def test_menus_do_not_overwrite_the_message_box(self):
        # Both menus are on screen together with the question in the standard
        # message box, so their video tiles must not overlap it.
        box = window_tiles("src/new_menu_helpers.c", "sStandardTextBox_WindowTemplates[] =")
        for name in ("WIN_INTRO_GAME_MODE", "WIN_INTRO_BOYGIRL"):
            menu = window_tiles("src/oak_speech.c", f"[{name}] =")
            self.assertTrue(menu[1] <= box[0] or menu[0] >= box[1], (name, menu, box))


class ModeRules(unittest.TestCase):
    def test_rules_per_mode(self):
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
    assert(GAME_MODE_NORMAL == 0); /* old saves hold 0 in this byte */
    assert(GameModeStartingMoney(GAME_MODE_NORMAL) == 3000);
    assert(GameModeStartingMoney(GAME_MODE_TRAINER) == 999999);
    assert(GameModeStartingMoney(GAME_MODE_EXPLORER) == 3000);
    assert(!GameModeHasEarlyNationalDex(GAME_MODE_NORMAL));
    assert(GameModeHasEarlyNationalDex(GAME_MODE_TRAINER));
    assert(GameModeHasEarlyNationalDex(GAME_MODE_EXPLORER));
    assert(!GameModeHasEarlyNationalDex(200));
    assert(!GameModeScalesWildLevels(GAME_MODE_NORMAL));
    assert(GameModeScalesWildLevels(GAME_MODE_TRAINER));
    assert(GameModeScalesWildLevels(GAME_MODE_EXPLORER));
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp, "modes.c")
            binary = pathlib.Path(tmp, "modes")
            source.write_text(program)
            subprocess.run([cc, "-Wall", "-Werror", "-I", str(ROOT / "include"),
                            str(source), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    unittest.main()
