import numpy as np
from pydantic import BaseModel, Field


# --- Input schemas ---


class CostBenefitInput(BaseModel):
    initial_investment: float = Field(..., gt=0, description="Initial investment in USD")
    annual_revenue: float = Field(..., ge=0, description="Expected annual revenue in USD")
    annual_costs: float = Field(..., ge=0, description="Annual operating costs in USD")
    growth_rate: float = Field(default=0.05, ge=0, le=1, description="Annual revenue growth rate")
    discount_rate: float = Field(default=0.10, ge=0, le=1, description="Discount rate for NPV")
    years: int = Field(default=5, ge=1, le=30, description="Projection period in years")


class MarketSizingInput(BaseModel):
    total_addressable_market: float = Field(..., gt=0, description="TAM in USD")
    serviceable_pct: float = Field(default=0.10, gt=0, le=1, description="% of TAM you can serve")
    obtainable_pct: float = Field(default=0.05, gt=0, le=1, description="% of SAM you can capture")
    market_growth_rate: float = Field(default=0.08, ge=0, le=1, description="Annual market growth")
    years: int = Field(default=5, ge=1, le=30)


class TechnicalViabilityInput(BaseModel):
    removal_efficiency: float = Field(..., ge=0, le=1, description="Contamination removal rate 0-1")
    energy_per_unit: float = Field(default=0, ge=0, description="kWh per unit processed")
    throughput_per_hour: float = Field(..., gt=0, description="Units processed per hour")
    target_daily_volume: float = Field(..., gt=0, description="Target daily units to process")
    equipment_cost: float = Field(default=0, ge=0, description="Equipment cost in USD")


# --- Output schemas ---


class CostBenefitResult(BaseModel):
    npv: float
    roi_pct: float
    payback_years: float | None
    annual_cash_flows: list[float]
    cumulative_cash_flows: list[float]
    total_revenue_5y: float
    total_costs_5y: float
    viable: bool
    summary: str


class MarketSizingResult(BaseModel):
    tam: float
    sam: float
    som: float
    som_projected: list[float]
    years_labels: list[str]
    summary: str


class TechnicalViabilityResult(BaseModel):
    hours_needed_per_day: float
    units_needed: int
    total_equipment_cost: float
    daily_energy_kwh: float
    monthly_energy_cost_est: float
    efficiency_rating: str
    scalability_rating: str
    summary: str


# --- Computation functions ---


def compute_cost_benefit(params: CostBenefitInput) -> CostBenefitResult:
    """Net Present Value, ROI, and payback period analysis."""
    cash_flows = []
    for year in range(1, params.years + 1):
        revenue = params.annual_revenue * ((1 + params.growth_rate) ** (year - 1))
        net = revenue - params.annual_costs
        cash_flows.append(round(net, 2))

    # NPV
    discounted = [
        cf / ((1 + params.discount_rate) ** i) for i, cf in enumerate(cash_flows, 1)
    ]
    npv = round(-params.initial_investment + sum(discounted), 2)

    # Cumulative cash flows
    cumulative = []
    running = -params.initial_investment
    for cf in cash_flows:
        running += cf
        cumulative.append(round(running, 2))

    # Payback period
    payback = None
    for i, cum in enumerate(cumulative):
        if cum >= 0:
            if i == 0:
                payback = round(params.initial_investment / cash_flows[0], 1)
            else:
                prev = cumulative[i - 1]
                payback = round(i + (-prev / (cum - prev)), 1)
            break

    total_revenue = sum(
        params.annual_revenue * ((1 + params.growth_rate) ** y)
        for y in range(params.years)
    )
    total_costs = params.initial_investment + params.annual_costs * params.years

    roi_pct = round(((total_revenue - total_costs) / params.initial_investment) * 100, 1)

    viable = npv > 0

    if viable:
        summary = f"Economically viable. NPV: ${npv:,.0f}, ROI: {roi_pct}%"
        if payback:
            summary += f", payback in {payback} years."
        else:
            summary += "."
    else:
        summary = f"Not economically viable under current assumptions. NPV: ${npv:,.0f}, ROI: {roi_pct}%."

    return CostBenefitResult(
        npv=npv,
        roi_pct=roi_pct,
        payback_years=payback,
        annual_cash_flows=cash_flows,
        cumulative_cash_flows=cumulative,
        total_revenue_5y=round(total_revenue, 2),
        total_costs_5y=round(total_costs, 2),
        viable=viable,
        summary=summary,
    )


def compute_market_sizing(params: MarketSizingInput) -> MarketSizingResult:
    """TAM, SAM, SOM analysis with multi-year projection."""
    tam = params.total_addressable_market
    sam = round(tam * params.serviceable_pct, 2)
    som = round(sam * params.obtainable_pct, 2)

    som_projected = []
    years_labels = []
    for y in range(params.years):
        projected = som * ((1 + params.market_growth_rate) ** y)
        som_projected.append(round(projected, 2))
        years_labels.append(f"Year {y + 1}")

    summary = (
        f"TAM: ${tam:,.0f} | SAM: ${sam:,.0f} | SOM: ${som:,.0f}. "
        f"Projected SOM in {params.years} years: ${som_projected[-1]:,.0f} "
        f"(growth: {params.market_growth_rate * 100:.0f}%/yr)."
    )

    return MarketSizingResult(
        tam=tam,
        sam=sam,
        som=som,
        som_projected=som_projected,
        years_labels=years_labels,
        summary=summary,
    )


def compute_technical_viability(params: TechnicalViabilityInput) -> TechnicalViabilityResult:
    """Technical feasibility: throughput, energy, scalability."""
    hours_needed = params.target_daily_volume / params.throughput_per_hour
    units_needed = int(np.ceil(hours_needed / 24))  # units running 24h to meet demand
    total_equipment = units_needed * params.equipment_cost
    daily_energy = params.energy_per_unit * params.target_daily_volume
    # Estimated at $0.10/kWh average
    monthly_energy = daily_energy * 30 * 0.10

    if params.removal_efficiency >= 0.90:
        eff_rating = "Excellent (>=90%)"
    elif params.removal_efficiency >= 0.70:
        eff_rating = "Good (70-90%)"
    elif params.removal_efficiency >= 0.50:
        eff_rating = "Moderate (50-70%)"
    else:
        eff_rating = "Low (<50%)"

    if units_needed <= 1:
        scale_rating = "Highly scalable - single unit meets demand"
    elif units_needed <= 5:
        scale_rating = "Scalable - few units needed"
    elif units_needed <= 20:
        scale_rating = "Moderate scalability - significant infrastructure"
    else:
        scale_rating = "Challenging scalability - large deployment required"

    summary = (
        f"Efficiency: {eff_rating}. Needs {units_needed} unit(s) running "
        f"{hours_needed:.1f}h/day. Equipment: ${total_equipment:,.0f}. "
        f"Energy: ${monthly_energy:,.0f}/month. {scale_rating}."
    )

    return TechnicalViabilityResult(
        hours_needed_per_day=round(hours_needed, 2),
        units_needed=units_needed,
        total_equipment_cost=round(total_equipment, 2),
        daily_energy_kwh=round(daily_energy, 2),
        monthly_energy_cost_est=round(monthly_energy, 2),
        efficiency_rating=eff_rating,
        scalability_rating=scale_rating,
        summary=summary,
    )
