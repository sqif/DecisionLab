from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_app_shows_title():
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    assert app.title[0].value == "DECISIONLAB"
