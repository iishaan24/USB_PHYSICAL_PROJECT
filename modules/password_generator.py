"""
password_generator.py
Generates cryptographically secure random passwords using the `secrets`
module (preferred over `random` for security-sensitive generation).
"""

import secrets
import string


def generate_password(length=16, use_upper=True, use_lower=True, use_digits=True, use_symbols=True):
    """
    Generate a secure random password.

    length: 12, 16, or 20 (any positive int is technically accepted)
    """
    if length < 4:
        raise ValueError("Password length must be at least 4.")

    pools = []
    if use_upper:
        pools.append(string.ascii_uppercase)
    if use_lower:
        pools.append(string.ascii_lowercase)
    if use_digits:
        pools.append(string.digits)
    if use_symbols:
        pools.append("!@#$%^&*()-_=+")

    if not pools:
        raise ValueError("At least one character set must be enabled.")

    all_chars = "".join(pools)

    # Guarantee at least one character from each selected pool
    password_chars = [secrets.choice(pool) for pool in pools]

    while len(password_chars) < length:
        password_chars.append(secrets.choice(all_chars))

    # Shuffle securely
    for i in range(len(password_chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        password_chars[i], password_chars[j] = password_chars[j], password_chars[i]

    return "".join(password_chars[:length])
