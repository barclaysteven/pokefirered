PalletTown_OaksSafari_MapScripts::
	.byte 0

PalletTown_OaksSafari_EventScript_ProfOak::
	msgbox PalletTown_OaksSafari_Text_Reminder, MSGBOX_NPC
	end

@ Started from StandardWildEncounter. Repeats until something is caught.
PalletTown_OaksSafari_EventScript_Encounter::
	lockall
	special CreateStarterSafariMon
	special StartStarterSafariBattle
	waitstate
	goto_if_eq VAR_RESULT, B_OUTCOME_CAUGHT, PalletTown_OaksSafari_EventScript_Caught
	releaseall
	end

PalletTown_OaksSafari_EventScript_Caught::
	special SetStarterFromCaughtMon
	setflag FLAG_SYS_POKEMON_GET
	setflag FLAG_PALLET_LADY_NOT_BLOCKING_SIGN
	textcolor NPC_TEXT_COLOR_MALE
	msgbox PalletTown_OaksSafari_Text_WellDone
	closemessage
	setvar VAR_MAP_SCENE_PALLET_TOWN_PROFESSOR_OAKS_LAB, 10
	warp MAP_PALLET_TOWN_PROFESSOR_OAKS_LAB, 6, 5
	waitstate
	releaseall
	end
