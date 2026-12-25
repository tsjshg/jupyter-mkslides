import copy
import json
import re
from pathlib import Path

from nbconvert.exporters.markdown import MarkdownExporter
from traitlets import Bool, Unicode, default

_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

_HTML_PRE = re.compile(r"<pre\b.*?</pre\s*>", re.DOTALL | re.IGNORECASE)


class _SlidesExporter(MarkdownExporter):
    """Behaviour shared by the slide exporters.

    The templates read ``resources["slides"]`` for the parts of the syntax
    that differ between slide systems.
    """

    html_output_small = Bool(
        True,
        help=(
            "Wrap each text/html output (e.g. pandas/polars DataFrame tables) "
            "in a single <small> element so it fits on a slide. Any <small> "
            "tags already inside the output are removed to avoid shrinking "
            "the content twice."
        ),
    ).tag(config=True)

    def _slide_syntax(self):
        """Return the target-specific entries of ``resources["slides"]``."""
        return {}

    def _escape_note(self, text):
        """Make the text of a notes cell safe inside the target's notes syntax."""
        return text

    def _html_block(self, html):
        """Keep an HTML output in one piece when the slides are rendered.

        A blank line ends a Markdown HTML block, and what follows is parsed
        as Markdown again (the indented rules of a <style> element turn into
        a code block, for example). Blank lines are therefore dropped, except
        inside <pre>, where they are content and are kept as character
        references.
        """
        html = _HTML_PRE.sub(lambda m: re.sub(r"\n[ \t]*(?=\n)", "&#10;", m.group(0)), html)
        return "\n".join(line for line in html.splitlines() if line.strip())

    def default_filters(self):
        yield from super().default_filters()
        yield ("slide_note", self._escape_note)
        yield ("html_block", self._html_block)

    def from_notebook_node(self, nb, resources=None, **kw):
        resources = resources or {}
        resources["slides"] = {
            "html_output_small": self.html_output_small,
            **self._slide_syntax(),
        }
        return super().from_notebook_node(nb, resources=resources, **kw)

    @default("extra_template_basedirs")
    def _extra_template_basedirs_default(self):
        return [str(_TEMPLATES_DIR)]


class MkSlidesExporter(_SlidesExporter):
    """Exports notebooks to mkslides-compatible Markdown.

    Cell slideshow metadata (``cell.metadata.slideshow.slide_type``) controls
    the slide separators inserted into the output:

    - ``slide`` / no metadata / ``-``: the cell starts a new slide (``---``)
    - ``subslide``: a new slide (``---``), or a vertical slide (``-v-``)
      when ``subslide_as_vertical`` is enabled
    - ``fragment``: the cell is appended to the current slide
    - ``notes``: the cell becomes speaker notes (``Note:``) of the current slide
    - ``skip``: the cell is omitted entirely

    Image outputs are extracted to separate files by the standard
    ``ExtractOutputPreprocessor`` inherited from ``MarkdownExporter``.
    HTML outputs (e.g. DataFrame tables) are wrapped in ``<small>`` so
    they fit on a slide; disable with ``html_output_small=False``.
    """

    export_from_notebook = "MkSlides"

    subslide_as_vertical = Bool(
        False,
        help=(
            "Emit the '-v-' vertical slide separator for subslide cells "
            "instead of starting a new horizontal slide. mkslides only "
            "recognizes '-v-' when 'separator_vertical' is configured in "
            "mkslides.yml, so this is off by default."
        ),
    ).tag(config=True)

    def _slide_syntax(self):
        return {"subslide_separator": "-v-" if self.subslide_as_vertical else "---"}

    @default("template_name")
    def _template_name_default(self):
        return "mkslides"


# Marp Core's default HTML allowlist (v4.4.0). Marp shows any other tag as
# literal text, so outputs that depend on one are not usable as HTML.
_MARP_ALLOWED_HTML = frozenset(
    """
    a abbr address article aside audio b bdi bdo big blockquote br caption
    center cite code col colgroup dd del details div dl dt em figcaption figure
    h1 h2 h3 h4 h5 h6 hr i img ins kbd li mark nav ol p picture pre q rp rt ruby
    s section small source span strike strong sub summary sup table tbody td
    tfoot th thead time tr u ul video wbr
    """.split()
)
_HTML_TAG = re.compile(r"</?([A-Za-z][A-Za-z0-9-]*)")
_HTML_STYLE = re.compile(r"<style\b.*?</style\s*>", re.DOTALL | re.IGNORECASE)

