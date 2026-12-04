"""Reject missing mandatory test coverage, not just failures."""
import sys
import xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot()
cases=list(root.iter("testcase"))
assert cases,"empty test evidence"
skips=[c.attrib.get("name") for c in cases if c.find("skipped") is not None]
assert not skips,f"mandatory tests skipped: {skips}"
print(f"Mandatory test cases: {len(cases)}; skipped: 0")
