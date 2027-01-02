"""docs/TOOLS.md is generated, fail when stale; the eval mocks must name real tools."""

import json

import gen_tools_doc as gen
import pytest

pytestmark = pytest.mark.anyio


async def test_tools_md_is_fresh():
    text, _ = await gen.render()
    assert gen.OUT.read_text() == text, (
        "docs/TOOLS.md is stale: run `uv run python tools/gen_tools_doc.py`"
    )


async def test_eval_mocks_answer_existing_tools():
    for path, listing in (await gen.tool_lists()).items():
        mocked = {p.stem for p in path.parent.glob("*.md")}
        assert mocked, f"no mocks in {path.parent}"
        assert mocked <= {t["name"] for t in json.loads(listing)["tools"]}


def test_parameter_wording_ignores_schema_titles_and_rejects_unknown_shapes():
    schema = {"anyOf": [{"type": "string"}, {"type": "null"}], "default": None}
    assert gen.parameter("tag", schema, False) == "- `tag` (string, optional)"
    assert gen.parameter("tag", schema | {"title": "Tag"}, False) == "- `tag` (string, optional)"
    limit = {"type": "integer", "default": 20, "description": "Rows"}
    assert gen.parameter("limit", limit, False) == "- `limit` (integer, default 20): Rows"
    assert gen.parameter("vmid", {"type": "integer"}, True) == "- `vmid` (integer, required)"
    with pytest.raises(ValueError, match="no wording"):
        gen.type_name({"$ref": "#/$defs/New"})
