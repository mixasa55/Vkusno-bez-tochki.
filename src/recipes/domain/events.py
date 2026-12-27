from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class PricesUpdated:
    event_id: UUID
    snapshot_id: UUID
    kind: str = "prices.updated"
