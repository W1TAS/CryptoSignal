"""
Data Models - UML Class Implementation
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from abc import ABC, abstractmethod


# ============================================================
# ===================== Data Models ==========================
# ============================================================

@dataclass
class Asset:
    """Цифровой актив (криптовалюта)"""
    id: int
    symbol: str
    name: str
    asset_type: str


@dataclass
class RawMarketData:
    """Сырые рыночные данные"""
    asset_symbol: str
    timestamp: datetime
    raw_price: float
    raw_volume: float
    raw_text: str
    source_name: str


@dataclass
class MarketData:
    """Обработанные рыночные данные"""
    id: int
    asset_id: int
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


# ============================================================
# ===================== Portfolio ===========================
# ============================================================

@dataclass
class RiskProfile:
    """Профиль риска пользователя"""
    level: str  # LOW, MEDIUM, HIGH
    max_drawdown: float
    max_position_size: float


@dataclass
class Holding:
    """Позиция в портфеле"""
    asset: Asset
    average_price: float
    quantity: float

    def get_current_value(self, current_price: float) -> float:
        """Текущая стоимость позиции"""
        return self.quantity * current_price


@dataclass
class Portfolio:
    """Инвестиционный портфель"""
    id: str
    owner_id: str
    holdings: List[Holding] = field(default_factory=list)

    def get_total_value(self, prices: Dict[str, float]) -> float:
        """Общая стоимость портфеля"""
        return sum(h.get_current_value(prices.get(h.asset.symbol, h.average_price))
                   for h in self.holdings)

    def calculate_performance(self, prices: Dict[str, float]) -> Dict[str, float]:
        """Расчет эффективности портфеля"""
        total_value = 0
        total_cost = 0

        for holding in self.holdings:
            current_price = prices.get(holding.asset.symbol, holding.average_price)
            total_value += holding.get_current_value(current_price)
            total_cost += holding.quantity * holding.average_price

        pnl = total_value - total_cost
        pnl_percent = (pnl / total_cost * 100) if total_cost > 0 else 0

        return {
            'total_value': total_value,
            'total_cost': total_cost,
            'pnl': pnl,
            'pnl_percent': pnl_percent
        }


# ============================================================
# ===================== Users & Trade ========================
# ============================================================

@dataclass
class UserPreferences:
    """Настройки пользователя"""
    theme: str = "dark"
    notifications: bool = True
    risk_tolerance: str = "MEDIUM"
    preferred_assets: List[str] = field(default_factory=lambda: ["BTC", "ETH"])


class User(ABC):
    """Абстрактный пользователь системы"""

    def __init__(self, user_id: str, name: str, email: str):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.preferences = UserPreferences()

    @abstractmethod
    def get_role(self) -> str:
        """Получить роль пользователя"""
        pass

    def authenticate(self, username: str, password: str) -> bool:
        """Аутентификация (заглушка)"""
        return True


class Trader(User):
    """Трейдер"""

    def __init__(self, user_id: str, name: str, email: str):
        super().__init__(user_id, name, email)
        self.current_capital = 100000.0
        self.preferred_strategy = "momentum"

    def get_role(self) -> str:
        return "trader"

    def create_trade_request(self, recommendation) -> 'TradeRequest':
        """Создать заявку на сделку"""
        return TradeRequest(
            id=0,  # Auto-generated
            trader_id=self.user_id,
            asset_symbol=recommendation.asset_symbol,
            action=recommendation.action,
            amount=recommendation.suggested_size,
            reasoning=recommendation.reasoning,
            status="PENDING"
        )


class Analyst(User):
    """Аналитик"""

    def __init__(self, user_id: str, name: str, email: str):
        super().__init__(user_id, name, email)
        self.specialization = "technical"

    def get_role(self) -> str:
        return "analyst"


class PortfolioManager(User):
    """Управляющий портфелем"""

    def __init__(self, user_id: str, name: str, email: str):
        super().__init__(user_id, name, email)
        self.client_portfolios: List[Portfolio] = []

    def get_role(self) -> str:
        return "manager"

    def approve_trade_request(self, trade_request: 'TradeRequest') -> bool:
        """Одобрить заявку на сделку"""
        trade_request.status = "APPROVED"
        return True


@dataclass
class TradeRequest:
    """Заявка на сделку"""
    id: int
    trader_id: str
    asset_symbol: str
    action: str  # BUY/SELL
    amount: float
    reasoning: str
    status: str = "PENDING"  # PENDING/APPROVED/REJECTED


# ============================================================
# ===================== Preprocessing ========================
# ============================================================

@dataclass
class SentimentScore:
    """Оценка настроений"""
    source: str
    asset_symbol: str
    timestamp: datetime
    score: float  # -1 to 1


# ============================================================
# ===================== Analytics ===========================
# ============================================================

@dataclass
class PredictionResult:
    """Результат предсказания"""
    asset_symbol: str
    timestamp: datetime
    target_price: float
    confidence: float
    model_name: str
    direction: str = "UP"
    upper_bound: Optional[float] = None
    lower_bound: Optional[float] = None


@dataclass
class RiskLevel:
    """Уровень риска"""
    level: str
    score: float
    description: str


@dataclass
class Recommendation:
    """Торговая рекомендация"""
    action: str  # BUY/SELL/HOLD
    reasoning: str
    confidence: float
    asset_symbol: str
    suggested_size: float
    risk_level: str
    target_price: float


# ============================================================
# ===================== Reports =============================
# ============================================================

@dataclass
class Report:
    """Отчет"""
    id: str
    title: str
    created_at: datetime
    content: dict
    report_type: str
    file_path: Optional[str] = None


@dataclass
class Strategy:
    """Торговая стратегия"""
    id: int
    name: str
    description: str
    return_ytd: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    status: str
    total_trades: int = 0
    avg_profit: float = 0.0
    avg_loss: float = 0.0