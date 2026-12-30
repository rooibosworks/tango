"""Builds demo.html: template.html with Tango's own styles and mascots put inside, so it is one file."""
import re
from pathlib import Path

here = Path(__file__).parent
static = here.parents[2] / "tangoapp" / "static"

# The mockup only shows light mode, so the dark colours never switch on.
def light_only(css):
    return css.replace("(prefers-color-scheme: dark)", "not all")

page = (here / "template.html").read_text()
page = page.replace("/*TANGO_CSS*/", light_only((static / "tango.css").read_text()))
page = page.replace("/*COZY_CSS*/", light_only((static / "cozy.css").read_text()))
page = page.replace("/*MASCOT_JS*/", (static / "mascot.js").read_text())
(here / "demo.html").write_text(page)
