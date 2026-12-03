"""Child matching and timetable shapes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable


@dataclass
class School:
    """A school or preschool on the account."""

    guid: str
    name: str


@dataclass
class Student:
    """A child as the exception pages list it."""

    guid: str
    name: str
    preschool_unit_guid: str
    preschool_name: str | None = None


@dataclass
class Child:
    """A child's name and school, for listings."""

    name: str
    school: str


@dataclass(frozen=True)
class ClockSpan:
    """A stay from HH:MM to HH:MM."""

    start: str
    end: str


@dataclass
class DayTime:
    """One start and stop as Skola24 sends it."""

    start: str | None
    stop: str | None
    number: int | None = None


def match_child[T](students: list[T], query: str, name_of: Callable[[T], str]) -> T:
    """
    Return the one child the query names.

    Tries an exact name, then a prefix, then a substring, ignoring case.
    Raises ValueError when nothing or more than one child matches.
    """
    needle = query.strip().lower()
    exact = [s for s in students if name_of(s).lower() == needle]
    if len(exact) == 1:
        return exact[0]
    starts = [s for s in students if name_of(s).lower().startswith(needle)]
    if len(starts) == 1:
        return starts[0]
    contains = [s for s in students if needle in name_of(s).lower()]
    names = ", ".join(name_of(s) for s in students)
    if len(contains) == 1:
        return contains[0]
    if len(contains) > 1 or len(starts) > 1:
        raise ValueError(f'Child name "{query}" is ambiguous. Matches: {names}')
    raise ValueError(f'No child matching "{query}". Known: {names}')


def match_named[T](students: list[T], query: str) -> T:
    """Match a query against objects that have a name attribute."""
    return match_child(students, query, lambda s: s.name)


def school_for_student(student: Student, schools: list[School]) -> School:
    """Return the student's school, or the first one when none matches."""
    if len(schools) == 1:
        return schools[0]
    for school in schools:
        if student.preschool_name and school.name == student.preschool_name:
            return school
    return schools[0]


def clock_spans(times: list[DayTime] | None) -> list[ClockSpan]:
    """Return the complete start and stop pairs as HH:MM spans."""
    return [
        ClockSpan(item.start[:5], item.stop[:5])
        for item in times or []
        if item.start and item.stop
    ]
