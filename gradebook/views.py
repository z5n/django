from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import AssignmentForm, CourseForm, EnrollmentForm, GradeForm, SignUpForm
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
    return user.groups.filter(name = 'Instructor').exists()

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
        courses = Course.objects.filter(instructor = request.user).prefetch_related('assignments', 'enrollments')
        return render(request, 'gradebook/teacher_dashboard.html', {'courses': courses})
    courses = Course.objects.filter(students = request.user).select_related('instructor')
    return render(request, 'gradebook/student_dashboard.html', {'courses': courses})

def instructor_course(request, course_id):
    return get_object_or_404(Course, id = course_id, instructor = request.user)

@instructor_required
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        course = form.save(commit = False)
        course.instructor = request.user
        try:
            course.save()
        except IntegrityError:
            form.add_error('code', 'You already have a course with this code.')
        else:
            return redirect('course_detail', course_id = course.id)
    return render(request, 'gradebook/course_form.html', {'form': form})

@instructor_required
def course_detail(request, course_id):
    course = instructor_course(request, course_id)
    return render(request, 'gradebook/course_detail.html', {
        'course': course,
        'students': course.students.all(),
        'assignments': course.assignments.all(),
        'enrollment_form': EnrollmentForm(course = course),
    })

@instructor_required
@require_POST
def enroll_student(request, course_id):
    course = instructor_course(request, course_id)
    form = EnrollmentForm(request.POST, course = course)
    if form.is_valid():
        Enrollment.objects.create(course = course, student = form.student)
        messages.success(request, 'Student enrolled.')
    else:
        messages.error(request, ' '.join(form.errors.get('username', [])))
    return redirect('course_detail', course_id = course.id)

@instructor_required
def assignment_create(request, course_id):
    course = instructor_course(request, course_id)
    form = AssignmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        assignment = form.save(commit = False)
        assignment.course = course
        assignment.save()
        return redirect('course_detail', course_id = course.id)
    return render(request, 'gradebook/assignment_form.html', {'form': form, 'course': course})

@instructor_required
def assignment_roster(request, assignment_id):
    assignment = get_object_or_404(Assignment.objects.select_related('course'), id = assignment_id, course__instructor = request.user)
    grades = {grade.student_id: grade for grade in assignment.grades.all()}
    students = list(assignment.course.students.all())
    for student in students:
        student.grade = grades.get(student.id)
    return render(request, 'gradebook/assignment_roster.html', {'assignment': assignment, 'students': students})

@instructor_required
def grade_student(request, assignment_id, student_id):
    assignment = get_object_or_404(Assignment.objects.select_related('course'), id = assignment_id, course__instructor = request.user)
    student = get_object_or_404(assignment.course.students.all(), id = student_id)
    grade = Grade.objects.filter(assignment = assignment, student = student).first()
    form = GradeForm(request.POST or None, instance = grade, assignment = assignment)
    if request.method == 'POST' and form.is_valid():
        grade = form.save(commit = False)
        grade.assignment, grade.student = assignment, student
        grade.save()
        return redirect('assignment_roster', assignment_id = assignment.id)
    return render(request, 'gradebook/grade_form.html', {'form': form, 'assignment': assignment, 'student': student})

@login_required
def student_course(request, course_id):
    if is_instructor(request.user) or not request.user.groups.filter(name = 'Student').exists():
        messages.error(request, 'This page is available to student accounts.')
        return redirect('dashboard')
    course = get_object_or_404(Course.objects.select_related('instructor'), id = course_id, students = request.user)
    grades = {grade.assignment_id: grade for grade in Grade.objects.filter(student = request.user, assignment__course = course)}
    assignments = list(course.assignments.all())
    for assignment in assignments:
        assignment.grade = grades.get(assignment.id)
    return render(request, 'gradebook/student_course.html', {'course': course, 'assignments': assignments})
