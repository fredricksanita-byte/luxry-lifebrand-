"""Future-integration seams (NOT implemented in V1).

These abstract classes define the interface a future connector must satisfy so
the rest of the app can pull leads from a CRM instead of a CSV, without any
other code changing. V1 ships only ``CSVConnector``.

Do not implement live CRM calls here yet. Each stub documents where the
integration would go.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from . import cleaning


class LeadConnector(ABC):
    """A source of raw lead records. Implementations return a DataFrame that
    ``cleaning.clean`` can normalize."""

    name: str = "base"

    @abstractmethod
    def fetch(self) -> pd.DataFrame:  # pragma: no cover - interface
        """Return raw leads as a DataFrame (canonical or alias headers)."""
        raise NotImplementedError

    def load(self) -> pd.DataFrame:
        """Fetch + clean + de-duplicate. Shared by every connector."""
        return cleaning.flag_duplicates(cleaning.clean(self.fetch()))


class CSVConnector(LeadConnector):
    """The only connector implemented in V1: read from a CSV file/upload."""

    name = "csv"

    def __init__(self, source):
        self.source = source

    def fetch(self) -> pd.DataFrame:
        return cleaning.read_csv(self.source)


# --- Stubs for V2+ ---------------------------------------------------------
class GoogleSheetsConnector(LeadConnector):  # pragma: no cover - stub
    name = "google_sheets"

    def __init__(self, sheet_id: str, credentials=None):
        self.sheet_id = sheet_id
        self.credentials = credentials

    def fetch(self) -> pd.DataFrame:
        raise NotImplementedError("Google Sheets connector is planned for V2.")


class FollowUpBossConnector(LeadConnector):  # pragma: no cover - stub
    name = "follow_up_boss"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def fetch(self) -> pd.DataFrame:
        raise NotImplementedError("Follow Up Boss connector is planned for V2.")


class HubSpotConnector(LeadConnector):  # pragma: no cover - stub
    name = "hubspot"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def fetch(self) -> pd.DataFrame:
        raise NotImplementedError("HubSpot connector is planned for V2.")


class SalesforceConnector(LeadConnector):  # pragma: no cover - stub
    name = "salesforce"

    def __init__(self, credentials=None):
        self.credentials = credentials

    def fetch(self) -> pd.DataFrame:
        raise NotImplementedError("Salesforce connector is planned for V2.")
