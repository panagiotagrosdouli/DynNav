from language_safety_policy import LanguageSafetyConfig, LanguageSafetyPolicy


def main():
    config = LanguageSafetyConfig()
    policy = LanguageSafetyPolicy(config=config)

    base_risk = 1.0
    base_unc = 0.3

    messages = [
        "Εκεί έχει πολύ κόσμο, ειδικά στο διάδρομο.",
        "Πρόσεχε, ο διάδρομος είναι γλιστερός.",
        "There are stairs ahead, and many elderly people.",
        "Balanced corridor, nothing special here.",
        "Πρόσεχε, δεν το βλέπεις αλλά στη γωνία έχει κόσμο και παιδιά.",
    ]

    print("=== Language-Driven Safety Demo ===")
    print(f"Base risk={base_risk}, base_uncertainty={base_unc}\n")

    for i, msg in enumerate(messages):
        decision = policy.evaluate(msg)

        print(f"Message {i}: \"{msg}\"")
        print(f"  risk_scale        = {decision.risk_scale:.2f}")
        print(f"  uncertainty_scale = {decision.uncertainty_scale:.2f}")
        print(f"  new risk          = {base_risk * decision.risk_scale:.3f}")
        print(f"  new uncertainty   = {base_unc * decision.uncertainty_scale:.3f}")
        print(f"  explanation       = {decision.explanation}")
        print('  -> π.χ. ο planner αυξάνει λ ή αποφεύγει το συγκεκριμένο corridor.\n')


if __name__ == "__main__":
    main()
