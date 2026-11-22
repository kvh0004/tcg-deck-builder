"""Cardfight!! Vanguard Standard (Nation Fight) deck validator.

This module is intentionally isolated from Flask/database storage so additional
TCGs can implement the same validator interface without changing deck APIs.
"""
import re

# Official Standard restrictions shown on Bushiroad's Fighter's Rules page
# (including restrictions marked applicable from May 1, 2026).
LIMITS = {
    "stealth fiend, izasaou": 2,
    "stealth dragon, fuurai": 1,
    "vairlord": 1,
    "trickmoon": 1,
    "vyrgilla, “rewrite form: alfknights”": 2,
    "vyrgilla, \"rewrite form: alfknights\"": 2,
    "summon crow mage, corvoll": 2,
    "lightning heat monster, moeflash": 1,
    "magic of colored flame, rerelihm": 1,
}
BANNED = {
    "defensing roar",
    "aurora battle princess, derii violet",
    "bustling bleachers",
    "knight of excision, diorruing",
    "magic of cycling wind, parryris",
    "hymn brimming with mercy",
    "sleeve tugging belle",
    "strange food preparation",
    "flowering sweet shop",
}
CHOICE_GROUPS = [
    {"demon stealth dragon, shiranui “oboro”", "dragon deity king of resurgence, dragveda"},
    {"dragon deity king of resurgence, dragveda", "sealed blaze of arbitration, bavsargra aksayya"},
    {"rewrite the star, vyrgilla", "dragritter, nirmihn"},
    {"sugary and scary land, heartluru", "spiritual king of ignition, valnout"},
    {"aiding monster, tectien", "aux machine monster, savoied"},
    {"dragheart, luard", "cerrgaon"},
    {"cerrgaon", "fated one of miracles, rezael"},
    {"harvest elf", "rotting usurp dragon"},
]


def norm(value):
    return re.sub(r"\s+", " ", str(value or "").strip().casefold())


def trigger_kind(card):
    trigger_fields = " ".join(str(card.get(key) or "") for key in ("trigger_type", "skill_icon")).casefold()
    text = trigger_fields + " " + str(card.get("card_kind") or "").casefold()
    if "over" in trigger_fields and ("trigger" in trigger_fields or trigger_fields.strip() == "over"):
        return "over"
    for needle, kind in (("heal", "heal"), ("critical", "critical"), ("draw", "draw"), ("front", "front")):
        if needle in trigger_fields and ("trigger" in trigger_fields or trigger_fields.strip() in {needle, needle + " trigger"}):
            return kind
    return None


