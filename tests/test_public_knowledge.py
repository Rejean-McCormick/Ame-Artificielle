import json
from pathlib import Path
import shutil
import subprocess

import pytest

from src.knowledge import KNOWLEDGE_PROFILE, build_knowledge_kristal, select_knowledge


PERSON = "person:fictional-artist"
CUTOFF = "2000-12-31"
CREATED = "2001-01-01T00:00:00Z"


def _entry(entry_id, published_on, *, topics=None, status="public_statement"):
    return {
        "id": entry_id,
        "statement": f"Énoncé public fictif {entry_id}",
        "topics": ["Art"] if topics is None else topics,
        "source": {
            "title": f"Déclaration publique fictive {entry_id}",
            "url": f"https://example.invalid/records/{entry_id}",
            "published_on": published_on,
        },
        "status": status,
    }


def _corpus():
    entries = [
        _entry("early", "1990-05-01", topics=["Art", "Méthode"]),
        _entry("late", "1998-08-01", status="public_record"),
        _entry("other", "1990-05-01", topics=["Exposition"]),
    ]
    return build_knowledge_kristal(person_id=PERSON, cutoff=CUTOFF, created_at=CREATED, entries=entries)


def _framework():
    for parent in Path(__file__).resolve().parents:
        framework = parent / "Kristal" / "Kristal-Framework"
        if (framework / "spec" / "v5").is_dir():
            return framework
    pytest.skip("local Kristal Framework v5 checkout is unavailable")


def test_native_corpus_validates_against_the_local_v5_schema():
    jsonschema = pytest.importorskip("jsonschema")
    schema_path = _framework() / "spec" / "v5" / "02-schemas" / "structured-epistemic-state.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER)

    corpus = _corpus()
    validator.validate(corpus)

    assert corpus["created_at"] == CREATED
    assert corpus["extensions"][KNOWLEDGE_PROFILE] == {"version": "1", "person_id": PERSON, "cutoff": CUTOFF}
    assert all(assertion["certainty_level"] == "unknown" for assertion in corpus["assertions"])
    assert all("validation" not in assertion for assertion in corpus["assertions"])


def test_state_and_assertion_ids_match_the_framework_jcs_reference():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is unavailable for the independent JCS check")
    jcs_path = _framework() / "reference" / "js" / "src" / "jcs.mjs"
    corpus = _corpus()
    script = """
        import {createHash} from 'node:crypto';
        import {readFileSync} from 'node:fs';
        const {canonicalize} = await import(process.argv[1]);
        const payload = JSON.parse(readFileSync(0, 'utf8'));
        const {state_id, content_hash, ...target} = payload;
        const digest = value => createHash('sha256').update(canonicalize(value)).digest('hex');
        const assertions = target.assertions.map(({assertion_id, ...assertion}) => 'sha256:' + digest(assertion));
        process.stdout.write(JSON.stringify({state: 'sha256:' + digest(target), assertions}));
    """

    command = [node, "--input-type=module", "-e", " ".join(script.splitlines()), jcs_path.as_uri()]
    output = subprocess.run(command, input=json.dumps(corpus), capture_output=True, text=True, check=True)
    matched = json.loads(output.stdout)
    assert matched["state"] == corpus["state_id"]
    assert matched["assertions"] == [assertion["assertion_id"] for assertion in corpus["assertions"]]


def test_select_knowledge_preserves_attribution_and_historical_availability():
    corpus = _corpus()
    early = select_knowledge(corpus, person_id=PERSON, topics=("art",), as_of="1990-05-01")
    later = select_knowledge(corpus, person_id=PERSON, topics=("ART",), as_of=CUTOFF)

    assert early[0]["source"] == _entry("early", "1990-05-01")["source"]
    assert early[0]["assertion_id"] == corpus["assertions"][0]["assertion_id"]
    assert [(item["id"], item["status"]) for item in later] == [("early", "public_statement"), ("late", "public_record")]
    assert early == later[:1]
    assert select_knowledge(corpus, person_id=PERSON, topics=["art"], as_of="1990-04-30") == ()
    assert select_knowledge(corpus, person_id=PERSON, topics=["unrelated"], as_of=CUTOFF) == ()
    assert select_knowledge(corpus, person_id=PERSON, topics=[], as_of=CUTOFF) == ()


def test_knowledge_corpus_ids_are_stable_under_reordering_and_change_with_content():
    first = _entry("a", "1990-05-01", topics=["Z", "A"])
    second = _entry("b", "1990-05-02")
    version = {"person_id": PERSON, "cutoff": CUTOFF, "created_at": CREATED}
    corpus = build_knowledge_kristal(**version, entries=[first, second])
    reordered = build_knowledge_kristal(**version, entries=[second, {**first, "topics": ["A", "Z"]}])
    changed = build_knowledge_kristal(**version, entries=[first, {**second, "statement": "Une autre paraphrase."}])

    assert reordered == corpus
    assert changed["state_id"] != corpus["state_id"]
    assert changed["assertions"][0]["assertion_id"] == corpus["assertions"][0]["assertion_id"]


def test_selection_rejects_cross_persona_future_and_changed_artifacts():
    corpus = _corpus()
    with pytest.raises(ValueError, match="person_id does not match"):
        select_knowledge(corpus, person_id="person:other", topics=["art"], as_of=CUTOFF)
    with pytest.raises(ValueError, match="as_of must be on or before"):
        select_knowledge(corpus, person_id=PERSON, topics=["art"], as_of="2001-01-01")

    corpus["assertions"][0]["statement"]["object"]["value"] = "Affirmation modifiée."
    with pytest.raises(ValueError, match="canonical public corpus"):
        select_knowledge(corpus, person_id=PERSON, topics=["art"], as_of=CUTOFF)


@pytest.mark.parametrize("entry, message", [
    (_entry("future", "2001-01-01"), "published after"),
    (_entry("private", "1999-01-01", status="private"), "status must be public"),
    (_entry("invalid-date", "19990501"), "YYYY-MM-DD"),
    (_entry("no-topics", "1999-01-01", topics=[]), "requires at least one topic"),
    ({**_entry("extra", "1999-01-01"), "inner_thoughts": "unavailable"}, "requires exactly"),
])
def test_build_rejects_outside_scope_or_malformed_entries(entry, message):
    with pytest.raises(ValueError, match=message):
        build_knowledge_kristal(person_id=PERSON, cutoff=CUTOFF, created_at=CREATED, entries=[entry])
