"""Tests for GUI module."""

import os
import platform
import subprocess
import sys
from types import ModuleType
from unittest import mock

import pytest

from aignostics.utils._constants import __project_name__
from aignostics.utils._gui import (
    DEFAULT_HOST,
    BasePageBuilder,
    _block_orjson,
    gui_register_pages,
    gui_run,
)


@pytest.mark.unit
def test_base_page_builder_is_abstract(record_property) -> None:
    """Test that BasePageBuilder is an abstract class.

    Args:
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    with pytest.raises(TypeError):
        BasePageBuilder()  # type: ignore # Cannot instantiate abstract class


@pytest.mark.unit
def test_register_pages_is_abstract(record_property) -> None:
    """Test that register_pages is an abstract method.

    Args:
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")

    class IncompletePageBuilder(BasePageBuilder):
        pass

    with pytest.raises(TypeError):
        IncompletePageBuilder()  # type: ignore # Abstract method not implemented


@pytest.mark.unit
@mock.patch("aignostics.utils._gui.locate_subclasses")
def test_register_pages_calls_all_builders(mock_locate_subclasses: mock.MagicMock, record_property) -> None:
    """Test that gui_register_pages calls register_pages on all builders.

    Args:
        mock_locate_subclasses: Mock for locate_subclasses function
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    # Create mock page builders
    mock_builder1 = mock.MagicMock()
    mock_builder2 = mock.MagicMock()
    mock_locate_subclasses.return_value = [mock_builder1, mock_builder2]

    # Call the function
    gui_register_pages()

    # Assert each builder's register_pages was called
    mock_builder1.register_pages.assert_called_once()
    mock_builder2.register_pages.assert_called_once()


@pytest.mark.unit
@pytest.mark.skip(reason="Nicegui 3 complexity.")
@mock.patch("aignostics.utils._gui.__is_running_in_container__", False)
@mock.patch("aignostics.utils._gui.gui_register_pages")
@mock.patch("nicegui.ui")
def test_gui_run_default_params(record_property, mock_ui: mock.MagicMock, mock_register_pages: mock.MagicMock) -> None:
    """Test gui_run with default parameters.

    Args:
        mock_ui: Mock for nicegui UI
        mock_register_pages: Mock for gui_register_pages function
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    with mock.patch("nicegui.native.find_open_port", return_value=8000):
        os.environ["NICEGUI_SCREEN_TEST_PORT"] = "3392"
        gui_run()
        mock_register_pages.assert_called_once()
        mock_ui.run.assert_called_once()
        # Verify default parameters
        call_kwargs = mock_ui.run.call_args[1]
        assert call_kwargs["title"] == __project_name__
        assert call_kwargs["native"] is (platform.system() != "Linux")
        assert call_kwargs["reload"] is False
        assert call_kwargs["port"] == 8000


@pytest.mark.unit
@mock.patch("aignostics.utils._gui.__is_running_in_container__", False)
@mock.patch("aignostics.utils._gui.gui_register_pages")
@mock.patch("nicegui.ui.run")
def test_gui_run_custom_params(
    mock_ui_run: mock.MagicMock, mock_register_pages: mock.MagicMock, record_property
) -> None:
    """Test gui_run with custom parameters.

    Args:
        mock_ui_run: Mock for nicegui UI run
        mock_register_pages: Mock for gui_register_pages function
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    os.environ["NICEGUI_SCREEN_TEST_PORT"] = "3392"
    gui_run(
        native=False,
        show=True,
        host="0.0.0.0",
        port=5000,
        title="Test GUI",
        watch=True,
    )
    mock_register_pages.assert_called_once()
    mock_ui_run.assert_called_once()
    # Verify custom parameters
    call_kwargs = mock_ui_run.call_args[1]
    assert call_kwargs["title"] == "Test GUI"
    assert call_kwargs["native"] is False
    assert call_kwargs["reload"] is True
    assert call_kwargs["host"] == "0.0.0.0"
    assert call_kwargs["port"] == 5000
    assert call_kwargs["show"] is True


@pytest.mark.unit
@mock.patch("aignostics.utils._gui.__is_running_in_container__", True)
@mock.patch("nicegui.ui.run")
def test_gui_run_in_container_with_native(mock_ui_run: mock.MagicMock, record_property) -> None:
    """Test that gui_run raises ValueError when running native in container.

    Args:
        mock_ui_run: Mock for nicegui UI run
        record_property: pytest record_property fixture
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    with pytest.raises(ValueError) as excinfo:
        gui_run(native=True)
    assert "Native GUI cannot be run in a container" in str(excinfo.value)
    mock_ui_run.assert_not_called()


@pytest.mark.unit
@mock.patch("aignostics.utils._gui.__is_running_in_container__", False)
@mock.patch("aignostics.utils._gui.gui_register_pages")
@mock.patch("nicegui.ui.run")
def test_gui_run_binds_to_localhost_by_default(
    mock_ui_run: mock.MagicMock, mock_register_pages: mock.MagicMock, record_property
) -> None:
    """Without a host, gui_run binds to 127.0.0.1, not to the NiceGUI default 0.0.0.0 of browser mode."""
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    os.environ["NICEGUI_SCREEN_TEST_PORT"] = "3392"
    gui_run(native=False, port=5000)
    mock_register_pages.assert_called_once()
    assert DEFAULT_HOST == "127.0.0.1"
    assert mock_ui_run.call_args[1]["host"] == DEFAULT_HOST


@pytest.mark.unit
@pytest.mark.timeout(timeout=60)
def test_block_orjson_makes_nicegui_use_builtin_json(record_property) -> None:
    """After the block, NiceGUI and its socket.io server use the built-in json, not orjson.

    The test uses a new interpreter, because the NiceGUI pytest plugin already imports orjson in this process.
    """
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    script = (
        "from aignostics.utils._gui import _block_orjson\n"
        "_block_orjson()\n"
        "import nicegui.nicegui\n"
        "import socketio.packet\n"
        "from nicegui import json\n"
        "print(json.loads.__module__, json.dumps.__module__, socketio.packet.Packet.json.loads.__module__)\n"
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True, timeout=60)
    assert result.stdout.split() == ["nicegui.json.builtin_wrapper"] * 3


@pytest.mark.unit
def test_block_orjson_keeps_orjson_if_nicegui_already_uses_it(monkeypatch: pytest.MonkeyPatch, record_property) -> None:
    """If NiceGUI already uses orjson, the block logs a warning and does not change sys.modules."""
    record_property("tested-item-id", "SPEC-UTILS-SERVICE, SPEC-GUI-SERVICE")
    fake_orjson = ModuleType("orjson")
    monkeypatch.setitem(sys.modules, "orjson", fake_orjson)
    monkeypatch.setitem(sys.modules, "nicegui.json.orjson_wrapper", ModuleType("nicegui.json.orjson_wrapper"))

    with mock.patch("aignostics.utils._gui.logger") as mock_logger:
        _block_orjson()

    mock_logger.warning.assert_called_once()
    assert sys.modules["orjson"] is fake_orjson
