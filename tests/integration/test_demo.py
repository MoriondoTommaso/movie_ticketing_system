import os
import subprocess
import sys


def run_demo(environ):
    return subprocess.run(
        [sys.executable, "-m", "src.demo_concurrency"],
        env=environ,
        capture_output=True,
        text=True,
        timeout=40,
        check=False,
    )


def test_demo_refuses_development_port():
    environ = {**os.environ, "TEST_DB_PORT": os.environ["DB_PORT"]}
    result = run_demo(environ)
    assert result.returncode != 0
    assert "Unsafe test database target" in result.stderr


def test_demo_is_repeatable(empty_database):
    for _ in range(2):
        result = run_demo(os.environ)
        assert result.returncode == 0, result.stderr
        assert "Capacity 10, sold 9, history 9" in result.stdout
        assert "One purchase, one capacity rejection" in result.stdout
        assert "Final sold 10, history 10" in result.stdout
