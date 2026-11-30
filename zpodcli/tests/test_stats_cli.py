from zpodcli.cmd.stats_cli import duration, sparkline


def test_sparkline_scales_to_the_max():
    assert sparkline([0, 4, 8]) == "▁▅█"
    assert sparkline([0, 0]) == "▁▁"
    assert sparkline([]) == ""


def test_duration_picks_a_readable_unit():
    assert duration(None) == "—"
    assert duration(1800) == "30 min"
    assert duration(3600) == "1.0 h"
    assert duration(86400 * 3) == "3.0 d"
