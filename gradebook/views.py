from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AssignmentForm, CourseForm, EnrollmentForm, GradeForm, SignUpForm
from .grading import letter_grade, overall_gpa, summarise
from .models import Assignment, Course, Enrollment, Grade


def home(request):
    return redirect('dashboard' if request.user.is_authenticated else 'login')


def signup(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'registration/signup.html', {'form': form})


def is_instructor(user):
    return user.groups.filter(name='Instructor').exists()


def instructor_required(view):
    @login_required
    def wrapped(request, *args, **kwargs):
        if not is_instructor(request.user):
            messages.error(request, 'This page is available to instructor accounts.')
            return redirect('dashboard')
        return view(request, *args, **kwargs)
    return wrapped


@login_required
def dashboard(request):
    if is_instructor(request.user):
        courses = Course.objects.filter(instructor=request.user).prefetch_related(
            'assignments', 'enrollments'
        )
        return render(request, 'gradebook/teacher_dashboard.html', {'courses': courses})

    # Student dashboard: compute each course's current grade and the overall GPA.
    courses = list(Course.objects.filter(students=request.user).select_related('instructor'))
    grades = Grade.objects.filter(
        student=request.user, assignment__course__in=courses
    ).select_related('assignment')
    tallies = {}
    for g in grades:
        t = tallies.setdefault(g.assignment.course_id, [Decimal('0'), Decimal('0')])
        t[0] += g.score
        t[1] += g.assignment.points_possible
    for course in courses:
        earned, possible = tallies.get(course.id, [Decimal('0'), Decimal('0')])
        course.summary = summarise(earned, possible)

    gpa = overall_gpa([c.summary['points'] for c in courses])
    return render(request, 'gradebook/student_dashboard.html', {
        'courses': courses,
        'overall_gpa': gpa,
    })


def instructor_course(request, course_id):
    return get_object_or_404(Course, id=course_id, instructor=request.user)


@instructor_required
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        course = form.save(commit=False)
        course.instructor = request.user
        try:
            course.save()
        except IntegrityError:
            form.add_error('code', 'You already have a course with this code.')
        else:
            return redirect('course_detail', course_id=course.id)
    return render(request, 'gradebook/course_form.html', {'form': form})


@instructor_required
def course_detail(request, course_id):
    """Instructor view of a course: assignments, roster, and who's passing/failing."""
    course = instructor_course(request, course_id)
    students = list(course.students.all())
    assignments = list(course.assignments.all())

    # One query covers every grade in this course; group by student.
    all_grades = Grade.objects.filter(assignment__course=course).select_related('assignment')
    tallies = {}
    for g in all_grades:
        t = tallies.setdefault(g.student_id, [Decimal('0'), Decimal('0')])
        t[0] += g.score
        t[1] += g.assignment.points_possible

    passing = failing = ungraded = 0
    for student in students:
        earned, possible = tallies.get(student.id, [Decimal('0'), Decimal('0')])
        student.summary = summarise(earned, possible)
        if student.summary['letter'] is None:
            ungraded += 1
        elif student.summary['letter'] == 'F':
            failing += 1
        else:
            passing += 1

    return render(request, 'gradebook/course_detail.html', {
        'course': course,
        'students': students,
        'assignments': assignments,
        'enrollment_form': EnrollmentForm(course=course),
        'passing': passing,
        'failing': failing,
        'ungraded': ungraded,
    })


@instructor_required
@require_POST
def enroll_student(request, course_id):
    course = instructor_course(request, course_id)
    form = EnrollmentForm(request.POST, course=course)
    if form.is_valid():
        Enrollment.objects.create(course=course, student=form.student)
        messages.success(request, 'Student enrolled.')
    else:
        messages.error(request, ' '.join(form.errors.get('username', [])))
    return redirect('course_detail', course_id=course.id)


@instructor_required
def assignment_create(request, course_id):
    course = instructor_course(request, course_id)
    form = AssignmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        assignment = form.save(commit=False)
        assignment.course = course
        assignment.save()
        return redirect('course_detail', course_id=course.id)
    return render(request, 'gradebook/assignment_form.html', {'form': form, 'course': course})


@instructor_required
def assignment_roster(request, assignment_id):
    assignment = get_object_or_404(
        Assignment.objects.select_related('course'),
        id=assignment_id, course__instructor=request.user,
    )
    grades = {grade.student_id: grade for grade in assignment.grades.all()}
    students = list(assignment.course.students.all())
    for student in students:
        student.grade = grades.get(student.id)
        if student.grade is not None:
            pct = float(student.grade.score) / float(assignment.points_possible) * 100
            student.grade.percentage = round(pct, 1)
            student.grade.letter = letter_grade(pct)
    return render(request, 'gradebook/assignment_roster.html', {
        'assignment': assignment, 'students': students,
    })


@instructor_required
def grade_student(request, assignment_id, student_id):
    assignment = get_object_or_404(
        Assignment.objects.select_related('course'),
        id=assignment_id, course__instructor=request.user,
    )
    student = get_object_or_404(assignment.course.students.all(), id=student_id)
    grade = Grade.objects.filter(assignment=assignment, student=student).first()
    form = GradeForm(request.POST or None, instance=grade, assignment=assignment)
    if request.method == 'POST' and form.is_valid():
        grade = form.save(commit=False)
        grade.assignment, grade.student = assignment, student
        grade.save()
        return redirect('assignment_roster', assignment_id=assignment.id)
    return render(request, 'gradebook/grade_form.html', {
        'form': form, 'assignment': assignment, 'student': student,
    })


@login_required
def student_course(request, course_id):
    """Student view of their own grades in one course."""
    if is_instructor(request.user) or not request.user.groups.filter(name='Student').exists():
        messages.error(request, 'This page is available to student accounts.')
        return redirect('dashboard')

    course = get_object_or_404(
        Course.objects.select_related('instructor'),
        id=course_id, students=request.user,
    )
    grades = {
        g.assignment_id: g
        for g in Grade.objects.filter(student=request.user, assignment__course=course)
    }
    assignments = list(course.assignments.all())
    earned = Decimal('0')
    possible = Decimal('0')
    for assignment in assignments:
        assignment.grade = grades.get(assignment.id)
        if assignment.grade is not None:
            pct = float(assignment.grade.score) / float(assignment.points_possible) * 100
            assignment.grade.percentage = round(pct, 1)
            assignment.grade.letter = letter_grade(pct)
            earned += assignment.grade.score
            possible += assignment.points_possible

    summary = summarise(earned, possible)
    return render(request, 'gradebook/student_course.html', {
        'course': course,
        'assignments': assignments,
        'summary': summary,
    })
