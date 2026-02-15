import os
from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from src.db import local
from src.db.models import Session, Solution
from src.main import app
from src.science.literature import compute_literature_score
from src.science.models import (
    CostBenefitInput,
    EnvironmentalImpactInput,
    MarketSizingInput,
    TechnicalViabilityInput,
    compute_cost_benefit,
    compute_environmental_impact,
    compute_market_sizing,
    compute_technical_viability,
)
from src.science.protocols import parse_confidence_level, parse_evidence_score
from src.science.scoring import compute_integrated_score


# --- Fixtures ---


@pytest.fixture(autouse=True)
def temp_db(tmp_path):
    db_path = tmp_path / "test.db"
    local.DB_PATH = db_path
    local.init_db()
    yield
    if db_path.exists():
        os.remove(db_path)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_papers():
    return [
        {
            "title": "Advanced membrane filtration for microplastic removal",
            "authors": ["Smith J.", "Doe A."],
            "year": 2024,
            "doi": "10.1234/test1",
            "abstract": "Study on membrane filtration efficiency.",
            "citations_count": 150,
            "relevance_score": 180,
        },
        {
            "title": "Nanoplastic contamination in freshwater systems",
            "authors": ["Lee K."],
            "year": 2023,
            "doi": "10.1234/test2",
            "abstract": "Comprehensive review of nanoplastic sources.",
            "citations_count": 85,
            "relevance_score": 160,
        },
        {
            "title": "Electrocoagulation for water treatment",
            "authors": ["Garcia M.", "Wilson T."],
            "year": 2025,
            "doi": "10.1234/test3",
            "abstract": "Novel electrocoagulation approach.",
            "citations_count": 12,
            "relevance_score": 140,
        },
    ]


@pytest.fixture
def saved_solution():
    session = Session(problem="microplastics in drinking water")
    local.save_session(session)
    solution = Solution(
        session_id=session.id,
        problem="microplastics in drinking water",
        proposal="Build a membrane filtration system using advanced nanomaterials.",
    )
    local.save_solution(solution)
    return solution


# --- Literature scoring tests ---


class TestLiteratureScore:
    def test_empty_papers(self):
        result = compute_literature_score([])
        assert result["score"] == 0
        assert result["paper_count"] == 0

    def test_score_with_papers(self, sample_papers):
        result = compute_literature_score(sample_papers)
        assert 0 < result["score"] <= 100
        assert result["paper_count"] == 3
        assert result["total_citations"] == 247
        assert result["high_impact_papers"] == 1  # only the 150-citation one

    def test_high_score_for_strong_evidence(self):
        papers = [
            {
                "title": f"Paper {i}",
                "year": 2025,
                "citations_count": 200,
                "relevance_score": 190,
            }
            for i in range(10)
        ]
        result = compute_literature_score(papers)
        assert result["score"] >= 70

    def test_low_score_for_weak_evidence(self):
        papers = [
            {"title": "Old paper", "year": 2005, "citations_count": 2, "relevance_score": 20}
        ]
        result = compute_literature_score(papers)
        assert result["score"] < 30


# --- Economic model tests ---


class TestCostBenefit:
    def test_profitable_venture(self):
        params = CostBenefitInput(
            initial_investment=100_000,
            annual_revenue=80_000,
            annual_costs=30_000,
        )
        result = compute_cost_benefit(params)
        assert result.npv > 0
        assert result.roi_pct > 0
        assert result.viable is True
        assert result.payback_years is not None
        assert result.payback_years < 5
        assert len(result.annual_cash_flows) == 5

    def test_unprofitable_venture(self):
        params = CostBenefitInput(
            initial_investment=1_000_000,
            annual_revenue=10_000,
            annual_costs=50_000,
        )
        result = compute_cost_benefit(params)
        assert result.npv < 0
        assert result.viable is False

    def test_growth_rate_impact(self):
        base = CostBenefitInput(
            initial_investment=100_000,
            annual_revenue=50_000,
            annual_costs=30_000,
            growth_rate=0,
        )
        growing = CostBenefitInput(
            initial_investment=100_000,
            annual_revenue=50_000,
            annual_costs=30_000,
            growth_rate=0.20,
        )
        assert compute_cost_benefit(growing).npv > compute_cost_benefit(base).npv


