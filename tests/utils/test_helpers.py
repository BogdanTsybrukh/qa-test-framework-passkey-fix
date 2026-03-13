"""Helper functions for tests."""

import random
import string


def generate_unique_suffix(length: int = 6) -> str:
    """Generate a random alphanumeric suffix for unique test data.

    Args:
        length: Length of the suffix (default: 6)

    Returns:
        Random string of specified length
    """
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))
