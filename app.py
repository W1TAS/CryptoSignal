"""
CryptoSignal Pro - Main Flask Application
Professional architecture with separated concerns
Python 3.13+ compatible
"""

import sys
import os
from datetime import datetime, timedelta

# Check Python version
if sys.version_info < (3, 10):
    print("=" * 60)
    print("ERROR: Python 3.10+ required")
    print(f"Current version: {sys.version}")
    print("=" * 60)
    sys.exit(1)

if sys.version_info >= (3, 13):
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected (optimal)")
elif sys.version_info >= (3, 10):
    print(f"⚠ Python {sys.version_info.major}.{sys.version_info.minor} detected (recommended: 3.13+)")

from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS

# Import services
from services.data import DataCollectionService, PortfolioService, StrategyService
from services.analytics import AnalysisOrchestrator, PricePredictionModel
from services.reports import ReportGenerator

# Import models
from models import (
    Trader, Analyst, PortfolioManager,
    RiskProfile, Recommendation, Strategy
)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize services
data_service = DataCollectionService()
portfolio_service = PortfolioService()
strategy_service = StrategyService()
analytics_orchestrator = AnalysisOrchestrator()
report_generator = ReportGenerator()

# Current user sessions (simplified - in production use proper session management)
current_users = {
    "trader": Trader("t1", "Алексей Трейдер", "trader@crypto.com"),
    "analyst": Analyst("a1", "Мария Аналитик", "analyst@crypto.com"),
    "manager": PortfolioManager("m1", "Иван Менеджер", "manager@crypto.com")
}

# ============================================================
# ===================== HTML Routes ==========================
# ============================================================

@app.route('/')
def index():
    """Страница выбора роли"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Главная панель управления"""
    return render_template('dashboard.html')

@app.route('/analytics')
def analytics_page():
    """Страница аналитики"""
    return render_template('analytics.html')

@app.route('/reports')
def reports_page():
    """Страница отчетов"""
    return render_template('reports.html')

@app.route('/portfolio')
def portfolio_page():
    """Страница портфеля"""
    return render_template('portfolio.html')

@app.route('/settings')
def settings_page():
    """Страница настроек"""
    return render_template('settings.html')

# ============================================================
# ===================== API Routes - User ====================
# ============================================================

@app.route('/api/user/<role>')
def get_user(role):
    """Получить информацию о пользователе по роли"""
    user = current_users.get(role)
    if user:
        return jsonify({
            "user_id": user.user_id,
            "name": user.name,
            "email": user.email,
            "role": user.get_role(),
            "preferences": {
                "theme": user.preferences.theme,
                "notifications": user.preferences.notifications,
                "risk_tolerance": user.preferences.risk_tolerance,
                "preferred_assets": user.preferences.preferred_assets
            }
        })
    return jsonify({"error": "User not found"}), 404

# ============================================================
# ===================== API Routes - Market Data =============
# ============================================================

@app.route('/api/prices')
def get_prices():
    """Получить текущие цены всех активов"""
    try:
        prices = data_service.get_current_prices()
        return jsonify(prices)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/historical/<symbol>')
def get_historical(symbol):
    """Получить исторические данные по активу"""
    try:
        period = request.args.get('period', '7d')
        interval = request.args.get('interval', '1h')

        data = data_service.get_historical_data(
            symbol.upper(),
            period=period,
            interval=interval
        )

        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Analytics ===============
# ============================================================