class TestMarketSizing:
    def test_basic_sizing(self):
        params = MarketSizingInput(
            total_addressable_market=1_000_000_000,
            serviceable_pct=0.10,
            obtainable_pct=0.05,
        )
        result = compute_market_sizing(params)
        assert result.tam == 1_000_000_000
        assert result.sam == 100_000_000
        assert result.som == 5_000_000
        assert len(result.som_projected) == 5
        # SOM grows each year
        assert result.som_projected[-1] > result.som_projected[0]


class TestTechnicalViability:
    def test_efficient_system(self):
        params = TechnicalViabilityInput(
            removal_efficiency=0.95,
            energy_per_unit=0.5,
            throughput_per_hour=1000,
            target_daily_volume=10_000,
            equipment_cost=50_000,
        )
        result = compute_technical_viability(params)
        assert result.efficiency_rating == "Excellent (>=90%)"
        assert result.units_needed >= 1
        assert result.daily_energy_kwh == 5000

    def test_low_efficiency_system(self):
        params = TechnicalViabilityInput(
            removal_efficiency=0.30,
            energy_per_unit=2,
            throughput_per_hour=100,
            target_daily_volume=50_000,
            equipment_cost=200_000,
        )
        result = compute_technical_viability(params)
        assert result.efficiency_rating == "Low (<50%)"
        assert result.units_needed > 1


class TestEnvironmentalImpact:
    def test_basic_impact(self):
        params = EnvironmentalImpactInput(
            contaminant_type="microplastics",
            daily_volume_liters=10_000,
            contaminant_concentration_mg_l=0.5,
            removal_efficiency=0.90,
        )
        result = compute_environmental_impact(params)
        assert result.contaminant_type == "microplastics"
        assert result.contaminant_removed_kg_day > 0
        assert result.contaminant_removed_kg_year > result.contaminant_removed_kg_day
        assert result.water_treated_liters_day == 10_000
        assert result.water_treated_m3_year > 0
        assert result.people_served_estimate == 66  # 10000 / 150

    def test_co2_savings(self):
        params = EnvironmentalImpactInput(
            contaminant_type="PFAS",
            daily_volume_liters=50_000,
            contaminant_concentration_mg_l=0.01,
            removal_efficiency=0.95,
            energy_per_liter=0.001,
            baseline_energy_per_liter=0.010,
        )
        result = compute_environmental_impact(params)
        assert result.co2_saved_kg_year > 0
        assert result.co2_saved_tons_year > 0
        assert result.energy_saved_vs_baseline_kwh_year > 0

    def test_zero_savings_when_same_energy(self):
        params = EnvironmentalImpactInput(
            contaminant_type="lead",
            daily_volume_liters=1000,
            contaminant_concentration_mg_l=0.1,
            removal_efficiency=0.80,
            energy_per_liter=0.005,
            baseline_energy_per_liter=0.005,
        )
        result = compute_environmental_impact(params)
        assert result.co2_saved_kg_year == 0
        assert result.energy_saved_vs_baseline_kwh_year == 0

    def test_summary_contains_key_info(self):
        params = EnvironmentalImpactInput(
            contaminant_type="nitrates",
            daily_volume_liters=20_000,
            contaminant_concentration_mg_l=50,
            removal_efficiency=0.85,
        )
        result = compute_environmental_impact(params)
        assert "nitrates" in result.summary
        assert "kg/year" in result.summary
        assert "people" in result.summary


# --- Protocol parsing tests ---


class TestProtocolParsing:
    def test_parse_confidence_high(self):
        text = "### Confidence Level\nHIGH: Strong evidence supports this approach."
        assert parse_confidence_level(text) == "HIGH"

    def test_parse_confidence_medium(self):
        text = "### Confidence Level: MEDIUM"
        assert parse_confidence_level(text) == "MEDIUM"

    def test_parse_confidence_low(self):
        text = "## Confidence Level\n**LOW** - highly uncertain"
        assert parse_confidence_level(text) == "LOW"

    def test_parse_confidence_unknown(self):
        text = "No confidence section here."
        assert parse_confidence_level(text) == "UNKNOWN"

    def test_parse_evidence_score(self):
        text = "### Evidence Score: [7]/10\nStrong evidence."
        assert parse_evidence_score(text) == 7

    def test_parse_evidence_score_alt_format(self):
        text = "Evidence Score: 8/10"
        assert parse_evidence_score(text) == 8

    def test_parse_evidence_score_missing(self):
        text = "No score here."
        assert parse_evidence_score(text) is None


