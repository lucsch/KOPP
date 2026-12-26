import pytest

from kopp.durationparser import DurationSum, format_duration, parse_duration, sum_durations


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("8:30", 510),
        (" 8:05 ", 485),
        ("+1:15", 75),
        ("-1:15", -75),
        ("-0:30", -30),
        ("\u22121:15", -75),
        ("2h30", 150),
        ("112h10m", 6730),
        ("2H", 120),
        ("8", 480),
        ("45m", 45),
        ("90 min", 90),
        ("0:75", 75),
    ],
)
def test_parse_duration(text, expected):
    assert parse_duration(text) == expected


@pytest.mark.parametrize("text", ["", "abc", "8:", "8:30:00", "8.5", "1:-15", "8:30 7:45", ":30"])
def test_parse_duration_rejects_invalid_text(text):
    with pytest.raises(ValueError, match="invalid duration"):
        parse_duration(text)


def test_sum_durations():
    assert sum_durations("8:30\n7:45\n\n-1:15\r\n2h30\n") == DurationSum(1050, 4, [])


def test_sum_durations_reports_invalid_lines():
    assert sum_durations("8:30\n\nabc\n1:00\n8.5") == DurationSum(570, 2, [3, 5])


def test_sum_durations_empty():
    assert sum_durations("") == DurationSum()


@pytest.mark.parametrize(("minutes", "expected"), [(0, "0:00"), (1050, "17:30"), (-30, "-0:30"), (-75, "-1:15")])
def test_format_duration(minutes, expected):
    assert format_duration(minutes) == expected
