"""Current time as a seam: rules and the scenario take `now` from here."""

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...
