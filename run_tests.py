import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

SUITES = {
    "1": ("Все тесты ЛР2 (Selenium)", ["selenium_suite"]),
    "2": ("Все тесты ЛР3 (Playwright)", ["playwright_suite"]),
    "3": ("Обе лабораторные подряд", ["selenium_suite", "playwright_suite"]),
}
ENGINE = {"selenium_suite": "selenium", "playwright_suite": "playwright"}


def run_suite(suite: str) -> int:
    RESULTS.mkdir(exist_ok=True)
    env = dict(os.environ)
    env["ENGINE"] = ENGINE[suite]
    env["METRICS_OUT"] = str(RESULTS / f"{ENGINE[suite]}.jsonl")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    print(f"\npytest {suite}", flush=True)
    return subprocess.run(
        [sys.executable, "-m", "pytest", suite, "-q"],
        cwd=ROOT, env=env).returncode


def run_choice(choice: str) -> int:
    title, suites = SUITES[choice]
    print(f"\nЗапуск: {title}")
    codes = [run_suite(suite) for suite in suites]
    print("\nИтог:")
    for suite, code in zip(suites, codes):
        state = "есть упавшие тесты (ожидаемо для стенда)" if code == 1 else f"код {code}"
        print(f"  {suite}: {state}")
    print(f"  метрики: {RESULTS}")
    return 0


def show_menu() -> None:
    for key, (title, _) in SUITES.items():
        print(f"  {key}. {title}")
    print("  0. Выход")



def menu() -> int:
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
            print("Нет такого пункта, попробуйте снова.")


def main() -> int:
    if len(sys.argv) > 1:
        choice = sys.argv[1]
        if choice not in SUITES:
            print("Использование: python run_tests.py [1|2|3]")
            return 2
        return run_choice(choice)
    return menu()


if __name__ == "__main__":
    raise SystemExit(main())
