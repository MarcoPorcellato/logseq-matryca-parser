import json
import re

import pytest

from logseq_matryca_parser.forge import (
    FlatListForgeVisitor,
    ForgeExporter,
    JSONForgeVisitor,
    MarkdownForgeVisitor,
    ObsidianForgeVisitor,
    _build_local_embed_index,
    _page_properties_to_yaml_frontmatter,
)
from logseq_matryca_parser.logos_core import LogseqNode


@pytest.fixture
def sample_ast() -> list[LogseqNode]:
    child = LogseqNode(
        uuid="456",
        content="Figlio",
        indent_level=1,
        properties={"custom": "valore"},
        parent_id="123",
    )
    root = LogseqNode(uuid="123", content="Radice", indent_level=0, children=[child])
    return [root]


def test_forge_clean_markdown(sample_ast: list[LogseqNode]) -> None:
    md_output = ForgeExporter.to_clean_markdown(sample_ast)
    assert "- Radice" in md_output
    assert "  - Figlio" in md_output
    assert "[:custom valore]" in md_output


def test_forge_flat_list(sample_ast: list[LogseqNode]) -> None:
    flat = ForgeExporter.to_flat_list(sample_ast)
    assert len(flat) == 2
    assert flat[1]["parent_id"] == "123"


def test_forge_json_nested_structure(sample_ast: list[LogseqNode]) -> None:
    json_payload = json.loads(ForgeExporter.to_json(sample_ast))
    assert len(json_payload) == 1
    assert json_payload[0]["uuid"] == "123"
    assert len(json_payload[0]["children"]) == 1
    assert json_payload[0]["children"][0]["uuid"] == "456"


def test_forge_obsidian_markdown_translation() -> None:
    block_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    child = LogseqNode(
        uuid="22222222-2222-2222-2222-222222222222",
        content="Target block",
        clean_text="Target block",
        indent_level=1,
        parent_id="11111111-1111-1111-1111-111111111111",
        source_uuid=block_id,
        synthetic_id=False,
        properties={"id": block_id},
    )
    root = LogseqNode(
        uuid="11111111-1111-1111-1111-111111111111",
        content=f"Ref (({block_id})) and [[Wiki Page]]",
        clean_text=f"Ref (({block_id})) and [[Wiki Page]]",
        indent_level=0,
        block_refs=[block_id],
        children=[child],
    )
    page_props = {"title": "MyPage", "type": "project"}
    md = ForgeExporter.to_obsidian_markdown([root], page_props)
    assert md.startswith("---\n")
    assert "type: project" in md
    assert "title: MyPage" in md
    assert "id::" not in md
    assert "[[Wiki Page]]" in md
    assert re.search(r"\[\[MyPage#\^[0-9a-f]+\]\]", md)
    assert not re.search(r"\(\([a-f0-9-]{36}\)\)", md)
    assert "Target block ^" in md


@pytest.mark.parametrize(
    ("visitor_cls", "method_name"),
    [
        (JSONForgeVisitor, "get_json"),
        (FlatListForgeVisitor, "get_data"),
        (MarkdownForgeVisitor, "get_markdown"),
    ],
)
def test_forge_visitors_are_ast_compatible(visitor_cls: type[object], method_name: str) -> None:
    visitor = visitor_cls()  # type: ignore[call-arg]
    assert hasattr(visitor, "visit_node")
    assert hasattr(visitor, "depart_node")
    assert hasattr(visitor, method_name)


# ── direct ObsidianForgeVisitor tests (issue #30) ────────────────────────


