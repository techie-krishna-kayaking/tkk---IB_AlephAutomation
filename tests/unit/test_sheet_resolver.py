from arr_validation.models import SheetRoutingRule
from arr_validation.sheet_resolver import SheetResolver


def test_sheet_resolver_picks_enterprise() -> None:
    resolver = SheetResolver(
        rules=[
            SheetRoutingRule(
                name="route_enterprise",
                target_sheet="Enterprise",
                when={"sales_designation_new": ["Enterprise"]},
                priority=1,
            ),
            SheetRoutingRule(
                name="route_sp",
                target_sheet="SP",
                when={"sales_designation_new": ["SP"]},
                priority=2,
            ),
        ]
    )

    result = resolver.resolve({"sales_designation_new": "Enterprise"})

    assert result.sheet_name == "Enterprise"
    assert result.rule_name == "route_enterprise"
    assert result.score == 1
