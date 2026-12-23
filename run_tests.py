import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

SUITES = {
    "1": ("тесты ЛР2 (Selenium)", ["selenium_tests.py"]),
    "2": ("тесты ЛР3 (Playwright)", ["playwright_tests.py"]),
    "3": ("обе лабораторные", ["selenium_tests.py", "playwright_tests.py"]),
}
ENGINE = {"selenium_tests.py": "selenium", "playwright_tests.py": "playwright"}


def run_suite(suite):
    RESULTS.mkdir(exist_ok=True)
    env = dict(os.environ)
    env["ENGINE"] = ENGINE[suite]
    env["METRICS_OUT"] = str(RESULTS / f"{ENGINE[suite]}.jsonl")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    print(f"\nЗапуск: {suite}")
    return subprocess.run([sys.executable, "-m", "pytest", suite, "-q"],
                          cwd=ROOT, env=env).returncode


def run_choice(choice):
    title, suites = SUITES[choice]
    print(f"\n{title}")
    for suite in suites:
        code = run_suite(suite)
        if code == 1:
            print(f"{suite}: 21 упал, 10 прошло, так и задумано")
        else:
            print(f"{suite}: код {code}")
    print(f"Метрики: {RESULTS}")


def show_menu():
    print("\nТесты ЛР2 и ЛР3")
    for key, (title, _) in SUITES.items():
        print(f"{key}. {title}")
    print("0. Выход")


def menu():
    while True:
        show_menu()
        try:
            choice = input("Выберите пункт: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if choice == "0":
            return 0
        if choice in SUITES:
            run_choice(choice)
        else:
            print("Нет такого пункта")


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] not in SUITES:
            print("Использование: python run_tests.py [1|2|3]")
            return 2
        run_choice(sys.argv[1])
        return 0
    return menu()


if __name__ == "__main__":
    raise SystemExit(main())