class TestObsidianForgeVisitorDirect:
    """Unit tests for ObsidianForgeVisitor constructed directly (not via ForgeExporter)."""

    def test_yaml_frontmatter_from_page_properties(self):
        """_page_properties_to_yaml_frontmatter emits --- delimited YAML."""
        props = {"title": "MyPage", "type": "project", "tags": "a, b"}
        header = _page_properties_to_yaml_frontmatter(props)
        assert header.startswith("---\n")
        assert "title: MyPage" in header
        assert "type: project" in header
        assert header.endswith("---\n\n")

    def test_yaml_frontmatter_empty_properties_returns_empty(self):
        assert _page_properties_to_yaml_frontmatter({}) == ""

    def test_local_embed_index_maps_uuids(self):
        """_build_local_embed_index maps a flat node list by uuid."""
        flat = [
            LogseqNode(uuid="aaa", content="A", indent_level=0),
            LogseqNode(uuid="bbb", content="B", indent_level=0),
        ]
        index = _build_local_embed_index(flat)
        assert "aaa" in index
        assert "bbb" in index
        assert index["aaa"].content == "A"

    def test_visitor_constructs_with_minimal_params(self, sample_ast):
        visitor = ObsidianForgeVisitor(
            page_title="TestPage",
            suffix_map={},
            needs_suffix=set(),
            local_index={},
            embed_resolver=None,
            header="---\n---\n\n",
        )
        sample_ast[0].accept(visitor)
        output = visitor.get_markdown()
        assert "- Radice" in output
        assert output.startswith("---\n")

    def test_visitor_appends_trailing_block_anchor(self):
        """A node needing a suffix gets ^anchor appended to its line."""
        node = LogseqNode(
            uuid="target-uuid-12345678",
            content="Target block",
            clean_text="Target block",
            indent_level=0,
        )
        suffix_map = {"target-uuid-12345678": "myanchor"}
        visitor = ObsidianForgeVisitor(
            page_title="P",
            suffix_map=suffix_map,
            needs_suffix={"target-uuid-12345678"},
            local_index={},
            embed_resolver=None,
            header="",
        )
        node.accept(visitor)
        output = visitor.get_markdown()
        assert "Target block ^myanchor" in output

    def test_visitor_node_without_suffix_no_anchor(self):
        """A node NOT in needs_suffix gets no ^anchor."""
        node = LogseqNode(
            uuid="plain-node",
            content="Plain block",
            clean_text="Plain block",
            indent_level=0,
        )
        visitor = ObsidianForgeVisitor(
            page_title="P",
            suffix_map={},
            needs_suffix=set(),
            local_index={},
            embed_resolver=None,
            header="",
        )
        node.accept(visitor)
        output = visitor.get_markdown()
        assert output.strip() == "- Plain block"

    def test_uuid_to_anchor_with_mock_resolver(self):
        """A mock embed_resolver transforms ((uuid)) → [[Other#^anchor]]."""
        block_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        node = LogseqNode(
            uuid="ref-node",
            content=f"Ref (({block_id}))",
            clean_text=f"Ref (({block_id}))",
            indent_level=0,
            block_refs=[block_id],
        )

        def mock_resolver(uid: str) -> tuple[str, str] | None:
            if uid == block_id:
                return ("OtherPage", "other-anchor")
            return None

        visitor = ObsidianForgeVisitor(
            page_title="CurrentPage",
            suffix_map={},
            needs_suffix=set(),
            local_index={},
            embed_resolver=mock_resolver,
            header="",
        )
        node.accept(visitor)
        output = visitor.get_markdown()
        assert "[[OtherPage#^other-anchor]]" in output
        assert "((" not in output

    def test_visitor_preserves_wikilinks(self):
        """Wikilinks [[Page]] pass through unchanged."""
        node = LogseqNode(
            uuid="wiki-node",
            content="See [[Target Page]]",
            clean_text="See [[Target Page]]",
            indent_level=0,
        )
        visitor = ObsidianForgeVisitor(
            page_title="P",
            suffix_map={},
            needs_suffix=set(),
            local_index={},
            embed_resolver=None,
            header="",
        )
        node.accept(visitor)
        output = visitor.get_markdown()
        assert "[[Target Page]]" in output

    def test_visitor_strips_inline_id_property(self):
        """Inline id:: UUID is stripped from output."""
        node = LogseqNode(
            uuid="with-id",
            content="Text id:: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee more",
            clean_text="Text id:: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee more",
            indent_level=0,
        )
        visitor = ObsidianForgeVisitor(
            page_title="P",
            suffix_map={},
            needs_suffix=set(),
            local_index={},
            embed_resolver=None,
            header="",
        )
        node.accept(visitor)
        output = visitor.get_markdown()
        assert "id::" not in output


# ── direct MarkdownForgeVisitor tests (issue #46) ────────────────────────


class TestMarkdownForgeVisitorDirect:
    """Unit tests for MarkdownForgeVisitor (property filtering, id stripping)."""

    def test_basic_markdown_output(self):
        node = LogseqNode(uuid="n1", content="Hello", clean_text="Hello", indent_level=0)
        visitor = MarkdownForgeVisitor()
        node.accept(visitor)
        assert visitor.get_markdown() == "- Hello"

    def test_filters_id_property(self):
        node = LogseqNode(
            uuid="n2", content="Block", clean_text="Block", indent_level=0,
            properties={"id": "abc-123", "status": "WIP"},
            properties_order=["id", "status"],
        )
        visitor = MarkdownForgeVisitor()
        node.accept(visitor)
        output = visitor.get_markdown()
        assert "id" not in output
        assert "[:status WIP]" in output

    def test_nested_indentation(self, sample_ast):
        visitor = MarkdownForgeVisitor()
        for node in sample_ast:
            node.accept(visitor)
        output = visitor.get_markdown()
        assert "- Radice" in output
        assert "  - Figlio" in output

    def test_only_id_property_produces_no_annotations(self):
        node = LogseqNode(
            uuid="n3", content="X", clean_text="X", indent_level=0,
            properties={"id": "only-id"},
            properties_order=["id"],
        )
        visitor = MarkdownForgeVisitor()
        node.accept(visitor)
        assert visitor.get_markdown() == "- X"

    def test_multiline_clean_text_flattened(self):
        node = LogseqNode(
            uuid="n4", content="A\nB\nC", clean_text="A\nB\nC", indent_level=0,
        )
        visitor = MarkdownForgeVisitor()
        node.accept(visitor)
        assert "\n" not in visitor.get_markdown().split("- ", 1)[1]


