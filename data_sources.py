"""
CryptoSense AI - Data Sources
Implements data aggregation from various sources
"""

from datetime import datetime
from typing import List
import random
from models import RawMarketData


# ============================================================
# ===================== Data Sources ========================
# ============================================================

class DataSource:
    """Abstract data source interface"""

    def fetch_raw_data(self) -> List[RawMarketData]:
        """Fetch raw data from source"""
        raise NotImplementedError


class WebSource(DataSource):
    """Web-based data source (REST API)"""

    def __init__(self, url: str):
        self.url = url

    def fetch_raw_data(self) -> List[RawMarketData]:
        """Fetch data from web API (mock)"""
        symbols = ["BTC", "ETH", "SOL", "DOT"]
        data = []

        for symbol in symbols:
            data.append(RawMarketData(
                assetSymbol=symbol,
                timestamp=datetime.now(),
                rawPrice=random.uniform(1000, 70000),
                rawVolume=random.uniform(1e6, 1e9),
                sourceName=self.url
            ))

        return data


class TextSource(DataSource):
    """File-based data source (CSV)"""

    def __init__(self, filePath: str):
        self.filePath = filePath

    def fetch_raw_data(self) -> List[RawMarketData]:
        """Fetch data from file (mock)"""
        return [
            RawMarketData(
                assetSymbol="BTC",
                timestamp=datetime.now(),
                rawPrice=67500,
                rawVolume=2.5e9,
                sourceName=self.filePath
            )
        ]