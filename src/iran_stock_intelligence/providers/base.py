"""Provider interfaces shared by market-data integrations."""

from abc import ABC, abstractmethod
from datetime import date

from iran_stock_intelligence.data.models import DailyPrice


class ProviderError(RuntimeError):
    """Raised when a provider cannot retrieve or interpret source data."""


class MarketDataProvider(ABC):
    """Contract implemented by each exchange or market-data provider."""

    name: str

    @abstractmethod
    async def fetch_daily_prices(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
    ) -> list[DailyPrice]:
        """Fetch daily observations for an inclusive date range."""
        raise NotImplementedError
