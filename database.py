"""
CryptoSense AI - Database Layer
Implements data persistence and retrieval
"""

from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict
from models import MarketData


# ============================================================
# ===================== Storage Layer ========================
# ============================================================

class DataRepository:
    """Abstract data repository interface"""

    def save_data(self, data: List[MarketData]):
        """Save market data"""
        raise NotImplementedError

    def get_historical_data(self, symbol: str, startDate: datetime,
                          endDate: datetime) -> List[MarketData]:
        """Get historical data"""
        raise NotImplementedError


class DatabaseAdapter:
    """Database adapter for data access"""

    def __init__(self, connectionString: str):
        self.connectionString = connectionString
        self.storage: Dict[str, List[MarketData]] = defaultdict(list)

    def insert_market_data(self, data: List[MarketData]):
        """Insert market data into storage"""
        for item in data:
            symbol = self._resolve_symbol(item.assetId)
            self.storage[symbol].append(item)

    def queryMarketData(self, symbol: str, startDate: datetime,
                         endDate: datetime) -> List[MarketData]:
        """Query market data by symbol and date range"""
        data = self.storage.get(symbol, [])
        return [d for d in data if startDate <= d.timestamp <= endDate]

    def resolveAssetId(self, symbol: str) -> int:
        """Resolve asset ID from symbol"""
        return hash(symbol) % 1000

    def _resolve_symbol(self, assetId: int) -> str:
        """Reverse lookup: get symbol from asset ID"""
        # Mock mapping
        mapping = {
            hash("BTC") % 1000: "BTC",
            hash("ETH") % 1000: "ETH",
            hash("SOL") % 1000: "SOL",
            hash("DOT") % 1000: "DOT"
        }
        return mapping.get(assetId, "UNKNOWN")


class DatabaseRepository(DataRepository):
    """Concrete repository implementation"""

    def __init__(self, db: DatabaseAdapter):
        self.db = db

    def save_data(self, data: List[MarketData]):
        """Save market data"""
        self.db.insert_market_data(data)

    def get_historical_data(self, symbol: str, startDate: datetime,
                          endDate: datetime) -> List[MarketData]:
        """Get historical data"""
        return self.db.query_market_data(symbol, startDate, endDate)