# --- Integrated scoring tests ---


class TestIntegratedScoring:
    def test_literature_only(self, sample_papers):
        result = compute_integrated_score(papers=sample_papers)
        assert 0 < result.confidence_score <= 100
        assert result.confidence_label in ("HIGH", "MEDIUM", "LOW")
        assert result.literature_score > 0
        assert result.economic_analysis is None
        assert result.protocol_report is None

    def test_with_all_levels(self, sample_papers):
        cost_params = CostBenefitInput(
            initial_investment=100_000,
            annual_revenue=80_000,
            annual_costs=30_000,
        )
        market_params = MarketSizingInput(total_addressable_market=1_000_000_000)
        tech_params = TechnicalViabilityInput(
            removal_efficiency=0.92,
            throughput_per_hour=500,
            target_daily_volume=5000,
            equipment_cost=25_000,
        )
        protocol = "### Evidence Score: [8]/10\n### Confidence Level\nHIGH"

        result = compute_integrated_score(
            papers=sample_papers,
            cost_benefit_params=cost_params,
            market_params=market_params,
            technical_params=tech_params,
            protocol_report=protocol,
        )
        assert result.confidence_score > 50
        assert result.confidence_label in ("HIGH", "MEDIUM")
        assert result.economic_analysis is not None
        assert result.market_analysis is not None
        assert result.technical_analysis is not None
        assert result.evidence_score_ai == 8

    def test_no_papers_low_score(self):
        result = compute_integrated_score(papers=[])
        assert result.literature_score == 0
        assert result.confidence_label in ("LOW", "MEDIUM")

    def test_with_environmental_impact(self, sample_papers):
        env_params = EnvironmentalImpactInput(
            contaminant_type="microplastics",
            daily_volume_liters=10_000,
            contaminant_concentration_mg_l=0.5,
            removal_efficiency=0.90,
        )
        result = compute_integrated_score(
            papers=sample_papers,
            environmental_params=env_params,
        )
        assert result.environmental_impact is not None
        assert result.environmental_impact.contaminant_type == "microplastics"
        assert "Environmental" in result.summary


# --- Verification endpoint test ---


class TestVerificationEndpoint:
    @respx.mock
    @patch("src.science.protocols.ai_engine.generate", new_callable=AsyncMock)
    def test_verify_solution(self, mock_ai, saved_solution, client):
        respx.get("https://api.openalex.org/works").mock(
            return_value=httpx.Response(200, json={
                "results": [
                    {
                        "id": "W1",
                        "title": "Test paper",
                        "authorships": [{"author": {"display_name": "Doe"}}],
                        "publication_year": 2024,
                        "doi": "10.1/test",
                        "abstract_inverted_index": {"Test": [0]},
                        "cited_by_count": 50,
                        "relevance_score": 120,
                    }
                ]
            })
        )

        mock_ai.return_value = (
            "## SCIENTIFIC ASSESSMENT\n"
            "### Evidence Score: [6]/10\n"
            "Some analysis here.\n"
            "### Confidence Level\nMEDIUM"
        )

        resp = client.post(
            f"/api/solutions/{saved_solution.id}/verify",
            json={"include_protocol": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "confidence_score" in data
        assert "confidence_label" in data
        assert data["literature_score"] > 0
        assert data["protocol_report"] is not None
        assert data["evidence_score_ai"] == 6

    def test_verify_nonexistent_solution(self, client):
        resp = client.post("/api/solutions/nonexistent/verify", json={})
        assert resp.status_code == 404

    @respx.mock
    @patch("src.science.protocols.ai_engine.generate", new_callable=AsyncMock)
    def test_verify_with_economic_params(self, mock_ai, saved_solution, client):
        respx.get("https://api.openalex.org/works").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        mock_ai.return_value = "### Evidence Score: [5]/10\n### Confidence Level\nMEDIUM"

        resp = client.post(
            f"/api/solutions/{saved_solution.id}/verify",
            json={
                "include_protocol": True,
                "cost_benefit": {
                    "initial_investment": 50000,
                    "annual_revenue": 40000,
                    "annual_costs": 15000,
                },
                "market_sizing": {
                    "total_addressable_market": 500000000,
                },
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["economic_analysis"] is not None
        assert data["economic_analysis"]["viable"] is True
        assert data["market_analysis"] is not None
        assert data["market_analysis"]["tam"] == 500000000
