"""Pin the timestamp in the header of every STEP file in the given folders, so a rebuild of the same shape
writes the same bytes and git shows only real changes. FreeCAD stamps the export time there.

    python3 scripts/pin_step.py bins/out trays/out
"""

import pathlib
import re
import sys

STAMP = "2000-01-01T00:00:00"
FILE_NAME = re.compile(r"(FILE_NAME\('[^']*',')(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(')")

for folder in sys.argv[1:]:
    for p in sorted(pathlib.Path(folder).glob("*.step")):
        head, sep, rest = p.read_text().partition("ENDSEC;")
        pinned = FILE_NAME.sub(lambda m: m.group(1) + STAMP + m.group(3), head, count=1)
        if pinned != head:
            p.write_text(pinned + sep + rest)
