"""
Скрипт проверки совместимости библиотек с Python 3.13
"""
import sys
import platform


def check_python_version():
    """Проверка версии Python"""
    version = sys.version_info
    print("=" * 60)
    print("CryptoAnalytics Pro - Проверка совместимости")
    print("=" * 60)
    print(f"Python версия: {platform.python_version()}")
    print(f"Платформа: {platform.system()} {platform.machine()}")

    if version.major == 3 and version.minor >= 13:
        print("✓ Python 3.13+ обнаружен")
        return True
    elif version.major == 3 and version.minor >= 10:
        print("⚠ Python 3.10-3.12 обнаружен (рекомендуется 3.13+)")
        return True
    else:
        print("✗ Требуется Python 3.10 или выше")
        return False


def check_libraries():
    """Проверка установленных библиотек"""
    libraries = {
        'flask': 'Flask',
        'flask_cors': 'Flask-CORS',
        'numpy': 'NumPy',
        'pandas': 'Pandas',
        'sklearn': 'scikit-learn',
        'yfinance': 'yfinance',
        'reportlab': 'ReportLab',
        'openpyxl': 'openpyxl',
        'matplotlib': 'Matplotlib'
    }

    print("\n" + "=" * 60)
    print("Проверка установленных библиотек:")
    print("=" * 60)

    all_installed = True

    for module, name in libraries.items():
        try:
            mod = __import__(module)
            version = getattr(mod, '__version__', 'unknown')
            print(f"✓ {name:20s} версия: {version}")
        except ImportError:
            print(f"✗ {name:20s} НЕ УСТАНОВЛЕН")
            all_installed = False

    return all_installed


def main():
    """Главная функция"""
    python_ok = check_python_version()
    libs_ok = check_libraries()

    print("\n" + "=" * 60)
    if python_ok and libs_ok:
        print("✓ Все проверки пройдены успешно!")
        print("Запустите приложение командой: python app.py")
    else:
        print("✗ Обнаружены проблемы")
        if not python_ok:
            print("  - Обновите Python до версии 3.13+")
        if not libs_ok:
            print("  - Установите недостающие библиотеки: pip install -r requirements.txt")
    print("=" * 60)


if __name__ == "__main__":
    main()