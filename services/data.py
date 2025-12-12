"""
Data Service - Real data collection and storage
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import random

from models import Asset, MarketData, Portfolio, Holding


class DataCollectionService:
    """Сервис сбора реальных данных о криптовалютах"""

    # Маппинг символов для Yahoo Finance (только активные криптовалюты)
    CRYPTO_MAPPING = {
        'BTC': 'BTC-USD',
        'ETH': 'ETH-USD',
        'SOL': 'SOL-USD',
        'XRP': 'XRP-USD',
        'ADA': 'ADA-USD',
        'DOGE': 'DOGE-USD',
        'AVAX': 'AVAX-USD',
        'LINK': 'LINK-USD'
    }

    def __init__(self):
        self._cache: Dict[str, List[Dict]] = {}
        self._cache_time: Dict[str, datetime] = {}
        self._cache_duration = timedelta(minutes=5)

    def get_historical_data(self, symbol: str, period: str = "7d",
                           interval: str = "1h") -> List[Dict]:
        """
        Получить исторические данные

        Args:
            symbol: Символ криптовалюты (BTC, ETH, etc.)
            period: Период (1d, 5d, 1mo, 3mo, 1y, etc.)
            interval: Интервал (1m, 5m, 1h, 1d, etc.)
        """
        # Проверка кэша
        cache_key = f"{symbol}_{period}_{interval}"
        if cache_key in self._cache:
            if datetime.now() - self._cache_time[cache_key] < self._cache_duration:
                return self._cache[cache_key]

        try:
            # Получение данных через yfinance
            ticker_symbol = self.CRYPTO_MAPPING.get(symbol, f"{symbol}-USD")
            ticker = yf.Ticker(ticker_symbol)

            df = ticker.history(period=period, interval=interval)

            if df.empty:
                print(f"Нет данных для {symbol}, использую синтетические данные")
                return self._generate_synthetic_data(symbol, period, interval)

            # Преобразование в нужный формат
            data = []
            for idx, row in df.iterrows():
                data.append({
                    'timestamp': idx.isoformat(),
                    'open': float(row['Open']),
                    'high': float(row['High']),
                    'low': float(row['Low']),
                    'close': float(row['Close']),
                    'volume': float(row['Volume'])
                })

            # Кэширование
            self._cache[cache_key] = data
            self._cache_time[cache_key] = datetime.now()

            return data

        except Exception as e:
            print(f"Ошибка получения данных для {symbol}: {e}")
            return self._generate_synthetic_data(symbol, period, interval)

    def _generate_synthetic_data(self, symbol: str, period: str,
                                 interval: str) -> List[Dict]:
        """Генерация синтетических данных для демонстрации"""

        # Базовые цены
        base_prices = {
            'BTC': 67500,
            'ETH': 3450,
            'SOL': 145,
            'XRP': 0.52,
            'ADA': 0.45,
            'DOT': 7.2
        }

        base_price = base_prices.get(symbol, 100)

        # Определение количества точек данных
        if period == "1d":
            points = 24 if interval == "1h" else 96
        elif period == "7d":
            points = 168 if interval == "1h" else 672
        else:
            points = 168

        # Генерация данных
        data = []
        price = base_price
        now = datetime.now()

        for i in range(points):
            timestamp = now - timedelta(hours=points-i)

            # Волатильность зависит от актива
            volatility = 0.02 if symbol == 'BTC' else 0.035
            change = random.uniform(-volatility, volatility)
            price = price * (1 + change)

            open_price = price * random.uniform(0.998, 1.002)
            high_price = price * random.uniform(1.0, 1.02)
            low_price = price * random.uniform(0.98, 1.0)
            close_price = price
            volume = random.uniform(100000, 1000000)

            data.append({
                'timestamp': timestamp.isoformat(),
                'open': open_price,
                'high': high_price,
                'low': low_price,
                'close': close_price,
                'volume': volume
            })

        return data

    def get_current_prices(self) -> Dict[str, Dict]:
        """Получить текущие цены всех активов"""
        prices = {}

        for symbol in self.CRYPTO_MAPPING.keys():
            try:
                data = self.get_historical_data(symbol, period="1d", interval="1h")

                if data and len(data) >= 2:
                    current = data[-1]
                    previous = data[-24] if len(data) > 24 else data[0]

                    change = ((current['close'] - previous['close']) / previous['close']) * 100

                    prices[symbol] = {
                        'symbol': symbol,
                        'price': current['close'],
                        'change_24h': change,
                        'volume': current['volume'],
                        'high_24h': max(d['high'] for d in data[-24:]),
                        'low_24h': min(d['low'] for d in data[-24:])
                    }
            except Exception as e:
                print(f"Ошибка получения цены для {symbol}: {e}")

        return prices


class PortfolioService:
    """Сервис управления портфелем"""

    def __init__(self):
        self._portfolios: Dict[str, Portfolio] = {}
        self._init_demo_portfolio()

    def _init_demo_portfolio(self):
        """Инициализация демо-портфеля"""
        assets = [
            Asset(1, "BTC", "Bitcoin", "crypto"),
            Asset(2, "ETH", "Ethereum", "crypto"),
            Asset(3, "SOL", "Solana", "crypto"),
            Asset(4, "XRP", "Ripple", "crypto"),
        ]

        holdings = [
            Holding(assets[0], 62000, 1.5),
            Holding(assets[1], 3200, 10),
            Holding(assets[2], 130, 50),
            Holding(assets[3], 0.48, 5000),
        ]

        self._portfolios["demo"] = Portfolio("demo", "user1", holdings)

    def get_portfolio(self, portfolio_id: str) -> Optional[Portfolio]:
        """Получить портфель по ID"""
        return self._portfolios.get(portfolio_id)

    def get_portfolio_summary(self, portfolio_id: str,
                             current_prices: Dict[str, Dict]) -> Dict:
        """Получить сводку по портфелю"""
        portfolio = self._portfolios.get(portfolio_id)

        if not portfolio:
            return {}

        holdings_data = []
        total_value = 0
        total_cost = 0

        for holding in portfolio.holdings:
            price_data = current_prices.get(holding.asset.symbol, {})
            current_price = price_data.get('price', holding.average_price)

            current_value = holding.quantity * current_price
            cost_basis = holding.quantity * holding.average_price
            pnl = current_value - cost_basis
            pnl_percent = (pnl / cost_basis) * 100 if cost_basis > 0 else 0

            total_value += current_value
            total_cost += cost_basis

            holdings_data.append({
                'symbol': holding.asset.symbol,
                'name': holding.asset.name,
                'quantity': holding.quantity,
                'average_price': holding.average_price,
                'current_price': current_price,
                'current_value': current_value,
                'pnl': pnl,
                'pnl_percent': pnl_percent
            })

        return {
            'portfolio_id': portfolio_id,
            'total_value': total_value,
            'total_cost': total_cost,
            'total_pnl': total_value - total_cost,
            'total_pnl_percent': ((total_value - total_cost) / total_cost) * 100 if total_cost > 0 else 0,
            'holdings': holdings_data
        }

    def add_holding(self, portfolio_id: str, symbol: str,
                   quantity: float, price: float) -> bool:
        """Добавить позицию в портфель"""
        portfolio = self._portfolios.get(portfolio_id)

        if not portfolio:
            return False

        # Поиск существующей позиции
        for holding in portfolio.holdings:
            if holding.asset.symbol == symbol:
                # Обновление средней цены
                total_quantity = holding.quantity + quantity
                holding.average_price = (
                    (holding.average_price * holding.quantity + price * quantity) /
                    total_quantity
                )
                holding.quantity = total_quantity
                return True

        # Создание новой позиции
        asset = Asset(len(portfolio.holdings) + 1, symbol, symbol, "crypto")
        portfolio.holdings.append(Holding(asset, price, quantity))

        return True

    def remove_holding(self, portfolio_id: str, symbol: str,
                      quantity: float) -> bool:
        """Удалить/уменьшить позицию"""
        portfolio = self._portfolios.get(portfolio_id)

        if not portfolio:
            return False

        for i, holding in enumerate(portfolio.holdings):
            if holding.asset.symbol == symbol:
                if holding.quantity <= quantity:
                    # Полное закрытие позиции
                    portfolio.holdings.pop(i)
                else:
                    # Частичное закрытие
                    holding.quantity -= quantity
                return True

        return False


class StrategyService:
    """Сервис управления стратегиями"""

    def __init__(self):
        self.strategies = [
            {
                "id": 1,
                "name": "Momentum Trading",
                "description": "Торговля по тренду с использованием технических индикаторов",
                "return_ytd": 34.5,
                "sharpe_ratio": 1.8,
                "max_drawdown": -12.3,
                "win_rate": 68,
                "status": "active",
                "total_trades": 342,
                "avg_profit": 3.2,
                "avg_loss": -1.8
            },
            {
                "id": 2,
                "name": "Mean Reversion",
                "description": "Стратегия возврата к среднему значению",
                "return_ytd": 21.2,
                "sharpe_ratio": 1.4,
                "max_drawdown": -8.5,
                "win_rate": 72,
                "status": "active",
                "total_trades": 478,
                "avg_profit": 2.1,
                "avg_loss": -1.2
            },
            {
                "id": 3,
                "name": "AI Sentiment Analysis",
                "description": "Торговля на основе анализа настроений в социальных сетях",
                "return_ytd": 45.8,
                "sharpe_ratio": 2.1,
                "max_drawdown": -15.7,
                "win_rate": 65,
                "status": "active",
                "total_trades": 256,
                "avg_profit": 5.8,
                "avg_loss": -2.9
            },
            {
                "id": 4,
                "name": "Arbitrage Strategy",
                "description": "Арбитражная стратегия между различными биржами",
                "return_ytd": 12.3,
                "sharpe_ratio": 2.8,
                "max_drawdown": -3.2,
                "win_rate": 89,
                "status": "paused",
                "total_trades": 1024,
                "avg_profit": 0.8,
                "avg_loss": -0.3
            }
        ]

    def get_all_strategies(self) -> List[Dict]:
        """Получить все стратегии"""
        return self.strategies

    def get_strategy(self, strategy_id: int) -> Optional[Dict]:
        """Получить стратегию по ID"""
        for strategy in self.strategies:
            if strategy["id"] == strategy_id:
                return strategy
        return None

    def update_strategy_status(self, strategy_id: int, status: str) -> bool:
        """Обновить статус стратегии"""
        for strategy in self.strategies:
            if strategy["id"] == strategy_id:
                strategy["status"] = status
                return True
        return False