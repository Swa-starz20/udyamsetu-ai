from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, localcontext
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]
Quantity = Annotated[int, Field(ge=0, le=10_000_000, strict=True)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Origin = Literal["user_assumption", "ai_estimate", "actual"]
Penny = Decimal("0.01")


class Cost(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: Label
    amount: Money


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    units: Quantity
    price: Money
    per_unit: Money
    fixed: Money
    origin: Origin = "user_assumption"


class FinanceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    startup: list[Cost] = Field(max_length=30)
    capital: Money
    financing: Money = Decimal(0)
    monthly_debt_payment: Money = Decimal(0)
    months: Annotated[int, Field(ge=1, le=36, strict=True)] = 3
    origin: Origin = "user_assumption"
    pessimistic: Scenario
    realistic: Scenario
    optimistic: Scenario


def amount(value: Decimal) -> str:
    return format(value.quantize(Penny, rounding=ROUND_HALF_UP), "f")


def simulate(inputs: FinanceInput) -> dict:
    with localcontext() as context:
        context.prec = 40
        startup = sum((item.amount for item in inputs.startup), Decimal(0))
        opening = inputs.capital + inputs.financing - startup
        results = {}
        for name in ("pessimistic", "realistic", "optimistic"):
            scenario = getattr(inputs, name)
            revenue = scenario.price * scenario.units
            variable = scenario.per_unit * scenario.units
            contribution = scenario.price - scenario.per_unit
            profit = revenue - variable - scenario.fixed
            net = profit - inputs.monthly_debt_payment
            break_even = (
                int((scenario.fixed / contribution).to_integral_value(rounding=ROUND_CEILING))
                if contribution > 0 else None
            )
            results[name] = {
                "revenue": amount(revenue),
                "variable_cost": amount(variable),
                "contribution_per_unit": amount(contribution),
                "total_contribution": amount(contribution * scenario.units),
                "operating_profit": amount(profit),
                "break_even_units": break_even,
                "break_even_revenue": amount(break_even * scenario.price) if break_even is not None else None,
                "net_monthly_cash_flow": amount(net),
                "closing_cash": amount(opening + inputs.months * net),
                "cash_forecast": [
                    {"month": month, "opening": amount(opening + (month - 1) * net),
                     "net_flow": amount(net), "closing": amount(opening + month * net)}
                    for month in range(1, inputs.months + 1)
                ],
            }
        return {
            "version": 1,
            "startup_requirement": amount(startup),
            "unfunded_startup": amount(max(Decimal(0), -opening)),
            "cash_after_startup": amount(opening),
            "scenarios": results,
        }
