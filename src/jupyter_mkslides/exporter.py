import os.path

from nbconvert.exporters.markdown import MarkdownExporter
from traitlets import Bool, default


class MkSlidesExporter(MarkdownExporter):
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

    def from_notebook_node(self, nb, resources=None, **kw):
        resources = resources or {}
        resources["mkslides"] = {"subslide_as_vertical": self.subslide_as_vertical}
        return super().from_notebook_node(nb, resources=resources, **kw)

    @default("template_name")
    def _template_name_default(self):
        return "mkslides"

    @default("extra_template_basedirs")
    def _extra_template_basedirs_default(self):
        return [os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")]