@app.route('/api/predictions/<symbol>')
def get_predictions(symbol):
    """Получить предсказания цены для актива"""
    try:
        # Получаем исторические данные
        historical_data = data_service.get_historical_data(symbol.upper())

        if not historical_data:
            return jsonify({"error": "No data available"}), 404

        # Получаем ансамблевое предсказание
        prediction = analytics_orchestrator.get_ensemble_prediction(
            historical_data,
            symbol.upper()
        )

        # Генерируем предсказания на следующие 24 часа
        predictions = []
        current_price = historical_data[-1]['close']
        step = (prediction.target_price - current_price) / 24

        for hour in range(1, 25):
            predicted_price = current_price + step * hour
            variance = prediction.target_price * 0.03  # 3% вариация

            predictions.append({
                'timestamp': (datetime.now() + timedelta(hours=hour)).isoformat(),
                'predicted_price': predicted_price,
                'confidence': prediction.confidence,
                'upper_bound': predicted_price + variance,
                'lower_bound': predicted_price - variance
            })

        return jsonify(predictions)

    except Exception as e:
        print(f"Prediction error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/signals')
def get_all_signals():
    """Получить торговые сигналы по всем активам"""
    try:
        signals = []

        for symbol in ['BTC', 'ETH', 'SOL', 'XRP']:
            data = data_service.get_historical_data(symbol)

            if data and len(data) > 0:
                prediction = analytics_orchestrator.get_ensemble_prediction(data, symbol)

                # Определяем действие
                current_price = data[-1]['close']

                # Рассчитываем изменение цены в процентах
                price_change = ((prediction.target_price - current_price) / current_price) * 100

                if price_change > 0.5 and prediction.confidence > 0.5:
                    action = "BUY"
                    reasoning = f"Forecast: +{price_change:.1f}% growth"
                elif price_change < -0.5 and prediction.confidence > 0.5:
                    action = "SELL"
                    reasoning = f"Forecast: {price_change:.1f}% decline"
                else:
                    action = "HOLD"
                    reasoning = f"Stable: {price_change:.1f}% change expected"

                # Оценка риска
                if abs(price_change) < 3:
                    risk_level = "LOW"
                elif abs(price_change) < 7:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "HIGH"

                signals.append({
                    'symbol': symbol,
                    'action': action,
                    'confidence': round(prediction.confidence * 100, 1),
                    'reasoning': reasoning,
                    'risk_level': risk_level,
                    'target_price': round(prediction.target_price, 2),
                    'current_price': round(current_price, 2),
                    'price_change_percent': round(price_change, 2)
                })

        return jsonify(signals)

    except Exception as e:
        print(f"Signals error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/models')
def get_models():
    """Получить информацию о моделях ML"""
    try:
        models = analytics_orchestrator.get_models_info()
        return jsonify(models)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/predictions/<symbol>/model/<model_name>')
def get_predictions_by_model(symbol, model_name):
    """Получить предсказания цены для актива от конкретной модели"""
    try:
        # Получаем исторические данные
        historical_data = data_service.get_historical_data(symbol.upper())

        if not historical_data:
            return jsonify({"error": "No data available"}), 404

        # Получаем предсказание от конкретной модели
        prediction = None
        for model in analytics_orchestrator.models:
            if model.model_name == model_name:
                prediction = model.predict(historical_data, symbol.upper())
                break

        if not prediction:
            # Используем ансамблевое если модель не найдена
            prediction = analytics_orchestrator.get_ensemble_prediction(historical_data, symbol.upper())

        # Генерируем предсказания на следующие 24 часа
        predictions = []
        current_price = historical_data[-1]['close']
        step = (prediction.target_price - current_price) / 24

        for hour in range(1, 25):
            predicted_price = current_price + step * hour
            variance = abs(prediction.target_price - current_price) * 0.15  # 15% вариация

            predictions.append({
                'timestamp': (datetime.now() + timedelta(hours=hour)).isoformat(),
                'predicted_price': predicted_price,
                'confidence': prediction.confidence,
                'upper_bound': predicted_price + variance,
                'lower_bound': predicted_price - variance,
                'model_name': prediction.model_name
            })

        return jsonify(predictions)

    except Exception as e:
        print(f"Prediction error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/analytics')
def get_analytics():
    """Получить общую аналитику системы"""
    try:
        models = analytics_orchestrator.get_models_info()

        analytics_data = {
            'models': models,
            'average_accuracy': sum(m['accuracy'] for m in models) / len(models),
            'total_predictions': len(models) * 1000,  # Примерная оценка
            'data_processed': f"{len(data_service._cache) * 2} MB",
            'volatility_index': 0.45,  # Можно рассчитать реально
            'market_sentiment': 0.6
        }

        return jsonify(analytics_data)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/train-models', methods=['POST'])
def train_models():
    """Обучение всех моделей на свежих данных"""
    try:
        # Получаем данные для обучения
        btc_data = data_service.get_historical_data('BTC', period='3mo', interval='1h')

        # Обучаем все модели
        analytics_orchestrator.train_all_models(btc_data)

        models = analytics_orchestrator.get_models_info()

        return jsonify({
            'status': 'success',
            'message': 'Модели успешно обучены',
            'models': models
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Portfolio ===============
# ============================================================

@app.route('/api/portfolio')
def get_portfolio():
    """Получить информацию о портфеле"""
    try:
        prices = data_service.get_current_prices()
        summary = portfolio_service.get_portfolio_summary("demo", prices)
        return jsonify(summary)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Strategies ==============
# ============================================================

@app.route('/api/strategies')
def get_strategies():
    """Получить все стратегии"""
    try:
        strategies = strategy_service.get_all_strategies()
        return jsonify(strategies)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/strategies/<int:strategy_id>')
def get_strategy(strategy_id):
    """Получить стратегию по ID"""
    try:
        strategy = strategy_service.get_strategy(strategy_id)
        if strategy:
            return jsonify(strategy)
        return jsonify({"error": "Strategy not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Reports =================
# ============================================================

@app.route('/api/reports/generate', methods=['POST'])
def generate_report():
    """Генерация отчета"""
    try:
        report_type = request.json.get('type', 'performance')

        if report_type == 'performance':
            # Генерация отчета о портфеле
            prices = data_service.get_current_prices()
            portfolio_data = portfolio_service.get_portfolio_summary("demo", prices)
            portfolio = portfolio_service.get_portfolio("demo")

            report = report_generator.generate_performance_report(
                portfolio,
                portfolio_data
            )

        elif report_type == 'analysis':
            # Генерация аналитического отчета
            predictions = []
            for symbol in ['BTC', 'ETH', 'SOL']:
                data = data_service.get_historical_data(symbol)
                pred = analytics_orchestrator.get_ensemble_prediction(data, symbol)
                predictions.append(pred)

            analytics_data = {
                'models': analytics_orchestrator.get_models_info(),
                'total_predictions': len(predictions)
            }

            report = report_generator.generate_analysis_report(
                predictions,
                analytics_data
            )

        elif report_type == 'strategy':
            # Отчет по стратегии
            strategy_id = request.json.get('strategy_id', 1)
            strategy_data = strategy_service.get_strategy(strategy_id)

            if not strategy_data:
                return jsonify({"error": "Strategy not found"}), 404

            from models import Strategy
            strategy = Strategy(**strategy_data)

            report = report_generator.generate_strategy_report(strategy)

        else:
            return jsonify({"error": "Unknown report type"}), 400

        return jsonify({
            "id": report.id,
            "title": report.title,
            "created_at": report.created_at.isoformat(),
            "type": report.report_type,
            "file_path": report.file_path,
            "status": "created"
        })

    except Exception as e:
        print(f"Report generation error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/reports/export', methods=['POST'])
def export_report():
    """Экспорт отчета в Excel"""
    try:
        export_type = request.json.get('type', 'portfolio')

        if export_type == 'portfolio':
            prices = data_service.get_current_prices()
            data = portfolio_service.get_portfolio_summary("demo", prices)
        elif export_type == 'strategies':
            data = {'strategies': strategy_service.get_all_strategies()}
        else:
            data = {}

        filepath = report_generator.export_to_csv(data, export_type)

        return jsonify({
            "status": "success",
            "file_path": filepath,
            "message": "Отчет успешно экспортирован (CSV)"
        })

    except Exception as e:
        print(f"Export error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/reports/download/<path:filename>')
def download_report(filename):
    """Скачать отчет"""
    try:
        # Убираем 'reports/' из начала если есть
        if filename.startswith('reports/'):
            filename = filename[8:]

        filepath = os.path.join('reports', filename)
        print(f"Attempting to download: {filepath}")

        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True, download_name=filename)

        # Пробуем найти файл напрямую
        if os.path.exists(filename):
            return send_file(filename, as_attachment=True)

        print(f"File not found: {filepath}")
        return jsonify({"error": f"File not found: {filename}"}), 404
    except Exception as e:
        print(f"Download error: {e}")
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Portfolio Management ====
# ============================================================

@app.route('/api/portfolio/add', methods=['POST'])
def add_to_portfolio():
    """Добавить актив в портфель"""
    try:
        data = request.json
        symbol = data.get('symbol', '').upper()
        quantity = float(data.get('quantity', 0))
        price = float(data.get('price', 0))

        if not symbol or quantity <= 0:
            return jsonify({"error": "Invalid parameters"}), 400

        # Если цена не указана, получаем текущую
        if price <= 0:
            prices = data_service.get_current_prices()
            if symbol in prices:
                price = prices[symbol]['price']
            else:
                return jsonify({"error": f"Cannot get price for {symbol}"}), 400

        success = portfolio_service.add_holding("demo", symbol, quantity, price)

        if success:
            return jsonify({
                "status": "success",
                "message": f"Добавлено {quantity} {symbol} по цене ${price:.2f}"
            })
        return jsonify({"error": "Failed to add holding"}), 500

    except Exception as e:
        print(f"Add to portfolio error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/remove', methods=['POST'])
def remove_from_portfolio():
    """Удалить/уменьшить актив в портфеле"""
    try:
        data = request.json
        symbol = data.get('symbol', '').upper()
        quantity = float(data.get('quantity', 0))

        if not symbol or quantity <= 0:
            return jsonify({"error": "Invalid parameters"}), 400

        success = portfolio_service.remove_holding("demo", symbol, quantity)

        if success:
            return jsonify({
                "status": "success",
                "message": f"Удалено {quantity} {symbol}"
            })
        return jsonify({"error": "Holding not found or insufficient quantity"}), 400

    except Exception as e:
        print(f"Remove from portfolio error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/rebalance', methods=['POST'])
def rebalance_portfolio():
    """Ребалансировка портфеля на основе рекомендаций"""
    try:
        data = request.json
        target_allocations = data.get('allocations', {})

        # Получаем текущие цены
        prices = data_service.get_current_prices()
        portfolio_data = portfolio_service.get_portfolio_summary("demo", prices)
        total_value = portfolio_data.get('total_value', 0)

        if total_value <= 0:
            return jsonify({"error": "Portfolio is empty"}), 400

        changes = []

        for symbol, target_percent in target_allocations.items():
            target_value = total_value * (target_percent / 100)

            # Находим текущую позицию
            current_holding = None
            for h in portfolio_data.get('holdings', []):
                if h['symbol'] == symbol:
                    current_holding = h
                    break

            current_value = current_holding['current_value'] if current_holding else 0
            current_price = prices.get(symbol, {}).get('price', 0)

            if current_price <= 0:
                continue

            diff_value = target_value - current_value
            diff_quantity = abs(diff_value) / current_price

            if abs(diff_value) > 10:  # Минимальный порог $10
                if diff_value > 0:
                    portfolio_service.add_holding("demo", symbol, diff_quantity, current_price)
                    changes.append(f"Куплено {diff_quantity:.4f} {symbol}")
                else:
                    portfolio_service.remove_holding("demo", symbol, diff_quantity)
                    changes.append(f"Продано {diff_quantity:.4f} {symbol}")

        return jsonify({
            "status": "success",
            "message": "Портфель ребалансирован",
            "changes": changes
        })

    except Exception as e:
        print(f"Rebalance error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/apply-recommendation', methods=['POST'])
def apply_recommendation():
    """Применить рекомендацию к портфелю"""
    try:
        data = request.json
        symbol = data.get('symbol', '').upper()
        action = data.get('action', '').upper()
        amount = float(data.get('amount', 0))

        if not symbol or not action:
            return jsonify({"error": "Invalid parameters"}), 400

        # Получаем текущую цену
        prices = data_service.get_current_prices()
        if symbol not in prices:
            return jsonify({"error": f"Cannot get price for {symbol}"}), 400

        current_price = prices[symbol]['price']

        if action == 'BUY':
            # Рассчитываем количество на основе суммы или используем переданное количество
            if amount > 0:
                quantity = amount / current_price if amount > 100 else amount
            else:
                quantity = 0.1  # Дефолтное количество

            success = portfolio_service.add_holding("demo", symbol, quantity, current_price)
            message = f"Куплено {quantity:.4f} {symbol} по ${current_price:.2f}"

        elif action == 'SELL':
            portfolio_data = portfolio_service.get_portfolio_summary("demo", prices)

            # Находим текущую позицию
            current_quantity = 0
            for h in portfolio_data.get('holdings', []):
                if h['symbol'] == symbol:
                    current_quantity = h['quantity']
                    break

            if current_quantity <= 0:
                return jsonify({"error": f"No {symbol} in portfolio"}), 400

            # Продаем указанное количество или 50% позиции
            quantity = amount if amount > 0 and amount <= current_quantity else current_quantity * 0.5

            success = portfolio_service.remove_holding("demo", symbol, quantity)
            message = f"Продано {quantity:.4f} {symbol} по ${current_price:.2f}"

        else:
            return jsonify({"status": "info", "message": "Рекомендация HOLD - изменений не требуется"})

        if success:
            return jsonify({"status": "success", "message": message})
        return jsonify({"error": "Failed to apply recommendation"}), 500

    except Exception as e:
        print(f"Apply recommendation error: {e}")
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== API Routes - Settings ================
# ============================================================

@app.route('/api/settings', methods=['GET', 'POST'])
def settings():
    """Получить или сохранить настройки"""
    if request.method == 'POST':
        # Сохранение настроек
        # В реальной системе здесь была бы работа с БД
        return jsonify({"status": "saved", "message": "Настройки сохранены"})

    # Получение настроек
    return jsonify({
        "theme": "dark",
        "notifications": True,
        "risk_tolerance": "MEDIUM",
        "preferred_assets": ["BTC", "ETH", "SOL"],
        "language": "ru",
        "currency": "USD"
    })

# ============================================================
# ===================== API Routes - Risk ====================
# ============================================================

@app.route('/api/risk-assessment')
def get_risk_assessment():
    """Оценка рисков"""
    try:
        # Получаем данные для оценки
        prices = data_service.get_current_prices()

        # Рассчитываем волатильность
        volatilities = []
        for symbol in ['BTC', 'ETH', 'SOL']:
            data = data_service.get_historical_data(symbol)
            if data:
                import numpy as np
                closes = [d['close'] for d in data[-24:]]
                volatility = np.std(closes) / np.mean(closes)
                volatilities.append(volatility)

        avg_volatility = sum(volatilities) / len(volatilities) if volatilities else 0.5

        # Определяем уровень риска
        if avg_volatility < 0.03:
            overall_risk = "LOW"
        elif avg_volatility < 0.06:
            overall_risk = "MEDIUM"
        else:
            overall_risk = "HIGH"

        return jsonify({
            "overall_risk": overall_risk,
            "market_volatility": avg_volatility,
            "portfolio_risk": avg_volatility * 0.8,
            "risk_factors": [
                {"factor": "Волатильность рынка", "level": overall_risk.lower(), "score": avg_volatility},
                {"factor": "Концентрация портфеля", "level": "low", "score": 0.3},
                {"factor": "Ликвидность", "level": "low", "score": 0.25},
                {"factor": "Корреляция активов", "level": "medium", "score": 0.45}
            ],
            "recommendations": [
                "Рассмотрите диверсификацию портфеля",
                "Установите стоп-лосс на уровне -5%",
                "Снизьте позицию в высоковолатильных активах"
            ]
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================
# ===================== Error Handlers =======================
# ============================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

# ============================================================
# ===================== Main Entry Point =====================
# ============================================================

if __name__ == '__main__':
    # Создаем необходимые директории
    os.makedirs('reports', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)

    print("=" * 60)
    print("CryptoSignal Pro - Starting...")
    print("=" * 60)
    print("Training ML models...")

    # Предварительное обучение моделей
    try:
        btc_data = data_service.get_historical_data('BTC', period='3mo', interval='1h')
        analytics_orchestrator.train_all_models(btc_data)
        print("✓ Models trained successfully")
    except Exception as e:
        print(f"⚠ Model training failed: {e}")

    print("=" * 60)
    print("Server starting on http://localhost:5000")
    print("=" * 60)

    app.run(debug=True, port=5000, host='0.0.0.0')