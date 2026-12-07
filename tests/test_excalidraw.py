import json

import pytest

from wigglystuff import Excalidraw

SCENE = {
    "elements": [{"id": "a", "type": "rectangle"}],
    "appState": {"viewBackgroundColor": "#ffffff"},
    "files": {},
}


def test_basic_initialization():
    """Defaults: empty scene/image, 600px tall, 1s sync throttle."""
    widget = Excalidraw()
    assert widget.scene == {}
    assert widget.image_base64 == ""
    assert widget.get_pil() is None
    assert widget.theme == "light"
    assert widget.height == 600
    assert widget.sync_throttle_ms == 1000


def test_scene_and_helpers():
    """scene= preloads the canvas and the helper accessors agree."""
    widget = Excalidraw(scene=SCENE, height=400, sync_throttle_ms=500, theme="dark")
    assert widget.scene == SCENE
    assert widget.height == 400 and widget.sync_throttle_ms == 500
    assert widget.theme == "dark"
    assert widget.get_scene() == SCENE
    assert json.loads(widget.to_json()) == SCENE


def test_save_and_from_file_round_trip(tmp_path):
    """save() writes JSON that from_file() reads back into a new widget."""
    path = tmp_path / "diagram.excalidraw"
    Excalidraw(scene=SCENE).save(path)
    loaded = Excalidraw.from_file(path, height=300)
    assert loaded.scene == SCENE
    assert loaded.height == 300


def test_save_remembers_path(tmp_path):
    """save() remembers the path (from from_file or its own arg) and reuses it."""
    src = tmp_path / "a.excalidraw"
    Excalidraw(scene=SCENE).save(src)

    # Loaded widget knows where it came from; bare save() writes back there.
    loaded = Excalidraw.from_file(src)
    assert loaded.source_path == src
    loaded.scene = {**SCENE, "elements": []}
    assert loaded.save() == src.resolve()
    assert json.loads(src.read_text()) == {**SCENE, "elements": []}

    # Passing a path writes there and is remembered for later bare calls.
    other = tmp_path / "b.excalidraw"
    loaded.save(other)
    assert loaded.source_path == other
    assert loaded.save() == other.resolve()
    assert json.loads(other.read_text()) == {**SCENE, "elements": []}

    # No path and never loaded -> clear error.
    with pytest.raises(ValueError):
        Excalidraw(scene=SCENE).save()


def test_path_creates_missing_file(tmp_path):
    """path= creates an empty .excalidraw file when it doesn't exist yet."""
    path = tmp_path / "new.excalidraw"
    widget = Excalidraw(path=path)
    assert path.exists()
    assert json.loads(path.read_text())["elements"] == []
    assert widget.scene["elements"] == []
    assert widget.source_path == path
    widget.scene = SCENE
    assert widget.save() == path.resolve()
    assert json.loads(path.read_text()) == SCENE


def test_path_loads_existing_file(tmp_path):
    """path= loads an existing file instead of overwriting it."""
    path = tmp_path / "old.excalidraw"
    path.write_text(json.dumps(SCENE))
    assert Excalidraw(path=path).scene == SCENE
    assert json.loads(path.read_text()) == SCENE


def test_path_and_scene_conflict(tmp_path):
    with pytest.raises(ValueError):
        Excalidraw(scene=SCENE, path=tmp_path / "x.excalidraw")


def test_from_file_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        Excalidraw.from_file(tmp_path / "nope.excalidraw")
    assert not (tmp_path / "nope.excalidraw").exists()


def test_show_controls():
    assert Excalidraw().show_controls is True
    widget = Excalidraw(show_controls=False)
    assert widget.show_controls is False
    widget.show_controls = True
    assert widget.show_controls is True


def test_width():
    assert Excalidraw().width is None
    widget = Excalidraw(width=500, height=300)
    assert widget.width == 500 and widget.height == 300
    widget.width = None
    assert widget.width is None
