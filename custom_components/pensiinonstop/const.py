"""Constants for the PensiiNonStop integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "pensiinonstop"
BASE_URL = "https://www.pensiinonstop.ro"

# The fund's VUAN is published once per working day, so poll daily.
DEFAULT_SCAN_INTERVAL = timedelta(days=1)
# After a failed refresh (portal down, network) retry sooner than a day.
RETRY_INTERVAL = timedelta(hours=1)
CURRENCY = "RON"
