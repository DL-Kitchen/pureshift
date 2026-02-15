import pytest
import respx
from httpx import Response

from src.science import literature


def test_reconstruct_abstract():
    inverted = {"Water": [0], "is": [1], "essential": [2], "for": [3], "life": [4]}
    result = literature._reconstruct_abstract(inverted)
    assert result == "Water is essential for life"


def test_reconstruct_abstract_empty():
    assert literature._reconstruct_abstract(None) == ""
    assert literature._reconstruct_abstract({}) == ""


@respx.mock
@pytest.mark.asyncio
async def test_search_papers():
    mock_response = {
        "results": [
            {
                "id": "W123",
                "title": "Microplastic removal from water",
                "authorships": [
                    {"author": {"display_name": "Jane Doe"}},
                    {"author": {"display_name": "John Smith"}},
                ],
                "publication_year": 2024,
                "doi": "10.1234/test",
                "abstract_inverted_index": {"Test": [0], "abstract": [1]},
                "cited_by_count": 42,
                "relevance_score": 0.95,
            }
        ]
    }

    respx.get("https://api.openalex.org/works").mock(
        return_value=Response(200, json=mock_response)
    )

    papers = await literature.search_papers("microplastics water treatment")
    assert len(papers) == 1
    assert papers[0]["title"] == "Microplastic removal from water"
    assert papers[0]["year"] == 2024
    assert papers[0]["citations_count"] == 42
    assert "Jane Doe" in papers[0]["authors"]
    assert papers[0]["abstract"] == "Test abstract"


@respx.mock
@pytest.mark.asyncio
async def test_search_papers_empty_results():
    respx.get("https://api.openalex.org/works").mock(
        return_value=Response(200, json={"results": []})
    )
    papers = await literature.search_papers("nonexistent topic xyz")
    assert papers == []
