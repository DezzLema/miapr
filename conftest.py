from stats import MetricsPlugin


def pytest_configure(config):
    config.pluginmanager.register(MetricsPlugin(), "stats")
