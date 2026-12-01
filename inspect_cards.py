from collections import Counter
from app import app, db, Card, get_eligible_cards, filter_cards_by_strategy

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
            for keyword in ["dragon", "empire", "aggressive", "powerful", "attacks", "critical", "triggers"]
            if len(keyword) > 3
        )
    ))

    print("Eligible cards:", len(eligible_cards))
    print("Selected cards:", len(selected_cards))

    print("Eligible cards:", len(eligible_cards))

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