# A line that YAML could read as a mapping entry ("key: value"), or the start
# of a flow mapping. Marp applies an HTML comment that parses as a mapping of
# its directives (class, header, paginate, ...) instead of keeping it as a note.
_YAML_KEY_LINE = re.compile(
    r"^([ \t]*)(?=[\"']?[\w.-]+[\"']?[ \t]*:(?:[ \t]|$)|\{)", re.MULTILINE
)
_ZERO_WIDTH_SPACE = "\u200b"


class MarpExporter(_SlidesExporter):
    """Exports notebooks to Markdown for Marp (https://marp.app).

    Slide types are handled as in ``MkSlidesExporter``, except that:

    - ``subslide`` always starts a regular slide: Marp has no vertical slides
    - ``notes`` cells become HTML comments, Marp's presenter notes syntax
    - the output starts with front matter containing ``marp: true``

    HTML outputs are reduced to what Marp renders by default: ``<style>``
    elements are removed, and outputs that use an element outside Marp's
    allowlist (scripts, SVG, ...) fall back to the output's next
    representation (image, text, ...).
    """

    export_from_notebook = "Marp"

    theme = Unicode("", help="Marp theme name, e.g. 'gaia' or 'uncover'.").tag(config=True)

    size = Unicode("", help="Slide size preset of the theme, e.g. '4:3'.").tag(config=True)

    paginate = Bool(False, help="Show page numbers.").tag(config=True)

    font_size = Unicode(
        "",
        help=(
            "Base font size of all slides as a CSS length, e.g. '22px'. Marp "
            "does not shrink content that is too tall for a slide, so lower "
            "this when cells overflow."
        ),
    ).tag(config=True)

    def _slide_syntax(self):
        return {
            "notes_open": "<!--",
            "notes_close": "-->",
            "front_matter": self._front_matter(),
        }

    def _front_matter(self):
        # A JSON string is also a valid YAML string, so it is safe for any value.
        lines = ["marp: true"]
        if self.theme:
            lines.append(f"theme: {json.dumps(self.theme)}")
        if self.size:
            lines.append(f"size: {json.dumps(self.size)}")
        if self.paginate:
            lines.append("paginate: true")
        if self.font_size:
            style = f"section {{ font-size: {self.font_size}; }}"
            lines.append(f"style: {json.dumps(style)}")
        return "\n".join(lines)

    def from_notebook_node(self, nb, resources=None, **kw):
        nb = copy.deepcopy(nb)
        for index, cell in enumerate(nb.cells):
            for output in cell.get("outputs", []):
                if "text/html" in output.get("data", {}):
                    self._adapt_html(output.data, index)
            if "outputs" in cell:
                # An output whose only representation was rejected has nothing
                # left to show.
                cell.outputs = [o for o in cell.outputs if o.get("data", True)]
        return super().from_notebook_node(nb, resources=resources, **kw)

    def _escape_note(self, text):
        # An invisible character in front of each key keeps Marp from finding
        # a directive, so the comment stays a presenter note.
        text = _YAML_KEY_LINE.sub(lambda m: m.group(1) + _ZERO_WIDTH_SPACE, text)
        return text.replace("-->", "-- >")

    def _adapt_html(self, data, cell_index):
        html = _HTML_STYLE.sub("", data["text/html"])
        rejected = sorted({tag.lower() for tag in _HTML_TAG.findall(html)} - _MARP_ALLOWED_HTML)
        if rejected:
            del data["text/html"]
            self.log.warning(
                "Cell %d: Marp cannot render this HTML output (it uses %s); "
                "using another representation if there is one.",
                cell_index,
                ", ".join(f"<{tag}>" for tag in rejected),
            )
            return
        data["text/html"] = html

    @default("template_name")
    def _template_name_default(self):
        return "marp"

    @default("extra_template_paths")
    def _extra_template_paths_default(self):
        # Lets the marp template extend 'mkslides/index.md.j2'.
        return [str(_TEMPLATES_DIR)]
