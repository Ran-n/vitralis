#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/27 02:52:39.885276
Revised: 2026/12/27 03:35:19.801237

The language control: which languages it lists and how, what a pick does, the marks and names it gives, and the
flags it draws. Then the language Vitralis starts in on a system set to one it speaks.
"""

import pytest
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtTest import QTest

from vitralis.icons import FLAG_RATIOS, FLAG_SIZE, flag_icon
from vitralis.language_picker import IN_USE, FlagPicker, LanguagePicker
from vitralis.languages import LANGUAGES, first_known, system_language
from vitralis.translations import set_language

pytestmark = pytest.mark.ui
NAMES = [name for _, name in LANGUAGES]


@pytest.fixture(params=[FlagPicker, LanguagePicker])
def picker(qapp, icons, request):
    made = request.param("Galego")
    made.show()
    yield made
    made.close()
    made.deleteLater()


def test_the_list_shows_every_language_by_flag_and_its_own_name_with_the_one_in_use_marked(picker):
    rows = picker.menu_list.actions()
    assert [row.text().removesuffix(IN_USE) for row in rows] == NAMES
    assert [row.text() for row in rows if row.text().endswith(IN_USE)] == ["Galego" + IN_USE]
    assert not any(row.icon().isNull() for row in rows)


def test_a_click_opens_the_list_and_a_pick_closes_it_and_is_told_once(picker):
    picked = []
    picker.picked.connect(picked.append)
    QTest.mouseClick(picker, Qt.MouseButton.LeftButton)
    assert picker.menu_list.isVisible() and picker.menu_list.activeAction() is picker.rows["Galego"]
    QTest.mouseClick(
        picker.menu_list,
        Qt.MouseButton.LeftButton,
        pos=picker.menu_list.actionGeometry(picker.rows["Français"]).center(),
    )
    assert not picker.menu_list.isVisible() and picked == ["Français"] and picker.current == "Français"
    assert picker.rows["Français"].text().endswith(IN_USE) and not picker.rows["Galego"].text().endswith(IN_USE)
    picker.rows["Français"].trigger()  # already in use: nothing to change
    assert picked == ["Français"]


def test_the_keyboard_picks_too_and_escape_changes_nothing(picker):
    picker.setFocus()
    QTest.keyClick(picker, Qt.Key.Key_Space)
    assert picker.menu_list.isVisible()
    QTest.keyClick(picker.menu_list, Qt.Key.Key_Escape)
    assert not picker.menu_list.isVisible() and picker.current == "Galego"
    QTest.keyClick(picker, Qt.Key.Key_Space)
    QTest.keyClick(picker.menu_list, Qt.Key.Key_Down)
    QTest.keyClick(picker.menu_list, Qt.Key.Key_Return)
    assert picker.current == "Galego reintegrado"


def test_a_screen_reader_hears_the_word_for_language_and_the_one_in_use(picker):
    assert picker.accessibleName() == "Language: Galego" and picker.toolTip() == "Language"
    set_language("Deutsch")
    picker.retranslate()
    assert picker.accessibleName() == "Sprache: Galego"


def test_only_the_settings_control_names_the_language_and_keeps_its_width(qapp, icons):
    assert FlagPicker("Galego").text() == ""
    picker = LanguagePicker("中文")
    width = picker.width()
    for name in NAMES:
        picker.rows[name].trigger()
        assert picker.text().strip() == name and picker.width() == width


@pytest.mark.parametrize("code", [code for code, _ in LANGUAGES])
def test_every_flag_is_the_same_size_with_an_edge_and_sharp_at_every_scaling(qapp, icons, code):
    icon = flag_icon(code)
    assert sorted(size.width() for size in icon.availableSizes()) == [FLAG_SIZE[0] * ratio for ratio in FLAG_RATIOS]
    for ratio in FLAG_RATIOS:
        flag = icon.pixmap(QSize(*FLAG_SIZE), ratio).toImage()
        assert (flag.width(), flag.height()) == (FLAG_SIZE[0] * ratio, FLAG_SIZE[1] * ratio)


def test_a_white_flag_has_an_edge_and_the_right_picture(qapp, icons):
    japan = flag_icon("ja").pixmap(QSize(*FLAG_SIZE), 1).toImage()
    assert japan.pixelColor(0, 0).lightness() < 200 and japan.pixelColor(2, 2) == QColor("white")
    britain = flag_icon("en").pixmap(QSize(*FLAG_SIZE), 3).toImage()
    middle, field = britain.pixelColor(36, 24), britain.pixelColor(24, 6)
    assert middle.red() > 180 > 60 > middle.green() and field.blue() > 80 > field.red()  # blue: not England's
    galicia = flag_icon("gl").pixmap(QSize(*FLAG_SIZE), 3).toImage()
    assert galicia.pixelColor(36, 24).blue() > 180 > galicia.pixelColor(36, 24).red()
    assert galicia.pixelColor(8, 6).blue() > 180 > galicia.pixelColor(8, 6).red()  # from the top left corner
    assert galicia.pixelColor(60, 6) == QColor("white")


def test_a_missing_flag_is_logged(qapp, icons, caplog):
    assert flag_icon("xx").isNull() and "flag_xx.svg can't be loaded" in caplog.text


@pytest.mark.parametrize(
    ("tags", "name"),
    [
        (["gl-ES", "es-ES"], "Galego"),
        (["pt_BR"], "Português"),
        (["ru-RU", "zh-Hans-CN"], "中文"),
        (["EN"], "English"),
        (["ru-RU"], None),
        ([], None),
    ],
)
def test_the_systems_language_is_the_first_one_vitralis_speaks(tags, name):
    assert first_known(tags) == name


def test_asking_the_real_system_gives_a_language_or_none():
    assert system_language() in {*NAMES, None}
