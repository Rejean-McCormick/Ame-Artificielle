from src.ontology import PiOntology


def test_project_ontology_file_loads_even_with_historical_markdown_fence():
    ontology = PiOntology("data/pi_ontology.json")
    assert set(range(10)).issubset(set(ontology.digits_present))


def test_digit_has_interpretation_text():
    ontology = PiOntology("data/pi_ontology.json")
    for digit in range(10):
        analysis = ontology.get_analysis(digit)
        assert isinstance(analysis, dict)
        assert any(str(v).strip() for v in analysis.values())
