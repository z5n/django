"""Grading scale, letter grades, pass/fail and GPA for JCU Gradebook.

Letter grades use inclusive minimum percentage scores. F is the only failing grade.
"""
from decimal import Decimal


GRADE_CUTOFFS = (
    (94, 'A'),
    (90, 'A-'),
    (87, 'B+'),
    (84, 'B'),
    (80, 'B-'),
    (77, 'C+'),
    (74, 'C'),
    (70, 'C-'),
    (68, 'D+'),
    (64, 'D'),
    (60, 'D-'),
)


def letter_grade(percentage):
    """Return the letter grade for a percentage before display rounding."""
    for minimum, letter in GRADE_CUTOFFS:
        if percentage >= minimum:
            return letter
    return 'F'


GRADE_POINTS = {
    'A': 4.00,
    'A-': 3.67,
    'B+': 3.33,
    'B': 3.00,
    'B-': 2.67,
    'C+': 2.33,
    'C': 2.00,
    'C-': 1.67,
    'D+': 1.33,
    'D': 1.00,
    'D-': 0.67,
    'F': 0.00,
}

GRADE_INTERPRETATIONS = {
    'A': 'Excellent',
    'B': 'Good',
    'C': 'Satisfactory',
    'D': 'Poor but Passing',
    'F': 'Failing',
}


def grade_points(letter):
    """Return GPA points (0.0–4.0) for a letter grade."""
    return GRADE_POINTS.get(letter, 0.0)


def is_passing(letter):
    """F is failing. All other grade designations pass."""
    return letter is not None and letter != 'F'


def status_label(letter):
    """Human-readable status for a letter grade."""
    if letter is None:
        return 'Not graded'
    return 'Passing' if is_passing(letter) else 'Failing'


def summarise(earned, possible):
    """Fold a running (earned, possible) tally into a dict the templates use.

    Returns keys: earned, possible, percentage, letter, points, status.
    When nothing has been graded yet (possible == 0), percentage/letter/points
    are None and status is 'Not graded'.
    """
    earned = Decimal(earned)
    possible = Decimal(possible)
    if possible == 0:
        return {
            'earned': earned, 'possible': possible,
            'percentage': None, 'letter': None,
            'points': None, 'status': 'Not graded',
        }
    pct = float(earned) / float(possible) * 100
    letter = letter_grade(pct)
    return {
        'earned': earned,
        'possible': possible,
        'percentage': round(pct, 1),
        'letter': letter,
        'points': grade_points(letter),
        'status': status_label(letter),
    }


def overall_gpa(point_values):
    """Average a list of per-course grade-point values (ignoring None), to 2 dp."""
    values = [v for v in point_values if v is not None]
    if not values:
        return None
    return round(sum(values) / len(values), 2)
