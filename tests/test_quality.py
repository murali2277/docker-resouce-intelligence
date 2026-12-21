from scripts.quality import _relative_path


def test_relative_path_normalizes_absolute_and_relative_paths(tmp_path):
    root = tmp_path / "worktree"

    relative = _relative_path("src/dri/module.py", root)
    absolute = _relative_path(str(root / "src/dri/module.py"), root)

    assert relative == absolute == "src/dri/module.py"
