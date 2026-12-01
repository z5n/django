from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Profile(models.Model):
    STUDENT = 'student'
    instructor = 'instructor'
    ROLE_CHOICES = [(STUDENT, 'Student'), (instructor, 'instructor')]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete = models.CASCADE)
    role = models.CharField(max_length = 10, choices = ROLE_CHOICES, default = STUDENT)

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username} ({self.get_role_display()})'

class Course(models.Model):
    name = models.CharField(max_length = 120)
    code = models.CharField(max_length = 20)
    instructor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete = models.CASCADE, related_name = 'taught_courses')
    students = models.ManyToManyField(settings.AUTH_USER_MODEL, through = 'Enrollment', related_name = 'enrolled_courses', blank = True)
    created_at = models.DateTimeField(auto_now_add = True)

    class Meta:
        ordering = ['code', 'name']
        constraints = [models.UniqueConstraint(fields = ['instructor', 'code'], name = 'unique_course_code_per_instructor')]

    def __str__(self):
        return f'{self.code}: {self.name}'

class Enrollment(models.Model):
    course = models.ForeignKey(Course, on_delete = models.CASCADE, related_name = 'enrollments')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete = models.CASCADE)
    enrolled_at = models.DateTimeField(auto_now_add = True)

    class Meta:
        ordering = ['student__last_name', 'student__first_name', 'student__username']
        constraints = [models.UniqueConstraint(fields = ['course', 'student'], name = 'unique_student_course_enrollment')]

class Assignment(models.Model):
    course = models.ForeignKey(Course, on_delete = models.CASCADE, related_name = 'assignments')
    title = models.CharField(max_length = 160)
    description = models.TextField(blank = True)
    due_date = models.DateField(null = True, blank = True)
    points_possible = models.DecimalField(max_digits = 7, decimal_places = 2, validators = [MinValueValidator(0.01)])
    created_at = models.DateTimeField(auto_now_add = True)

    class Meta:
        ordering = ['due_date', 'title']

    def __str__(self):
        return self.title

class Grade(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete = models.CASCADE, related_name = 'grades')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete = models.CASCADE, related_name = 'grades')
    score = models.DecimalField(max_digits = 7, decimal_places = 2, validators = [MinValueValidator(0)])
    feedback = models.TextField(blank = True)
    updated_at = models.DateTimeField(auto_now = True)

    class Meta:
        ordering = ['student__last_name', 'student__first_name', 'student__username']
        constraints = [models.UniqueConstraint(fields = ['assignment', 'student'], name = 'unique_grade_per_student_assignment')]
