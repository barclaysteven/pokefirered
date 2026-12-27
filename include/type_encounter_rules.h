#ifndef GUARD_TYPE_ENCOUNTER_RULES_H
#define GUARD_TYPE_ENCOUNTER_RULES_H

// Pure rules for type-based wild encounters. No game state, so the tests in
// tests/ can compile them on the host. Include after u8/u16/u32 are defined.

#define TYPE_ENCOUNTER_LEVEL_SPREAD 2

// A level within +/- TYPE_ENCOUNTER_LEVEL_SPREAD of the lead, kept in 2..100.
static inline u8 TypeEncounterLevel(u8 leadLevel, u16 roll)
{
    int min = leadLevel - TYPE_ENCOUNTER_LEVEL_SPREAD;
    int max = leadLevel + TYPE_ENCOUNTER_LEVEL_SPREAD;

    if (min < 2)
        min = 2;
    if (max > 100)
        max = 100;
    return min + roll % (max - min + 1);
}

// How far into a fishing pool a rod reaches. rod: 0 old, 1 good, 2 super.
static inline u32 TypeEncounterRodPoolSize(u32 poolSize, u8 rod)
{
    if (rod == 0)
        return 1;
    if (rod == 1)
        return (poolSize + 1) / 2;
    return poolSize;
}

#endif // GUARD_TYPE_ENCOUNTER_RULES_H
