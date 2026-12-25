import base64
import copy
import logging
import re
import subprocess
import sys
from pathlib import Path

import nbformat
import pytest
from nbconvert.exporters import get_exporter
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output

import jupyter_mkslides
from jupyter_mkslides import MarpExporter, MkSlidesExporter

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"

# A 1x1 transparent PNG.
PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA"
    "60e6kgAAAABJRU5ErkJggg=="
)

PANDAS_HTML = """<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }
</style>
<table border="1" class="dataframe">
  <thead><tr style="text-align: right;"><th></th><th>a</th></tr></thead>
  <tbody><tr><th>0</th><td>1</td></tr></tbody>
</table>
</div>"""


def md(source, slide_type=None):
    cell = new_markdown_cell(source)
    if slide_type:
        cell.metadata["slideshow"] = {"slide_type": slide_type}
    return cell


def code(source, data=None, slide_type=None):
    outputs = [new_output("execute_result", data=data, execution_count=1)] if data else []
    cell = new_code_cell(source, outputs=outputs, execution_count=1)
    if slide_type:
        cell.metadata["slideshow"] = {"slide_type": slide_type}
    return cell


def convert(cells, exporter=MkSlidesExporter, **options):
    """Return (markdown, resources) for a notebook made of the given cells."""
    nb = new_notebook(cells=cells, metadata={"language_info": {"name": "python"}})
    resources = {"unique_key": "nb", "output_files_dir": "nb_files"}
    return exporter(**options).from_notebook_node(nb, resources=resources)


def html_output(html, exporter=MkSlidesExporter, **options):
    data = {"text/html": html, "text/plain": "PLAIN TEXT"}
    return convert([code("x", data)], exporter, **options)[0]


def squash(text):
    """Collapse runs of blank lines, which do not matter in Markdown."""
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def slides(body):
    """Split converted Markdown into slides, dropping any front matter."""
    body = re.sub(r"\A---\n.*?\n---\n", "", body, flags=re.DOTALL)
    return [squash(part) for part in re.split(r"^---$", body, flags=re.MULTILINE)]


BOTH = pytest.mark.parametrize("exporter", [MkSlidesExporter, MarpExporter])


# --- Packaging ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "cls"), [("mkslides", MkSlidesExporter), ("marp", MarpExporter)]
)
def test_exporters_are_registered_with_nbconvert(name, cls):
    assert get_exporter(name) is cls


def test_version_matches_pyproject():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    version = re.search(r'^version = "(.+)"$', pyproject, re.MULTILINE).group(1)
    assert jupyter_mkslides.__version__ == version


# --- Slide types (shared by both exporters) ----------------------------------


@BOTH
def test_each_cell_starts_a_slide_by_default(exporter):
    body, _ = convert([md("# One"), md("# Two", "slide"), md("# Three", "-")], exporter)
    assert slides(body) == ["# One", "# Two", "# Three"]


@BOTH
def test_no_separator_before_the_first_slide(exporter):
    body, _ = convert([md("# One")], exporter)
    assert slides(body) == ["# One"]


@BOTH
def test_fragment_is_appended_to_the_current_slide(exporter):
    body, _ = convert([md("# One"), md("more", "fragment"), md("# Two")], exporter)
    assert slides(body) == ["# One\n\nmore", "# Two"]


@BOTH
def test_skip_cell_is_omitted(exporter):
    body, _ = convert([md("# One"), md("HIDDEN", "skip"), md("# Two")], exporter)
    assert "HIDDEN" not in body
    assert slides(body) == ["# One", "# Two"]


@BOTH
def test_skipped_first_cell_does_not_leave_an_empty_slide(exporter):
    body, _ = convert([md("HIDDEN", "skip"), md("# One")], exporter)
    assert slides(body) == ["# One"]


@BOTH
def test_subslide_starts_a_slide_by_default(exporter):
    body, _ = convert([md("# One"), md("# Sub", "subslide")], exporter)
    assert slides(body) == ["# One", "# Sub"]
    assert "-v-" not in body


@BOTH
def test_notes_before_the_first_slide_are_dropped(exporter):
    body, _ = convert([md("ORPHAN", "notes"), md("# One")], exporter)
    assert "ORPHAN" not in body
    assert slides(body) == ["# One"]


@BOTH
def test_code_cell_keeps_source_and_stream_output(exporter):
    cell = new_code_cell(
        "print('hi')", outputs=[new_output("stream", name="stdout", text="hi\n")]
    )
    body, _ = convert([cell], exporter)
    assert "```python\nprint('hi')\n```" in body
    assert "    hi" in body


@BOTH
def test_image_output_is_extracted_to_a_file(exporter):
    data = {"image/png": PNG, "text/plain": "<Figure>"}
    body, resources = convert([code("plot()", data)], exporter)
    assert "![png](nb_files/nb_0_0.png)" in body
    assert resources["outputs"]["nb_files/nb_0_0.png"] == base64.b64decode(PNG)
    assert "<Figure>" not in body


