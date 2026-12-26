from enum import IntEnum, unique


@unique
class CustomStatus(IntEnum):
    """HTTP statuses this application defines for its own failures.

    Standard HTTP has no status that names these precisely, so each gets a
    number of its own: 47x when the request cannot be processed as sent, 57x
    when something this service depends on failed. The numbers stay clear of
    the registered statuses and of the unofficial ones used by common proxies.
    """

    EMPTY_DOCUMENT = 470

    DATABASE_UNAVAILABLE = 570
    UPSTREAM_FAILED = 571
    LLM_UNAVAILABLE = 572
    LLM_TIMEOUT = 573
    LLM_RESPONSE_INVALID = 574
    AGENT_OUTPUT_INVALID = 575
