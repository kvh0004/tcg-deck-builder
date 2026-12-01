
from collections import Counter
from app import app, get_eligible_cards, filter_cards_by_strategy
from games.vanguard import trigger_kind
from app import generate_ride_deck
from app import generate_triggers
from app import generate_main_deck

with app.app_context():
    eligible_cards = get_eligible_cards("Dragon Empire")

    selected_cards = filter_cards_by_strategy(
        eligible_cards,
        "Dragon Empire aggressive deck focused on powerful attacks and critical triggers"
    )

    print("Trigger candidates:", sum(
        1 for card in eligible_cards
        if card.trigger_type and "trigger" in card.trigger_type.lower()
    ))

    print("Ride candidates:", sum(
        1 for card in eligible_cards
        if str(card.card_kind) == "1"
        and card.grade is not None
        and str(card.grade) in ["0", "1", "2", "3"]
    ))

    print("Strategy matches:", sum(
        1 for card in eligible_cards
        if any(
            keyword in " ".join([
                str(card.card_name or ""),
                str(card.skill_text or ""),
                str(card.race or "")
            ]).lower()
            for keyword in [
                "dragon", "empire", "aggressive",
                "powerful", "attacks", "critical", "triggers"
            ]
            if len(keyword) > 3
        )
    ))

    print("Eligible cards:", len(eligible_cards))
    print("Selected cards:", len(selected_cards))

    print("\nTrigger types:")
    print(Counter(str(card.trigger_type) for card in eligible_cards))

    print("\nSkill icons:")
    print(Counter(str(card.skill_icon) for card in eligible_cards))

    print("\nCard kinds:")
    print(Counter(str(card.card_kind) for card in eligible_cards))

    print("\nExample cards by card kind:")

    for kind in sorted(set(str(card.card_kind) for card in eligible_cards)):
        examples = [
            card.card_name
            for card in eligible_cards
            if str(card.card_kind) == kind
        ][:5]

        print(f"Kind {kind}: {examples}")

    print("\nGrades by card kind:")

    for kind in sorted(set(str(card.card_kind) for card in eligible_cards)):
        grades = Counter(
            str(card.grade)
            for card in eligible_cards
            if str(card.card_kind) == kind
        )

        print(f"Kind {kind}: {grades}")

    print("\nRecognized trigger examples:")

    for trigger in ["heal", "critical", "draw", "front", "over"]:
        examples = [
            card for card in eligible_cards
            if trigger_kind({
                "trigger_type": card.trigger_type,
                "skill_icon": card.skill_icon,
                "card_kind": card.card_kind
            }) == trigger
        ][:5]

        print(f"\n{trigger.upper()}:")

        for card in examples:
            print(
                f"Name: {card.card_name} | "
                f"Trigger: {card.trigger_type} | "
                f"Icon: {card.skill_icon} | "
                f"Kind: {card.card_kind}"
            )

    print("\nRide deck candidate examples:")

    for grade in ["0", "1", "2", "3"]:
        examples = [
            card for card in eligible_cards
            if str(card.card_kind) == "1"
            and str(card.grade) == grade
        ][:10]

        print(f"\nGrade {grade}:")

        for card in examples:
            print(
                f"ID: {card.id} | "
                f"Name: {card.card_name} | "
                f"Nation: {card.nation} | "
                f"Race: {card.race}"
            )

    print("\nGenerated ride deck:")

    ride_deck = generate_ride_deck(eligible_cards)

    for card in ride_deck:
        print(
            f"Grade: {card.grade} | "
            f"ID: {card.id} | "
            f"Name: {card.card_name}"
        )


    print("\nGenerated triggers:")

    generated_triggers = generate_triggers(eligible_cards)

    for card in generated_triggers:
        print(
            f"ID: {card.id} | "
            f"Name: {card.card_name} | "
            f"Trigger: {card.trigger_type}"
        )

    print("Total triggers:", len(generated_triggers))


    print("\nGenerated main deck:")

    main_deck = generate_main_deck(
        eligible_cards,
        selected_cards,
        generated_triggers,
        reserved_cards=ride_deck
    )

    print("Main deck cards:", len(main_deck))

    all_cards = ride_deck + generated_triggers + main_deck

    copy_counts = Counter(
        card.card_name.strip().casefold()
        for card in all_cards
    )

    print("Combined deck and ride deck cards:", len(all_cards))

    print("Names exceeding 4 copies:", [
        name for name, count in copy_counts.items()
        if count > 4
    ])
