#ifndef GUARD_STARTER_POOL_H
#define GUARD_STARTER_POOL_H

// What Oak's safari offers in Trainer and Explorer modes, and the rival's
// answer to each. No game state, so tests/ can compile this on the host.
// Include after u8/u16/u32 are defined.

#include "constants/species.h"

// The values VAR_STARTER_MON has always held: the player's Kanto slot. It also
// picks which of the three rival teams is used, the one countering that slot.
enum
{
    STARTER_SLOT_GRASS, // rival team built around Charmander, no Arcanine
    STARTER_SLOT_WATER, // rival team built around Bulbasaur, no Exeggutor
    STARTER_SLOT_FIRE,  // rival team built around Squirtle, no Gyarados
    STARTER_SLOT_COUNT
};

#define STARTER_STAGE_COUNT 3
#define STARTER_TYPE_COUNT 17
#define STARTER_OPTION_COUNT 2

// A safari encounter picks a type, then one of its two species.
static const u16 sStarterPool[STARTER_TYPE_COUNT][STARTER_OPTION_COUNT] =
{
    {SPECIES_EEVEE,      SPECIES_SLAKOTH},    // Normal
    {SPECIES_CHARMANDER, SPECIES_TORCHIC},    // Fire
    {SPECIES_TOTODILE,   SPECIES_MUDKIP},     // Water
    {SPECIES_BULBASAUR,  SPECIES_TREECKO},    // Grass
    {SPECIES_MAREEP,     SPECIES_ELECTRIKE},  // Electric
    {SPECIES_SPHEAL,     SPECIES_SNORUNT},    // Ice
    {SPECIES_MACHOP,     SPECIES_MAKUHITA},   // Fighting
    {SPECIES_NIDORAN_M,  SPECIES_GULPIN},     // Poison
    {SPECIES_PHANPY,     SPECIES_TRAPINCH},   // Ground
    {SPECIES_TAILLOW,    SPECIES_GLIGAR},     // Flying
    {SPECIES_ABRA,       SPECIES_RALTS},      // Psychic
    {SPECIES_PINECO,     SPECIES_NINCADA},    // Bug
    {SPECIES_GEODUDE,    SPECIES_LARVITAR},   // Rock
    {SPECIES_GASTLY,     SPECIES_DUSKULL},    // Ghost
    {SPECIES_DRATINI,    SPECIES_BAGON},      // Dragon
    {SPECIES_HOUNDOUR,   SPECIES_POOCHYENA},  // Dark
    {SPECIES_ARON,       SPECIES_BELDUM},     // Steel
};

// Same row order as sStarterPool
static const u16 sRivalCounter[STARTER_TYPE_COUNT] =
{
    SPECIES_MACHOP,      // vs Normal
    SPECIES_TOTODILE,    // vs Fire
    SPECIES_BULBASAUR,   // vs Water
    SPECIES_CHARMANDER,  // vs Grass
    SPECIES_PHANPY,      // vs Electric
    SPECIES_MAREEP,      // vs Ice
    SPECIES_ABRA,        // vs Fighting
    SPECIES_PHANPY,      // vs Poison
    SPECIES_TOTODILE,    // vs Ground
    SPECIES_GEODUDE,     // vs Flying
    SPECIES_HOUNDOUR,    // vs Psychic
    SPECIES_CHARMANDER,  // vs Bug
    SPECIES_TOTODILE,    // vs Rock
    SPECIES_HOUNDOUR,    // vs Ghost
    SPECIES_SPHEAL,      // vs Dragon
    SPECIES_TOTODILE,    // vs Dark
    SPECIES_MACHOP,      // vs Steel
};

struct RivalLine
{
    u16 stages[STARTER_STAGE_COUNT]; // two-stage lines repeat their last
    u8 teamSlot;                     // STARTER_SLOT_*: the team that suits it
};

static const struct RivalLine sRivalLines[] =
{
    {{SPECIES_BULBASAUR, SPECIES_IVYSAUR, SPECIES_VENUSAUR},      STARTER_SLOT_WATER},
    {{SPECIES_CHARMANDER, SPECIES_CHARMELEON, SPECIES_CHARIZARD}, STARTER_SLOT_GRASS},
    {{SPECIES_TOTODILE, SPECIES_CROCONAW, SPECIES_FERALIGATR},    STARTER_SLOT_FIRE},
    {{SPECIES_SPHEAL, SPECIES_SEALEO, SPECIES_WALREIN},           STARTER_SLOT_FIRE},
    {{SPECIES_HOUNDOUR, SPECIES_HOUNDOOM, SPECIES_HOUNDOOM},      STARTER_SLOT_GRASS},
    {{SPECIES_MACHOP, SPECIES_MACHOKE, SPECIES_MACHAMP},          STARTER_SLOT_GRASS},
    {{SPECIES_PHANPY, SPECIES_DONPHAN, SPECIES_DONPHAN},          STARTER_SLOT_GRASS},
    {{SPECIES_MAREEP, SPECIES_FLAAFFY, SPECIES_AMPHAROS},         STARTER_SLOT_GRASS},
    {{SPECIES_ABRA, SPECIES_KADABRA, SPECIES_ALAKAZAM},           STARTER_SLOT_GRASS},
    {{SPECIES_GEODUDE, SPECIES_GRAVELER, SPECIES_GOLEM},          STARTER_SLOT_GRASS},
};

