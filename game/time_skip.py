"""Character-specific unlock and shared timing for the paid opening skip."""
TARGET = 90.
COST = 50
OFFER_SECONDS = 2.
ANIMATION_SECONDS = 1.8


def unlocked(profile, character_id):
    return (character_id in profile.get('time_skip_unlocked', []) or
            any(r.get('character_id') == character_id and r.get('survival_time', 0) > TARGET
                for r in profile.get('settled_runs', {}).values()))
