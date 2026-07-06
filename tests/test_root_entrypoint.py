from importlib import import_module


def test_project_root_can_import_app_module():
    module = import_module("main")
    assert hasattr(module, "app")
