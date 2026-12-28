from pathlib import Path
import tempfile

from desk import school
from editions import open_visit

objects = {'1': {'title': 'Fir', 'room': 'A'},
           '2': {'title': 'Ash', 'room': 'B'}}

def test_lesson():
    with tempfile.TemporaryDirectory() as folder:
        kiosk = Path(folder) / 'tour.json'
        school(kiosk, objects, ['2'])
        cards, lookup = open_visit(kiosk)
        assert cards == [objects['2']]
        assert lookup['Fir'] == '1'
