from pathlib import Path

from arr_validation.config_loader import load_framework_config


def test_load_framework_config() -> None:
    config = load_framework_config(Path("configs/arr_schedule.yaml"))

    assert config.tableau.dashboard_url.startswith("https://prod-useast-b.online.tableau.com")
    assert config.excel.workbook_relative_path.endswith("Prod) 2.xlsx")
    assert any(rule.target_sheet == "Enterprise" for rule in config.excel.sheet_routing_rules)
    assert len(config.scenarios) >= 5