def validate_standard(deck, cards):
    errors, warnings = [], []
    main = [c for c in cards if c.get("section") == "main"]
    ride = [c for c in cards if c.get("section") == "ride"]
    main_count = sum(int(c["quantity"]) for c in main)
    ride_count = sum(int(c["quantity"]) for c in ride)
    total_triggers = {"over": 0, "heal": 0, "critical": 0, "draw": 0, "front": 0}
    all_by_name = {}
    all_cards = main + ride

    if main_count != 50:
        errors.append(f"Main deck must contain exactly 50 cards (currently {main_count}).")
    if len(ride) == 0:
        errors.append("Ride deck is empty. Add one grade 0, 1, 2, and 3 unit.")

    # Standard ride deck variants. The crest is a separate, non-card item.
    ride_grades = {}
    for card in ride:
        ride_grades.setdefault(card.get("grade"), []).append(card)
    grade0_names = [norm(c.get("card_name")) for c in ride_grades.get(0, [])]
    ride_text = " ".join(
        norm(c.get("card_name")) + " " + norm(c.get("card_kind")) + " " +
        norm(c.get("skill_text")) + " " + norm(c.get("race")) for c in ride
    )
    is_griphosid = any("griphosid" in name for name in grade0_names)
    is_sephirosid = any("sephirosid" in name for name in grade0_names)
    is_training_equipment = any("training equipment" in norm(c.get("card_name")) for c in ride)
    is_buddyfight = "buddyfight" in norm(getattr(deck, "nation", "")) or "buddyfight" in ride_text

    if is_griphosid:
        if ride_count != 5:
            errors.append(f"Griphosid ride deck requires 5 cards plus its crest (currently {ride_count} cards).")
        g0 = [c for c in ride if c.get("grade") == 0 and "griphosid" in norm(c.get("card_name"))]
        if sum(int(c["quantity"]) for c in g0) != 1:
            errors.append("Griphosid ride deck requires exactly one grade 0 Griphosid.")
        for grade in (1, 2, 3):
            candidates = [c for c in ride if c.get("grade") == grade and "calamity" in (norm(c.get("card_name")) + " " + norm(c.get("card_kind")) + " " + norm(c.get("skill_text")))]
            if sum(int(c["quantity"]) for c in candidates) != 1:
                errors.append(f"Griphosid ride deck requires one grade {grade} Calamity card.")
        if sum(int(c["quantity"]) for c in ride if trigger_kind(c) == "over") != 1:
            errors.append("Griphosid ride deck requires exactly one Over Trigger.")
    elif is_sephirosid:
        if ride_count != 4:
            errors.append(f"Sephirosid ride deck requires 4 cards plus its crest (currently {ride_count}).")
        if sum(int(c["quantity"]) for c in ride if c.get("grade") == 0 and "sephirosid" in norm(c.get("card_name"))) != 1:
            errors.append("Sephirosid ride deck requires exactly one grade 0 Sephirosid.")
        for grade in (1, 2, 3):
            candidates = [c for c in ride if c.get("grade") == grade and "blessing" in (norm(c.get("card_name")) + " " + norm(c.get("card_kind")) + " " + norm(c.get("skill_text")))]
            if sum(int(c["quantity"]) for c in candidates) != 1:
                errors.append(f"Sephirosid ride deck requires one grade {grade} Blessing card.")
    elif is_training_equipment:
        training = [c for c in ride if "training equipment" in norm(c.get("card_name"))]
        units = [c for c in ride if c not in training]
        if ride_count != 5 or sum(int(c["quantity"]) for c in training) != 1 or len(units) != 4:
            errors.append("Touken Ranbu Training Equipment ride deck requires Training Equipment and four unit cards, plus its crest.")
        else:
            for grade in (0, 1, 2):
                if sum(int(c["quantity"]) for c in units if c.get("grade") == grade) != 1:
                    errors.append(f"Training Equipment ride deck requires one unit of grade {grade}.")
            if len({norm(c.get("card_name")) for c in units}) != 4:
                errors.append("The four Training Equipment ride-deck units must have different card names.")
            if not any("kiwame" not in norm(c.get("card_name")) for c in units):
                errors.append("Training Equipment ride deck needs a unit without 'Kiwame' in its name.")
    else:
        expected_ride_count = 5 if is_buddyfight else 4
        if ride_count != expected_ride_count:
            suffix = " plus one Buddy Monster" if is_buddyfight else ""
            errors.append(f"Ride deck requires {expected_ride_count} card entries{suffix} plus its crest (currently {ride_count}).")
        for card in ride:
            kind = norm(card.get("card_kind"))
            if "order" in kind or "order" in norm(card.get("skill_icon")):
                errors.append(f"{card['card_name']} is an order and cannot be used in a normal ride deck.")
            if card.get("grade") not in (0, 1, 2, 3):
                if not is_buddyfight:
                    errors.append(f"{card['card_name']} is not a grade 0–3 ride-deck unit.")
        for grade in (0, 1, 2, 3):
            count = sum(int(c["quantity"]) for c in ride if c.get("grade") == grade)
            if count != 1:
                errors.append(f"Ride deck must contain exactly one grade {grade} card (currently {count}).")
        if grade0_names and any("the dragon of dojima, kazuma kiryu" in name for name in grade0_names):
            for card in ride:
                if card.get("grade") in (1, 2, 3) and "yakuza" not in norm(card.get("race")):
                    errors.append(f"{card['card_name']} must be a Yakuza unit when using Kazuma Kiryu as the first vanguard.")

    # Nation matching. Nationless cards are permitted by the official rules.
    selected_nation = norm(getattr(deck, "nation", ""))
    if not selected_nation:
        errors.append("Choose a nation for this Standard deck.")
    for card in all_cards:
        card_nation = norm(card.get("nation"))
        if card_nation and card_nation not in {selected_nation, "none", "nationless"}:
            errors.append(f"{card['card_name']} belongs to {card['nation']}, not {getattr(deck, 'nation', 'the selected nation')}.")

    # D regulation card pool (the imported DB is D-filtered; keep this check explicit).
    for card in all_cards:
        regulation = norm(card.get("regulation"))
        if regulation and regulation != "d":
            errors.append(f"{card['card_name']} ({card['card_number']}) is not marked D regulation.")

    # Copy limit applies across both main and ride decks.
    for card in all_cards:
        name = norm(card.get("card_name"))
        all_by_name[name] = all_by_name.get(name, 0) + int(card["quantity"])
    for name, count in all_by_name.items():
        if count > 4:
            errors.append(f"Maximum 4 copies of {name.title()} across the main and ride decks (currently {count}).")

    # Trigger counts include both deck sections.
    for card in all_cards:
        kind = trigger_kind(card)
        if kind:
            total_triggers[kind] += int(card["quantity"])
    trigger_total = sum(total_triggers.values())
    if trigger_total != 16:
        errors.append(f"Main deck and ride deck must contain exactly 16 triggers combined (currently {trigger_total}).")
    if total_triggers["over"] > 1:
        errors.append("You may include at most 1 Over Trigger.")
    if total_triggers["heal"] > 4:
        errors.append("You may include at most 4 Heal Triggers.")
    for kind in ("critical", "draw", "front"):
        if total_triggers[kind] > 8:
            errors.append(f"You may include at most 8 {kind.title()} Triggers.")

    # Standard Fighter's Rules restriction list.
    for card in all_cards:
        name = norm(card.get("card_name"))
        if name in BANNED:
            errors.append(f"{card['card_name']} is currently restricted and cannot be included in Standard.")
    for name, limit in LIMITS.items():
        actual_name = name.replace("f uurai", "fu urai")
        count = sum(int(c["quantity"]) for c in all_cards if norm(c.get("card_name")) in {name, actual_name})
        if count > limit:
            errors.append(f"{name.title()} is restricted to {limit} copy/copies (currently {count}).")
    for group in CHOICE_GROUPS:
        included = {norm(c.get("card_name")) for c in all_cards if norm(c.get("card_name")) in group and int(c["quantity"]) > 0}
        if len(included) > 1:
            errors.append("Choice restriction: include only one of these cards: " + " / ".join(sorted(x.title() for x in included)) + ".")

    stats = {
        "main_cards": main_count,
        "ride_cards": ride_count,
        "total_triggers": trigger_total,
        "triggers": total_triggers,
        "ride_grades": {str(g): sum(int(c["quantity"]) for c in ride_grades.get(g, [])) for g in (0, 1, 2, 3)},
        "nation": getattr(deck, "nation", ""),
        "format": "Standard – Nation Fight",
    }
    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings, "stats": stats,
            "rules_source": "Bushiroad Fighter’s Rules – Standard / Nation Fight"}
