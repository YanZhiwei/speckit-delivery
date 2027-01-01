"""Retry delay calculation for the downstream CI fixture."""


def retry_delay(attempt: int) -> int:
    """Return the one-based exponential backoff delay in seconds."""
    return 2 ** (attempt - 1)
