from hashlib import sha256


def make_unique(name: str) -> str:
    """
    Makes a (probably) globally unique bunny.net-safe name.

    Args:
        name: Name to make unique.

    Returns:
        Unique form of the name.
    """

    hashable_name = f"{name}@cariad/hutch".encode()
    digest = sha256(hashable_name).hexdigest()
    short_digest = digest[:8]
    return f"{name}-{short_digest}"
