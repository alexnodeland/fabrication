"""The freecad-build template's helpers that need no FreeCAD, lifted out of templates/build.py and run on their own.

    python3 -I -m unittest discover -s tests

FreeCAD isn't in CI, so the template as a whole runs only on a machine that has it; pin_step is plain Python, and
here it runs against a STEP header written as FreeCAD 1.1.4 writes one.
"""

import ast
import re
import tempfile
import unittest
from pathlib import Path

TEMPLATE = (Path(__file__).resolve().parent.parent / "plugins" / "fabrication" / "skills" / "freecad-build"
            / "templates" / "build.py")

STEP = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('FreeCAD Model'),'2;1');
FILE_NAME('Open CASCADE Shape Model','2026-12-02T18:20:31',('FreeCAD'),(
    'FreeCAD'),'Open CASCADE STEP processor 7.8','FreeCAD','Unknown');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));
ENDSEC;
DATA;
#1 = PRODUCT('holder','2026-12-02T18:20:31','',(#2));
ENDSEC;
END-ISO-10303-21;
"""


def helpers(*names):
    """The template's top-level functions and constants of these names, compiled on their own."""
    tree = ast.parse(TEMPLATE.read_text())
    keep = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in names)
            or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets))]
    found = {n.name if isinstance(n, ast.FunctionDef) else n.targets[0].id for n in keep}
    assert found == set(names), f"the template lacks {set(names) - found}"
    namespace = {"re": re}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(TEMPLATE), "exec"), namespace)
    return namespace


class PinStep(unittest.TestCase):
    def setUp(self):
        self.h = helpers("STEP_STAMP", "pin_step")
        self.path = Path(tempfile.mkdtemp()) / "part.step"

    def pin(self, text):
        self.path.write_text(text)
        self.h["pin_step"](str(self.path))
        return self.path.read_text()

    def test_pins_the_export_time_and_nothing_else(self):
        out = self.pin(STEP)
        self.assertIn("FILE_NAME('Open CASCADE Shape Model','2000-01-01T00:00:00',('FreeCAD'),(", out)
        self.assertIn("#1 = PRODUCT('holder','2026-12-02T18:20:31'", out)  # the data section is left alone
        self.assertEqual(out, STEP.replace("','2026-12-02T18:20:31',('FreeCAD')", "','2000-01-01T00:00:00',('FreeCAD')"))

    def test_two_exports_at_different_times_pin_to_the_same_bytes(self):
        first = self.pin(STEP)
        self.assertEqual(self.pin(STEP.replace("18:20:31',('Free", "09:05:00',('Free")), first)
        self.assertEqual(self.pin(first), first)

    def test_a_quote_in_the_file_name_and_spaces(self):
        out = self.pin(STEP.replace("FILE_NAME('Open CASCADE Shape Model','", "FILE_NAME ( 'it''s mine' , '"))
        self.assertIn("FILE_NAME ( 'it''s mine' , '2000-01-01T00:00:00',", out)

    def test_a_file_without_the_header_is_left_alone(self):
        text = "ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\nENDSEC;\n"
        self.assertEqual(self.pin(text), text)


if __name__ == "__main__":
    unittest.main()
