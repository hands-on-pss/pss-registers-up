# Sphinx configuration for "PSS Fundamentals, from the Registers Up".
# Build: make -C docs html   (warnings are errors: SPHINXOPTS="-W --keep-going")
import os
import sys

sys.path.insert(0, os.path.abspath("_ext"))

project = "PSS Fundamentals, from the Registers Up"
author = "Matthew Ballance"
copyright = "2026, Matthew Ballance"
# Version of the lab material (RELEASING.md). Main carries the next
# release as .devN; the release commit sets the plain version.
release = "1.0.0.dev0"
version = "1.0"

extensions = [
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinxcontrib.mermaid",
    "sphinx.ext.graphviz",
    "sphinx.ext.extlinks",
    "sphinx_pss",
    "sphinx_systemverilog",
]

# notes/ and the bench design doc are working notes, not reader docs.
# labs/_orig/ holds the pre-site lab pages until each is reworked into
# labs/NN-name/hands-on.md.
exclude_patterns = [
    "_build",
    "notes",
    "rtl-uvm-tb-design.md",
    "labs/_orig",
    "labs/README.md",
    "Thumbs.db",
    ".DS_Store",
]

source_suffix = {".md": "markdown", ".rst": "restructuredtext"}
root_doc = "index"

myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "attrs_inline",
    "attrs_block",
    "substitution",
]
myst_heading_anchors = 3
# Mermaid blocks written as ```mermaid fences render as diagrams.
myst_fence_as_directive = ["mermaid"]

# {src}`labs/05-actions/pss/dma.pss` renders a repo path as code. Point the
# URL at the forge once the repo is published.
extlinks = {}


def setup(app):
    from docutils import nodes
    from sphinx.util.docutils import SphinxRole

    class SrcRole(SphinxRole):
        """A repo-relative source path, shown as code."""

        def run(self):
            node = nodes.literal(self.rawtext, self.text, classes=["src-path"])
            return [node], []

    app.add_role("src", SrcRole())
    app.add_css_file("custom.css")


pygments_style = "friendly"
pygments_dark_style = "monokai"

html_theme = "furo"
html_title = f"PSS from the Registers Up {release}"
html_static_path = ["_static"]
html_theme_options = {
    "navigation_with_keys": True,
}

graphviz_output_format = "svg"
graphviz_dot_args = [
    "-Gfontname=Helvetica",
    "-Nfontname=Helvetica",
    "-Efontname=Helvetica",
    "-Nfontsize=11",
]

mermaid_version = "11.4.1"

copybutton_prompt_text = r"^\$ "
copybutton_prompt_is_regexp = True
copybutton_only_copy_prompt_lines = False
