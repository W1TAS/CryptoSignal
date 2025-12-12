# CryptoSignal Pro

Профессиональная система анализа и прогнозирования цен на криптовалютные активы с использованием моделей временных рядов (ARIMA, Holt-Winters).

## 🚀 Быстрый запуск

Требуется **Python 3.13+**.

1. **Установка зависимостей:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Запуск сервера:**
   ```bash
   python app.py
   ```

3. **Открыть в браузере:**
   `http://localhost:5000`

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
*(Место для описания или скриншота)*

### 5. 💼 Портфель (Portfolio)
Инструменты управления активами: добавление/удаление позиций, ребалансировка и отслеживание P&L.

![img_5.png](screenshots/img_5.png)
*(Место для описания или скриншота)*

---

## 🛠️ Технологический стек

*   **Core:** Python 3.13, Flask
*   **ML & Analytics:** statsmodels (ARIMA, Holt-Winters), scikit-learn, numpy, pandas
*   **Data:** yfinance (Yahoo Finance API)
*   **Reports:** ReportLab (PDF), openpyxl (Excel/CSV)
*   **Frontend:** HTML5, Tailwind CSS, Chart.js