#define RIVAL_LINE_COUNT (sizeof(sRivalLines) / sizeof(sRivalLines[0]))

// The Kanto starters by slot: what the original rival parties are written with.
static const u16 sKantoStarterLines[STARTER_SLOT_COUNT][STARTER_STAGE_COUNT] =
{
    [STARTER_SLOT_GRASS] = {SPECIES_BULBASAUR, SPECIES_IVYSAUR, SPECIES_VENUSAUR},
    [STARTER_SLOT_WATER] = {SPECIES_SQUIRTLE, SPECIES_WARTORTLE, SPECIES_BLASTOISE},
    [STARTER_SLOT_FIRE]  = {SPECIES_CHARMANDER, SPECIES_CHARMELEON, SPECIES_CHARIZARD},
};

// VAR_STARTER_CATCH holds 0 when nothing was caught (Normal mode, older saves),
// otherwise one of these ids, 1 to STARTER_TYPE_COUNT * STARTER_OPTION_COUNT.
static inline u16 StarterCatchId(u16 species)
{
    u32 type, option;

    for (type = 0; type < STARTER_TYPE_COUNT; type++)
    {
        for (option = 0; option < STARTER_OPTION_COUNT; option++)
        {
            if (sStarterPool[type][option] == species)
                return 1 + type * STARTER_OPTION_COUNT + option;
        }
    }
    return 0;
}

static inline u8 IsStarterCatchId(u16 id)
{
    return id >= 1 && id <= STARTER_TYPE_COUNT * STARTER_OPTION_COUNT;
}

// The species the player started with. Without a catch, the Kanto slot's.
static inline u16 StarterSpecies(u16 id, u16 slot)
{
    if (IsStarterCatchId(id))
        return sStarterPool[(id - 1) / STARTER_OPTION_COUNT][(id - 1) % STARTER_OPTION_COUNT];
    if (slot >= STARTER_SLOT_COUNT)
        slot = STARTER_SLOT_GRASS;
    return sKantoStarterLines[slot][0];
}

// The rival's line for a catch, or NULL (0) if nothing was caught.
static inline const struct RivalLine *RivalLineForCatch(u16 id)
{
    u32 i;

    if (IsStarterCatchId(id))
    {
        for (i = 0; i < RIVAL_LINE_COUNT; i++)
        {
            if (sRivalLines[i].stages[0] == sRivalCounter[(id - 1) / STARTER_OPTION_COUNT])
                return &sRivalLines[i];
        }
    }
    return 0;
}

// Rival parties are written with Kanto starters. After a catch, returns the
// same stage of the rival's line; any other species is returned unchanged.
static inline u16 RivalPartySpecies(u16 id, u16 species)
{
    const struct RivalLine *line = RivalLineForCatch(id);
    u32 slot, stage;

    if (line == 0)
        return species;
    for (slot = 0; slot < STARTER_SLOT_COUNT; slot++)
    {
        for (stage = 0; stage < STARTER_STAGE_COUNT; stage++)
        {
            if (sKantoStarterLines[slot][stage] == species)
                return line->stages[stage];
        }
    }
    return species;
}

// Some have no attack at level 5, so as a starter they are also given Tackle.
static inline u8 StarterNeedsTackle(u16 species)
{
    return species == SPECIES_ABRA || species == SPECIES_RALTS;
}

// The slot of a fully evolved starter the player may teach the ultimate move:
// Kanto's, or the Johto or Hoenn one they caught. Otherwise STARTER_SLOT_COUNT.
static inline u8 UltimateMoveSlot(u16 id, u16 species)
{
    static const u16 caughtFinals[][3] = // caught, fully evolved, slot
    {
        {SPECIES_TOTODILE, SPECIES_FERALIGATR, STARTER_SLOT_WATER},
        {SPECIES_MUDKIP,   SPECIES_SWAMPERT,   STARTER_SLOT_WATER},
        {SPECIES_TORCHIC,  SPECIES_BLAZIKEN,   STARTER_SLOT_FIRE},
        {SPECIES_TREECKO,  SPECIES_SCEPTILE,   STARTER_SLOT_GRASS},
    };
    u32 i;

    for (i = 0; i < STARTER_SLOT_COUNT; i++)
    {
        if (sKantoStarterLines[i][STARTER_STAGE_COUNT - 1] == species)
            return i;
    }
    for (i = 0; i < sizeof(caughtFinals) / sizeof(caughtFinals[0]); i++)
    {
        if (IsStarterCatchId(id) && StarterSpecies(id, 0) == caughtFinals[i][0] && species == caughtFinals[i][1])
            return caughtFinals[i][2];
    }
    return STARTER_SLOT_COUNT;
}

#endif // GUARD_STARTER_POOL_H
