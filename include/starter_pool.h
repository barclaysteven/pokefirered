#ifndef GUARD_STARTER_POOL_H
#define GUARD_STARTER_POOL_H

// The starters Oak's safari can offer in Trainer and Explorer modes, and the
// rival's answer to each. No game state, so tests/ can compile this on the host.
// Include after u8/u16 are defined.

#include "constants/species.h"

// Saved in VAR_STARTER_REGION. Kanto must stay 0: older saves read as this.
enum
{
    STARTER_REGION_KANTO,
    STARTER_REGION_JOHTO,
    STARTER_REGION_HOENN,
    STARTER_REGION_COUNT
};

// The values VAR_STARTER_MON has always held. The rival's trainer IDs and the
// roaming beast are chosen by it, so every region uses the same three.
enum
{
    STARTER_SLOT_GRASS,
    STARTER_SLOT_WATER,
    STARTER_SLOT_FIRE,
    STARTER_SLOT_COUNT
};

#define STARTER_STAGE_COUNT 3
#define STARTER_POOL_SIZE (STARTER_REGION_COUNT * STARTER_SLOT_COUNT)

static const u16 sStarterLines[STARTER_REGION_COUNT][STARTER_SLOT_COUNT][STARTER_STAGE_COUNT] =
{
    [STARTER_REGION_KANTO] =
    {
        [STARTER_SLOT_GRASS] = {SPECIES_BULBASAUR, SPECIES_IVYSAUR, SPECIES_VENUSAUR},
        [STARTER_SLOT_WATER] = {SPECIES_SQUIRTLE, SPECIES_WARTORTLE, SPECIES_BLASTOISE},
        [STARTER_SLOT_FIRE]  = {SPECIES_CHARMANDER, SPECIES_CHARMELEON, SPECIES_CHARIZARD},
    },
    [STARTER_REGION_JOHTO] =
    {
        [STARTER_SLOT_GRASS] = {SPECIES_CHIKORITA, SPECIES_BAYLEEF, SPECIES_MEGANIUM},
        [STARTER_SLOT_WATER] = {SPECIES_TOTODILE, SPECIES_CROCONAW, SPECIES_FERALIGATR},
        [STARTER_SLOT_FIRE]  = {SPECIES_CYNDAQUIL, SPECIES_QUILAVA, SPECIES_TYPHLOSION},
    },
    [STARTER_REGION_HOENN] =
    {
        [STARTER_SLOT_GRASS] = {SPECIES_TREECKO, SPECIES_GROVYLE, SPECIES_SCEPTILE},
        [STARTER_SLOT_WATER] = {SPECIES_MUDKIP, SPECIES_MARSHTOMP, SPECIES_SWAMPERT},
        [STARTER_SLOT_FIRE]  = {SPECIES_TORCHIC, SPECIES_COMBUSKEN, SPECIES_BLAZIKEN},
    },
};

// The first-stage starter for a region and slot. Out-of-range values read as 0.
static inline u16 StarterSpecies(u16 region, u16 slot)
{
    if (region >= STARTER_REGION_COUNT)
        region = STARTER_REGION_KANTO;
    if (slot >= STARTER_SLOT_COUNT)
        slot = STARTER_SLOT_GRASS;
    return sStarterLines[region][slot][0];
}

// The species at a pool index, 0 to STARTER_POOL_SIZE - 1.
static inline u16 StarterPoolSpecies(u16 index)
{
    index %= STARTER_POOL_SIZE;
    return sStarterLines[index / STARTER_SLOT_COUNT][index % STARTER_SLOT_COUNT][0];
}

// Where a first-stage starter sits. Returns 0 for anything else.
static inline u8 FindStarter(u16 species, u16 *region, u16 *slot)
{
    u32 r, s;

    for (r = 0; r < STARTER_REGION_COUNT; r++)
    {
        for (s = 0; s < STARTER_SLOT_COUNT; s++)
        {
            if (sStarterLines[r][s][0] == species)
            {
                *region = r;
                *slot = s;
                return 1;
            }
        }
    }
    return 0;
}

// The slot whose type beats the player's: fire, grass, water respectively.
static inline u8 RivalStarterSlot(u16 playerSlot)
{
    if (playerSlot == STARTER_SLOT_WATER)
        return STARTER_SLOT_GRASS;
    if (playerSlot == STARTER_SLOT_FIRE)
        return STARTER_SLOT_WATER;
    return STARTER_SLOT_FIRE;
}

// Rival parties are written with Kanto starters. Returns the same slot and
// stage from the player's region; any other species is returned unchanged.
static inline u16 RivalPartySpecies(u16 region, u16 species)
{
    u32 slot, stage;

    if (region >= STARTER_REGION_COUNT)
        return species;
    for (slot = 0; slot < STARTER_SLOT_COUNT; slot++)
    {
        for (stage = 0; stage < STARTER_STAGE_COUNT; stage++)
        {
            if (sStarterLines[STARTER_REGION_KANTO][slot][stage] == species)
                return sStarterLines[region][slot][stage];
        }
    }
    return species;
}

// The slot of a fully evolved starter the player may teach the ultimate move:
// Kanto's, or their own region's. STARTER_SLOT_COUNT for anything else.
static inline u8 UltimateMoveSlot(u16 region, u16 species)
{
    u32 slot;

    for (slot = 0; slot < STARTER_SLOT_COUNT; slot++)
    {
        if (sStarterLines[STARTER_REGION_KANTO][slot][STARTER_STAGE_COUNT - 1] == species)
            return slot;
        if (region < STARTER_REGION_COUNT && sStarterLines[region][slot][STARTER_STAGE_COUNT - 1] == species)
            return slot;
    }
    return STARTER_SLOT_COUNT;
}

#endif // GUARD_STARTER_POOL_H
