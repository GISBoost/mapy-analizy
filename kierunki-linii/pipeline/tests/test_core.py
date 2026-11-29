"""python pipeline/tests/test_core.py — small checks of rose_core logic not covered by the golden gate."""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rose_core as rc  # noqa: E402

assert sorted(["10A", "2", "11", "8", "N1", "10"], key=rc.natural_key) == ["2", "8", "10", "10A", "11", "N1"]
# bin 0 spans 355..5, bin 17 is 165..175
assert rc.bin18(np.array([0.0, 4.9, 5.0, 174.9, 175.0, 179.9])).tolist() == [0, 0, 1, 17, 0, 0]

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("stop_times.txt", "trip_id,arrival_time,departure_time,stop_sequence\n"
               "a,24:10:00,24:10:00,2\na,23:59:00,23:59:00,1\nb,,05:01:00,0\nc,25:00:00,,3\n")
with zipfile.ZipFile(buf) as z:
    h = rc.first_departure_hours(z, {"a", "b", "c"})
assert h.to_dict() == {"a": 23, "b": 5, "c": 1}, h.to_dict()

# a dropped piece points at the kept piece that covered it
p = np.array([[0, 0, 0, 10], [0, 1, 0, 10], [100, 0, 90, 10]], float)
keep, cover = rc.dedupe_cover(p)
assert keep == [0, 2] and cover.tolist() == [0, 0, 2]
print("ok")