# --- HTML outputs (shared by both exporters) ---------------------------------


@BOTH
def test_html_output_is_wrapped_in_small(exporter):
    body = html_output("<table><tr><td>1</td></tr></table>", exporter)
    assert "<small>\n<table><tr><td>1</td></tr></table>\n</small>" in body
    assert "PLAIN TEXT" not in body


@BOTH
def test_existing_small_tags_are_removed(exporter):
    body = html_output("<div><small>shape: (2, 1)</small><table></table></div>", exporter)
    assert body.count("<small>") == 1
    assert body.count("</small>") == 1
    assert "shape: (2, 1)<table>" in body


@BOTH
def test_html_output_small_can_be_disabled(exporter):
    html = "<div><small>shape: (2, 1)</small><table></table></div>"
    body = html_output(html, exporter, html_output_small=False)
    assert html in body
    assert "<small>\n" not in body


@BOTH
@pytest.mark.parametrize("small", [True, False])
def test_html_output_has_no_blank_lines(exporter, small):
    # A blank line would end the Markdown HTML block in the middle of the output.
    body = html_output("<div>\n\n<p>a</p>\n   \n<p>b</p>\n</div>", exporter, html_output_small=small)
    assert "<div>\n<p>a</p>\n<p>b</p>\n</div>" in body


@BOTH
def test_blank_lines_inside_pre_are_kept_as_character_references(exporter):
    body = html_output("<div>\n\n<pre>line1\n\nline3\n\n\nline6</pre>\n\n</div>", exporter)
    assert "<div>\n<pre>line1&#10;\nline3&#10;&#10;\nline6</pre>\n</div>" in body


def test_mkslides_keeps_style_element_in_one_block():
    body = html_output(PANDAS_HTML)
    style = body[body.index("<style") : body.index("</style>")]
    assert "\n\n" not in style
    assert "vertical-align: middle;" in style
    assert "vertical-align: top;" in style


def test_mkslides_keeps_html_that_marp_rejects():
    html = '<div><script>draw()</script><progress value="1" max="2"></progress></div>'
    assert html in html_output(html)


# --- mkslides ----------------------------------------------------------------


def test_mkslides_has_no_front_matter():
    body, _ = convert([md("# One")])
    assert body.lstrip().startswith("# One")


def test_mkslides_notes():
    body, _ = convert([md("# One"), md("Remember --> this", "notes"), md("# Two")])
    first, second = slides(body)
    assert first == "# One\n\nNote:\n\nRemember --> this"
    assert second == "# Two"


def test_mkslides_subslide_as_vertical():
    cells = [md("# One"), md("# Sub", "subslide"), md("# Two")]
    body, _ = convert(cells, subslide_as_vertical=True)
    assert squash(body) == "# One\n\n-v-\n\n# Sub\n\n---\n\n# Two"


def test_mkslides_first_subslide_has_no_separator():
    body, _ = convert([md("# Sub", "subslide")], subslide_as_vertical=True)
    assert squash(body) == "# Sub"


# --- Marp --------------------------------------------------------------------


def test_marp_front_matter_default():
    body, _ = convert([md("# One")], MarpExporter)
    assert squash(body) == "---\nmarp: true\n---\n\n# One"


def test_marp_front_matter_options():
    body, _ = convert(
        [md("# One")], MarpExporter, theme="gaia", size="4:3", paginate=True, font_size="22px"
    )
    front_matter = body.split("---\n")[1].splitlines()
    assert front_matter == [
        "marp: true",
        'theme: "gaia"',
        'size: "4:3"',
        "paginate: true",
        'style: "section { font-size: 22px; }"',
    ]


def test_marp_has_no_vertical_slides():
    assert not hasattr(MarpExporter(), "subslide_as_vertical")


def test_marp_notes_are_html_comments():
    body, _ = convert([md("# One"), md("Remember this", "notes"), md("# Two")], MarpExporter)
    first, second = slides(body)
    assert first == "# One\n\n<!--\n\nRemember this\n\n-->"
    assert second == "# Two"


def test_marp_notes_cannot_close_the_comment():
    body, _ = convert([md("# One"), md("a --> b", "notes")], MarpExporter)
    assert "a -- > b" in body
    assert body.count("-->") == 1


@pytest.mark.parametrize(
    "note",
    [
        "class: lead",
        "header: Explain this part",
        "_class: invert\npaginate: true",
        "  indented: key",
        '"quoted": key',
        "{class: lead}",
        "Remember\nheader: Explain this part",
        "trailing:",
    ],
)
def test_marp_notes_are_not_read_as_directives(note):
    # Marp applies a comment that parses as a YAML mapping of directives
    # instead of keeping it as a presenter note.
    body, _ = convert([md("# One"), md(note, "notes")], MarpExporter)
    comment = body[body.index("<!--\n") + 5 : body.index("\n-->")]
    assert comment.replace("\u200b", "").strip("\n") == note
    for line in comment.splitlines():
        assert not re.match(r"""\s*(["']?[\w.-]+["']?\s*:(\s|$)|\{)""", line), line


