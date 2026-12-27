#ifndef GUARD_GAME_MODE_RULES_H
#define GUARD_GAME_MODE_RULES_H

// The mode chosen during Professor Oak's intro, and what each one changes.
// No game state, so tests/ can compile this on the host.
// Include after u8/u16/u32 are defined.

enum
{
    GAME_MODE_NORMAL, // must stay 0: saves made before modes existed read as this
    GAME_MODE_TRAINER,
    GAME_MODE_EXPLORER,
    GAME_MODE_COUNT
};

static inline u32 GameModeStartingMoney(u8 mode)
{
    return mode == GAME_MODE_TRAINER ? 999999 : 3000;
}

// Whether the National Dex is usable from the start. This does not mean the
// story has awarded it: scripts use IsNationalDexStoryUnlocked for that.
static inline u8 GameModeHasEarlyNationalDex(u8 mode)
{
    return mode == GAME_MODE_TRAINER || mode == GAME_MODE_EXPLORER;
}

// Whether wild levels follow the lead Pokemon instead of the original ones.
static inline u8 GameModeScalesWildLevels(u8 mode)
{
    return mode == GAME_MODE_TRAINER || mode == GAME_MODE_EXPLORER;
}

// Whether the starter is caught in Oak's safari instead of picked off his table.
static inline u8 GameModeCatchesStarter(u8 mode)
{
    return mode == GAME_MODE_TRAINER || mode == GAME_MODE_EXPLORER;
}

#define LAST_KANTO_SPECIES 151

// Species past Kanto cannot be evolved into until the National Dex is usable.
static inline u8 EvolutionIsLocked(u16 targetSpecies, u8 hasNationalDex)
{
    return !hasNationalDex && targetSpecies > LAST_KANTO_SPECIES;
}

#endif // GUARD_GAME_MODE_RULES_H
