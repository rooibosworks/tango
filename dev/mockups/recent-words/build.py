"""Builds demo.html: template.html with Tango's own styles, mascots, sample words and the Home picture inside, so it is one file."""
import base64
from pathlib import Path

here = Path(__file__).parent
static = here.parents[2] / "tangoapp" / "static"

# The mockup only shows light mode, so the dark colours never switch on.
def light_only(css):
    return css.replace("(prefers-color-scheme: dark)", "not all")

import sys
name = sys.argv[1] if len(sys.argv) > 1 else "demo"
page = (here / ("template.html" if name == "demo" else name + "-template.html")).read_text()
page = page.replace("/*TANGO_CSS*/", light_only((static / "tango.css").read_text()))
page = page.replace("/*COZY_CSS*/", light_only((static / "cozy.css").read_text()))
page = page.replace("/*MASCOT_JS*/", (static / "mascot.js").read_text())
page = page.replace("/*WORDS*/", (here / "words.json").read_text())
page = page.replace("HOME_PICTURE", "data:image/jpeg;base64," + base64.b64encode((here / "home-door.jpg").read_bytes()).decode())
(here / (name + ".html")).write_text(page)
