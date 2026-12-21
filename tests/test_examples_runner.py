from importlib import import_module

import st_components
from st_components import elements
from st_components.examples.runner import (
    available_examples,
    build_streamlit_command,
    resolve_example_module,
    resolve_example_path,
)
from st_components.utils import examples_join


def test_examples_runner_resolves_known_example():
    assert resolve_example_module("01_hello") == "examples.01_hello"
    assert resolve_example_module("multipage") == "examples.16_multipage.app"
    assert resolve_example_module("forms_dialogs") == "examples.18_forms_dialogs"


def test_examples_runner_lists_expected_examples():
    names = available_examples()
    assert {name[:2] for name in names if name[:2].isdigit()} == {
        f"{i:02}" for i in range(1, 20)
    }
    for name in names:
        assert resolve_example_path(name).is_file()


def test_examples_runner_builds_streamlit_command():
    command = build_streamlit_command("basic", ["--server.headless=true"])
    assert command[0]
    assert command[1:4] == ["-m", "streamlit", "run"]
    assert command[-1] == "--server.headless=true"


def test_package_exposes_version():
    assert isinstance(st_components.__version__, str)
    parts = st_components.__version__.split(".")
    assert len(parts) == 3 and all(p.isdigit() for p in parts)


def test_examples_join_resolves_packaged_assets():
    iframe_demo = examples_join("assets", "iframe-demo.html")
    logo_demo = examples_join("assets", "demo-logo.svg")

    assert iframe_demo.is_file()
    assert logo_demo.is_file()


def test_elements_example_covers_public_elements():
    gallery = import_module("examples.06_elements")
    assert gallery.PRIMITIVES == sorted(elements.__all__)
