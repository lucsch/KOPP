import re
from dataclasses import dataclass, field

_HOURS_MINUTES = re.compile(r"([+-]?)\s*(\d+)\s*(?:[:h]\s*(\d{1,2})\s*m?|h)?", re.IGNORECASE | re.ASCII)
_MINUTES = re.compile(r"([+-]?)\s*(\d+)\s*m(?:in)?", re.IGNORECASE | re.ASCII)


@dataclass
class DurationSum:
    total_minutes: int = 0
    count: int = 0
    invalid_lines: list[int] = field(default_factory=list)


def parse_duration(text: str) -> int:
    """Convert a duration such as 8:30, -1:15, 2h30, 8h, 8 (hours) or 90m to signed minutes."""
    # Text pasted from other programs may use a typographic minus sign.
    text = text.strip().replace("\u2212", "-")
    if match := _MINUTES.fullmatch(text):
        sign, minutes = match.groups()
        total = int(minutes)
    elif match := _HOURS_MINUTES.fullmatch(text):
        sign, hours, minutes = match.groups()
        total = int(hours) * 60 + int(minutes or 0)
    else:
        raise ValueError(f"invalid duration: {text!r}")
    return -total if sign == "-" else total


def sum_durations(text: str) -> DurationSum:
    """Add up one duration per line. Blank lines are ignored, invalid ones are reported (1-based)."""
    result = DurationSum()
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            result.total_minutes += parse_duration(line)
        except ValueError:
            result.invalid_lines.append(number)
        else:
            result.count += 1
    return result


def format_duration(total_minutes: int) -> str:
    sign = "-" if total_minutes < 0 else ""
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"{sign}{hours}:{minutes:02d}"
