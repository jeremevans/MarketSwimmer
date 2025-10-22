import importlib
from types import SimpleNamespace


def test_rewrite_legacy_gui():
    mod = importlib.import_module("marketswimmer.cli")
    argv = ["marketswimmer", "-gui"]
    mod._rewrite_legacy_invocation(argv)
    assert argv[1] == "gui"


def test_rewrite_legacy_short_g():
    mod = importlib.import_module("marketswimmer.cli")
    argv = ["marketswimmer", "-g"]
    mod._rewrite_legacy_invocation(argv)
    assert argv[1] == "gui"


def test_no_rewrite_when_multiple_args():
    mod = importlib.import_module("marketswimmer.cli")
    argv = ["marketswimmer", "-g", "--force"]
    mod._rewrite_legacy_invocation(argv)
    # Should not rewrite because there are multiple args (avoids rewriting flags)
    assert argv[1] == "-g"


def test_rewrite_other_mappings():
    mod = importlib.import_module("marketswimmer.cli")
    cases = {
        ("-a",): "analyze",
        ("-s",): "status",
        ("-v",): "version",
    }
    for (flag,), expected in cases.items():
        argv = ["marketswimmer", flag]
        mod._rewrite_legacy_invocation(argv)
        assert argv[1] == expected
