import json
from pathlib import Path
from typing import Optional, Union

import anywidget
import traitlets

DEFAULT_HEIGHT = 600

# What a brand-new, empty ``.excalidraw`` file contains. Same shape as files
# saved from excalidraw.com, so the file opens there too.
EMPTY_SCENE = {
    "type": "excalidraw",
    "version": 2,
    "source": "wigglystuff",
    "elements": [],
    "appState": {},
    "files": {},
}


class Excalidraw(anywidget.AnyWidget):
    """An embedded [Excalidraw](https://excalidraw.com) whiteboard.

    Draw shapes, arrows, text, and freehand sketches on an infinite canvas.
    The current drawing is kept in memory on the ``scene`` traitlet as an
    Excalidraw scene dict (``elements`` / ``appState`` / ``files``). Like the
    other drawing widgets, nothing is written to disk automatically — call
    :meth:`save` when you want to persist, and load with :meth:`from_file`.

    Args:
        scene: Optional Excalidraw scene dict to preload the canvas with.
        path: Optional ``.excalidraw`` file to work on. If it exists, its scene
            is loaded; if not, it is created with an empty scene. The path is
            remembered, so a bare :meth:`save` writes back to it. Can't be
            combined with ``scene``.
        height: Canvas height in pixels.
        width: Canvas width in pixels. ``None`` (default) fills the cell.
        sync_throttle_ms: Minimum delay between syncing edits back to Python.
        theme: ``"light"`` (default) or ``"dark"``. Set it to ``""`` to instead
            follow the notebook's theme.
        show_controls: Show Excalidraw's UI (toolbar, style panel, zoom/undo
            footer). Set to ``False`` for a clean figure, e.g. in slides; you
            can still draw with keyboard shortcuts (``r``, ``a``, ...). Can be
            toggled on a live widget.

    Example:
        ```python
        import marimo as mo
        from wigglystuff import Excalidraw

        draw = mo.ui.anywidget(Excalidraw())
        draw
        ```

        After sketching something:

        ```python
        draw = Excalidraw(path="diagram.excalidraw")  # created if missing
        draw.save()                               # write edits back to it

        draw.save("diagram.excalidraw")          # write to disk
        again = Excalidraw.from_file("diagram.excalidraw")  # load it back
        again.save()                              # write back to diagram.excalidraw
        again.save("other.excalidraw")            # save elsewhere (and remember it)
        ```
    """

    # Excalidraw's CSS is bundled into the JS and injected into the shadow root
    # at render time (anywidget mounts inside a shadow DOM, where a sibling _css
    # file never reaches the widget), so there is no separate _css here.
    _esm = Path(__file__).parent / "static" / "excalidraw.js"

    scene = traitlets.Dict({}).tag(sync=True)
    image_base64 = traitlets.Unicode("").tag(sync=True)
    theme = traitlets.Unicode("").tag(sync=True)
    height = traitlets.Int(DEFAULT_HEIGHT).tag(sync=True)
    width = traitlets.Int(None, allow_none=True).tag(sync=True)
    sync_throttle_ms = traitlets.Int(1000).tag(sync=True)
    show_controls = traitlets.Bool(True).tag(sync=True)

    def __init__(
        self,
        scene: Optional[dict] = None,
        height: int = DEFAULT_HEIGHT,
        width: Optional[int] = None,
        sync_throttle_ms: int = 1000,
        theme: str = "light",
        show_controls: bool = True,
        path: Optional[Union[str, Path]] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.height = height
        self.width = width
        self.sync_throttle_ms = sync_throttle_ms
        self.theme = theme
        self.show_controls = show_controls
        self.source_path: Optional[Path] = None
        if path is not None:
            if scene is not None:
                raise ValueError("Pass either scene= or path=, not both.")
            path = Path(path)
            if not path.exists():
                path.write_text(json.dumps(EMPTY_SCENE), encoding="utf-8")
            scene = json.loads(path.read_text(encoding="utf-8"))
            self.source_path = path
        if scene is not None:
            self.scene = scene

    def get_scene(self) -> dict:
        """Return the current Excalidraw scene as a dict."""
        return dict(self.scene)

    def get_image_base64(self) -> str:
        """Return the current drawing as a PNG data URL (empty if nothing drawn)."""
        return self.image_base64

    def get_pil(self):
        """Return the current drawing as a PIL Image, or ``None`` if empty.

        Handy for passing what you drew forward — e.g. into a multimodal model.
        The PNG is rendered in the browser and synced back, so it lags edits by
        up to ``sync_throttle_ms``.
        """
        if not self.image_base64:
            return None
        import base64
        import io

        from PIL import Image

        payload = self.image_base64.split(",", 1)[-1]
        return Image.open(io.BytesIO(base64.b64decode(payload)))

    def to_json(self) -> str:
        """Return the current scene serialized as a JSON string."""
        return json.dumps(self.scene)

    def save(self, path: Optional[Union[str, Path]] = None) -> Path:
        """Write the current scene to a ``.excalidraw`` JSON file and return where.

        Pass ``path`` to choose the destination; it is remembered on
        ``source_path``, so later calls — and widgets created via
        :meth:`from_file` — can call ``save()`` with no argument to write back
        to the same file. This widget never writes on its own: in marimo,
        putting ``save()`` in its own cell makes it *effectively* autosave,
        because marimo (not this method) re-runs that cell whenever the widget
        changes, so the file tracks what you draw. The returned absolute path is
        shown as the cell output, so it is always clear which file was written.
        """
        if path is not None:
            self.source_path = Path(path)
        if self.source_path is None:
            raise ValueError(
                "save() needs a path: either pass one, e.g. "
                'save("diagram.excalidraw"), or create the widget with '
                "Excalidraw.from_file(...) so the source path is known."
            )
        Path(self.source_path).write_text(self.to_json(), encoding="utf-8")
        return Path(self.source_path).resolve()

    @classmethod
    def from_file(cls, path: Union[str, Path], **kwargs) -> "Excalidraw":
        """Create an :class:`Excalidraw` preloaded with the scene at ``path``.

        The path is remembered on ``source_path`` so you can call
        :meth:`save` with no argument to write edits back to the same file.
        Unlike ``Excalidraw(path=...)``, this raises ``FileNotFoundError`` if
        the file doesn't exist.
        """
        if not Path(path).exists():
            raise FileNotFoundError(path)
        return cls(path=path, **kwargs)
