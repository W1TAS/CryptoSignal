# CryptoSignal Pro

Профессиональная система анализа и прогнозирования рынка криптовалют, разработанная на Python 3.13. Система агрегирует рыночные данные, применяет ансамбль моделей машинного обучения для прогнозирования цен и генерирует торговые рекомендации.


---

## 🚀 Быстрый старт

### Требования
- Python 3.13+
- pip

### Запуск
```bash
# 1. Установка зависимостей
pip install -r requirements.txt

# 2. Запуск сервера
python app.py

# 3. Открыть в браузере
http://localhost:5000
```

---

## 🏗 Архитектура и Реализация

Проект построен на основе сервисно-ориентированной архитектуры с четким разделением на слои:
1.  **Domain Layer (Data Models):** Определяет сущности бизнес-логики.
2.  **Service Layer:** Реализует бизнес-правила и сценарии использования.
3.  **Presentation Layer:** Веб-интерфейс на Flask.

Ниже представлены ключевые фрагменты исходного кода, демонстрирующие точное соответствие спроектированной объектной модели (UML).

### 1. Иерархия Пользователей (Users & Trade)

Реализация абстрактного класса `User` и его наследников полностью соответствует диаграмме наследования. Используется `dataclasses` для чистоты кода.

```python
# models.py

@dataclass
class UserPreferences:
    theme: str = "dark"
    notifications: bool = True
    risk_tolerance: str = "MEDIUM"

class User(ABC):
    """
    Базовый абстрактный класс пользователя.
    Соответствует классу User на диаграмме.
    """
    def __init__(self, user_id: str, name: str, email: str):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.preferences = UserPreferences()
    
    @abstractmethod
    def get_role(self) -> str:
        pass

class Trader(User):
    """
    Роль Трейдера.
    Реализует специфичную логику торговли.
    """
    def __init__(self, user_id: str, name: str, email: str):
        super().__init__(user_id, name, email)
        self.current_capital = 100000.0
        self.preferred_strategy = "momentum"
    
    def get_role(self) -> str:
        return "trader"

class Analyst(User):
    """
    Роль Аналитика.
    Специализируется на генерации отчетов.
    """
    def get_role(self) -> str:
        return "analyst"

class PortfolioManager(User):
    """
    Роль Управляющего.
    Управляет портфелями клиентов.
    """
    def get_role(self) -> str:
        return "manager"
```

### 2. Подсистема Аналитики (Analytics)

Реализован паттерн **Strategy** для моделей прогнозирования, как указано в диаграмме (`PredictionModel` -> `AnalysisOrchestrator`). Класс `AnalysisOrchestrator` агрегирует результаты различных моделей (ансамблевое обучение).

```python
# services/analytics.py

class TimeSeriesModel(ABC):
    """
    Абстрактная модель прогнозирования.
    Соответствует интерфейсу PredictionModel на диаграмме.
    """
    def __init__(self, model_name: str):
        self.model_name = model_name
    
    @abstractmethod
    def predict(self, data: List[Dict], symbol: str) -> PredictionResult:
        pass

class ARIMAModel(TimeSeriesModel):
    """
    Конкретная реализация модели временных рядов.
    Соответствует PricePredictionModel.
    """
    def predict(self, data: List[Dict], symbol: str) -> PredictionResult:
        # Логика обучения и прогнозирования ARIMA
        # ...
        return PredictionResult(...)

class AnalysisOrchestrator:
    """
    Оркестратор анализа.
    Управляет списком моделей и формирует единый прогноз.
    """
    def __init__(self):
        # Агрегация моделей (композиция)
        self.models = [
            ARIMAModel(),
            HoltWintersModel(),
            SimpleMovingAverageModel()
        ]
    
    def get_ensemble_prediction(self, data: List[Dict], symbol: str) -> PredictionResult:
        """
        Запускает все модели и взвешивает их результаты.
        """
        predictions = []
        for model in self.models:
            pred = model.predict(data, symbol)
            predictions.append(pred)
        
        # Логика объединения прогнозов
        # ...
```

### 3. Управление Портфелем (Portfolio)

Структура портфеля реализована через композицию `Portfolio` и `Holding`, управляемую сервисом `PortfolioService`.

```python
# models.py & services/data.py

@dataclass
class Holding:
    """
    Позиция в портфеле.
    Связывает актив (Asset) и его количество.
    """
    asset: Asset
    average_price: float
    quantity: float
    
    def get_current_value(self, current_price: float) -> float:
        return self.quantity * current_price

@dataclass
class Portfolio:
    """
    Инвестиционный портфель.
    Содержит список Holding (композиция 1..*).
    """
    id: str
    owner_id: str
    holdings: List[Holding] = field(default_factory=list)
    
    def calculate_performance(self, prices: Dict[str, float]) -> Dict:
        # Расчет P&L портфеля
        # ...

class PortfolioService:
    """
    Сервисный слой для управления портфелем.
    Реализует методы add_holding, remove_holding.
    """
    def add_holding(self, portfolio_id: str, symbol: str, qty: float, price: float):
        # Логика добавления актива
        # ...
```

### 4. Генерация Отчетов (Reports)

Класс `ReportGenerator` реализует функционал для Аналитика, позволяя создавать отчеты разных типов (Performance, Analysis, Strategy).

```python
# services/reports.py

class ReportGenerator:
    """
    Генератор отчетов.
    Используется классом Analyst.
    """
    def generate_performance_report(self, portfolio: Portfolio, data: Dict) -> Report:
        # Создание PDF отчета о состоянии портфеля
        # ...
        
    def export_to_csv(self, data: Dict, report_type: str) -> str:
        # Экспорт данных в CSV для Excel
        # ...
```

---

## 🖥️ Интерфейс системы

### 1. Выбор роли
Экран входа, позволяющий выбрать режим работы: Трейдер, Аналитик или Управляющий.

![role_select.png](screenshots/role_select.png)


### 2. 📊 Панель управления (Dashboard)
Главный экран с котировками в реальном времени, графиком с ML-предсказаниями, торговыми сигналами и оценкой рисков.

![img_1.png](screenshots/img_1.png)
![img_2.png](screenshots/img_2.png)

### 3. 📈 Аналитика (Analytics)
Детальный анализ с возможностью выбора конкретной математической модели (ARIMA, Holt-Winters, MA) и просмотра доверительных интервалов.

![img_3.png](screenshots/img_3.png)

### 4. 📋 Отчёты (Reports)
Генерация PDF и CSV отчётов по портфелю и стратегиям.

![img_4.png](screenshots/img_4.png)

### 5. 💼 Портфель (Portfolio)
Инструменты управления активами: добавление/удаление позиций, ребалансировка и отслеживание P&L.

![img_5.png](screenshots/img_5.png)

---