# ── direct JSONForgeVisitor nested stack tests (issue #52) ──────────────


class TestJSONForgeVisitorNestedStack:
    """Tests for JSONForgeVisitor nested hierarchy preservation."""

    def test_single_root_node(self):
        root = LogseqNode(uuid="r", content="Root", indent_level=0)
        visitor = JSONForgeVisitor()
        root.accept(visitor)
        data = visitor.get_data()
        assert len(data) == 1
        assert data[0]["uuid"] == "r"

    def test_nested_children_stack(self):
        child = LogseqNode(uuid="c", content="Child", indent_level=1, parent_id="p")
        parent = LogseqNode(uuid="p", content="Parent", indent_level=0, children=[child])
        visitor = JSONForgeVisitor()
        parent.accept(visitor)
        data = visitor.get_data()
        assert len(data[0]["children"]) == 1
        assert data[0]["children"][0]["uuid"] == "c"

    def test_deeply_nested_stack(self):
        leaf = LogseqNode(uuid="l", content="Leaf", indent_level=2, parent_id="m")
        mid = LogseqNode(uuid="m", content="Mid", indent_level=1, parent_id="r", children=[leaf])
        root = LogseqNode(uuid="r", content="Root", indent_level=0, children=[mid])
        visitor = JSONForgeVisitor()
        root.accept(visitor)
        data = visitor.get_data()
        assert data[0]["children"][0]["children"][0]["uuid"] == "l"

    def test_excludes_children_key_from_payload(self):
        node = LogseqNode(uuid="n", content="X", indent_level=0)
        visitor = JSONForgeVisitor()
        node.accept(visitor)
        data = visitor.get_data()
        assert "children" in data[0]
        assert data[0]["children"] == []


# ── YAML frontmatter quoting tests (issue #149) ─────────────────────────


class TestYamlFrontmatterQuoting:
    """Table-driven tests for YAML frontmatter key/value quoting."""

    @pytest.mark.parametrize(
        ("props", "expected_line"),
        [
            ({"title": "PlainTitle"}, "title: PlainTitle"),
            ({"status": "in_progress"}, "status: in_progress"),
            ({"count": 42}, "count: 42"),
            ({"ratio": 1.5}, "ratio: 1.5"),
            ({"done": True}, "done: true"),
            ({"done": False}, "done: false"),
            ({"empty_val": None}, "empty_val: null"),
        ],
    )
    def test_plain_scalars_remain_unquoted(self, props: dict[str, object], expected_line: str) -> None:
        header = _page_properties_to_yaml_frontmatter(props)
        assert header == f"---\n{expected_line}\n---\n\n"

    @pytest.mark.parametrize(
        ("value", "expected_rendered"),
        [
            ("a: b", '"a: b"'),
            ('say "hi"', '"say \\"hi\\""'),
            ("back\\slash", "back\\slash"),
            ('back\\"quote', '"back\\\\\\"quote"'),
            ("line1\nline2", "|\n  line1\n  line2"),
            ("true", '"true"'),
            (" leading", '" leading"'),
            ("trailing ", '"trailing "'),
            ("tag #one", '"tag #one"'),
            ("[a, b]", '"[a, b]"'),
        ],
    )
    def test_special_values_render_deterministically(self, value: str, expected_rendered: str) -> None:
        first = _page_properties_to_yaml_frontmatter({"note": value})
        second = _page_properties_to_yaml_frontmatter({"note": value})
        assert first == second
        assert first == f"---\nnote: {expected_rendered}\n---\n\n"

    @pytest.mark.parametrize(
        ("key", "expected_key"),
        [
            ("normal_key-1", "normal_key-1"),
            ("with space", '"with space"'),
            ("key:colon", '"key:colon"'),
            ("123numeric", '"123numeric"'),
            ("dotted.key", '"dotted.key"'),
            ("", '""'),
        ],
    )
    def test_yaml_sensitive_property_keys_quoted_when_required(self, key: str, expected_key: str) -> None:
        header = _page_properties_to_yaml_frontmatter({key: "val"})
        assert header == f"---\n{expected_key}: val\n---\n\n"

    def test_empty_properties_produce_no_frontmatter(self) -> None:
        assert _page_properties_to_yaml_frontmatter({}) == ""
