from itertools import combinations

MODIFIERS = ("Ctrl", "Alt", "Shift", "Win")
OPTIONS = ["+".join(group) for size in range(1, 5) for group in combinations(MODIFIERS, size)]


def normalize(text: str) -> str:
    *mods, key = [part.strip().title() for part in str(text).split("+")]
    if not mods or not set(mods).issubset(MODIFIERS) or len(set(mods)) != len(mods):
        raise ValueError(f"Invalid modifiers: {text}")
    key = key.upper()
    if not (len(key) == 1 and key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            or key in {f"F{i}" for i in range(1, 13)}):
        raise ValueError(f"Invalid key: {text}")
    return "+".join([mod for mod in MODIFIERS if mod in mods] + [key])


def assignments(profiles):
    bindings, errors = {}, {}
    for index, profile in enumerate(profiles):
        try:
            binding = normalize(profile.get("hotkey", ""))
            if binding in bindings:
                errors[index] = "duplicate_hotkey"
            else:
                bindings[binding] = index
        except ValueError as error:
            errors[index] = str(error)
    return bindings, errors
