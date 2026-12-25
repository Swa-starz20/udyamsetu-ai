import pytest
from pydantic import ValidationError

from app.finance import FinanceInput, Scenario, simulate


def inputs(price="100.00", units=20):
    scenario = {"units": units, "price": price, "per_unit": "40.00", "fixed": "601.00"}
    return FinanceInput(
        startup=[{"label": "Equipment", "amount": "1200.00"}], capital="1000", financing="100",
        monthly_debt_payment="20", months=2, realistic=scenario,
        optimistic={**scenario, "units": units + 5}, pessimistic={**scenario, "units": 0},
    )


def test_financial_ledger():
    result = simulate(inputs())
    assert result["unfunded_startup"] == "100.00"
    realistic = result["scenarios"]["realistic"]
    assert realistic["revenue"] == "2000.00"
    assert realistic["variable_cost"] == "800.00"
    assert realistic["operating_profit"] == "599.00"
    assert realistic["break_even_units"] == 11
    assert realistic["break_even_revenue"] == "1100.00"
    assert realistic["closing_cash"] == "1058.00"
    assert realistic["cash_forecast"][-1]["opening"] == "479.00"
    assert result["scenarios"]["pessimistic"]["revenue"] == "0.00"
    assert result["scenarios"]["pessimistic"]["closing_cash"] == "-1342.00"


@pytest.mark.parametrize("price", ["40", "39.99"])
def test_nonpositive_margin(price):
    result = simulate(inputs(price=price))["scenarios"]["realistic"]
    assert result["break_even_units"] is None
    assert result["break_even_revenue"] is None


@pytest.mark.parametrize("price", ["NaN", "Infinity", "-1", "0.001", "123456789012345"])
def test_invalid_money(price):
    with pytest.raises(ValidationError):
        Scenario(units=1, price=price, per_unit=0, fixed=0)


def test_large_and_decimal_values():
    data = inputs("999999999999.99", 9999995)
    result = simulate(data)["scenarios"]["optimistic"]
    assert result["revenue"] == "9999999999999900000.00"