@pytest.mark.parametrize("note", ["Plain text", "See https://example.com", "12:30 start", "a:b"])
def test_marp_ordinary_notes_are_unchanged(note):
    body, _ = convert([md("# One"), md(note, "notes")], MarpExporter)
    assert f"<!--\n\n{note}\n\n-->" in body


def test_marp_removes_style_elements():
    body = html_output(PANDAS_HTML, MarpExporter)
    assert "<style" not in body
    assert "vertical-align" not in body
    assert '<table border="1" class="dataframe">' in body


@pytest.mark.parametrize(
    ("html", "tags"),
    [
        ("<div><script>draw()</script></div>", "<script>"),
        ('<progress value="1" max="2"></progress>', "<progress>"),
        ("<svg><circle r='1'/></svg>", "<circle>, <svg>"),
        ("<DIV><IFRAME src='x'></IFRAME></DIV>", "<iframe>"),
    ],
)
def test_marp_falls_back_when_html_is_not_renderable(html, tags, caplog):
    data = {"text/html": html, "image/png": PNG, "text/plain": "PLAIN TEXT"}
    with caplog.at_level(logging.WARNING):
        body, _ = convert([md("# One"), code("x", data)], MarpExporter)
    assert "![png](nb_files/nb_1_0.png)" in body
    assert html not in body
    assert "<small>" not in body
    (record,) = [r for r in caplog.records if "Marp cannot render" in r.getMessage()]
    assert record.getMessage().startswith(f"Cell 1: Marp cannot render this HTML output (it uses {tags})")


def test_marp_falls_back_to_text_without_an_image():
    body = html_output("<script>draw()</script>", MarpExporter)
    assert "    PLAIN TEXT" in body
    assert "draw()" not in body


def test_marp_omits_html_output_with_no_other_representation(recwarn):
    cell = code("x", {"text/html": "<script>draw()</script>"})
    cell.outputs.append(new_output("stream", name="stdout", text="KEPT\n"))
    body, _ = convert([cell, md("# Two")], MarpExporter)
    assert not [w for w in recwarn if "not able to be represented" in str(w.message)]
    assert "draw()" not in body
    assert slides(body) == ["```python\nx\n```\n\n    KEPT", "# Two"]


def test_marp_keeps_allowed_html_without_warning(caplog):
    html = '<video src="a.mp4" controls></video><img src="a.png" width="10">'
    with caplog.at_level(logging.WARNING):
        body = html_output(html, MarpExporter)
    assert html in body
    assert not [r for r in caplog.records if "Marp cannot render" in r.getMessage()]


def test_marp_ignores_escaped_tags_in_text(caplog):
    html = "<p>Use &lt;script&gt; with care, and 1 < 2</p>"
    with caplog.at_level(logging.WARNING):
        body = html_output(html, MarpExporter)
    assert html in body
    assert not [r for r in caplog.records if "Marp cannot render" in r.getMessage()]


def test_marp_does_not_modify_the_notebook():
    data = {"text/html": "<script>draw()</script>" + PANDAS_HTML, "text/plain": "PLAIN TEXT"}
    nb = new_notebook(cells=[code("x", data)])
    before = copy.deepcopy(nb)
    MarpExporter().from_notebook_node(nb)
    assert nb == before


# --- Bundled examples --------------------------------------------------------


@pytest.mark.parametrize(
    ("expected", "args"),
    [
        ("presentation.md", ["--to", "mkslides"]),
        (
            "presentation_v.md",
            ["--to", "mkslides", "--MkSlidesExporter.subslide_as_vertical=True", "--output", "presentation_v"],
        ),
        ("marp/presentation.md", ["--to", "marp"]),
    ],
)
def test_bundled_examples_are_up_to_date(expected, args, tmp_path):
    """The command line reproduces the converted examples kept in the repository."""
    subprocess.run(
        [sys.executable, "-m", "nbconvert", *args, "--output-dir", str(tmp_path), "presentation.ipynb"],
        cwd=EXAMPLES,
        check=True,
        capture_output=True,
    )
    name = Path(expected).name
    assert (tmp_path / name).read_text(encoding="utf-8") == (EXAMPLES / expected).read_text(
        encoding="utf-8"
    )
    files_dir = Path(expected).with_suffix("").name + "_files"
    generated = sorted(p.name for p in (tmp_path / files_dir).iterdir())
    bundled = sorted(p.name for p in (EXAMPLES / expected).parent.joinpath(files_dir).iterdir())
    assert generated == bundled
    for image in generated:
        assert (tmp_path / files_dir / image).read_bytes() == (
            (EXAMPLES / expected).parent / files_dir / image
        ).read_bytes()


def test_example_notebook_is_valid():
    nb = nbformat.read(EXAMPLES / "presentation.ipynb", as_version=4)
    nbformat.validate(nb)
