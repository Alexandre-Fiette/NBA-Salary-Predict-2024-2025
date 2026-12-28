from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / 'app_nba.py'


@pytest.fixture(scope='module')
def app():
    return AppTest.from_file(str(APP), default_timeout=60).run()


def test_app_demarre_sans_exception(app):
    assert not app.exception


def test_aucun_texte_parasite(app):
    assert not any('python.exe' in m.value for m in app.markdown)


def test_jokic_dans_oracle(app):
    assert 'Nikola Jokic' in app.selectbox[1].options


def test_tops_sans_doublon(app):
    names = [m.value for m in app.markdown if m.value.startswith('**') and m.value.endswith(')')]
    assert len(names) == 10 and len(set(names)) == 10
