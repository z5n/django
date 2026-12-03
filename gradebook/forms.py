from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import Assignment, Course, Grade

User = get_user_model()

class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length = 150, required = True)
    last_name = forms.CharField(max_length = 150, required = True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ('name', 'code')

class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ('title', 'description', 'due_date', 'points_possible')
        widgets = {'due_date': forms.DateInput(attrs = {'type': 'date'})}

class EnrollmentForm(forms.Form):
    username = forms.CharField(label = 'Student username', max_length = 150)

    def __init__(self, *args, course, **kwargs):
        self.course = course
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data['username']
        try:
            student = User.objects.get(username = username)
        except User.DoesNotExist as exc:
            raise ValidationError('No account has that username.') from exc
        if not student.groups.filter(name = 'Student').exists() or student.groups.filter(name = 'Instructor').exists():
            raise ValidationError('That account is not a student account.')
        if self.course.enrollments.filter(student = student).exists():
            raise ValidationError('That student is already enrolled.')
        self.student = student
        return username

class GradeForm(forms.ModelForm):
    class Meta:
        model = Grade
        fields = ('score', 'feedback')
        widgets = {'feedback': forms.Textarea(attrs = {'rows': 3})}

    def __init__(self, *args, assignment, **kwargs):
        self.assignment = assignment
        super().__init__(*args, **kwargs)

    def clean_score(self):
        score = self.cleaned_data['score']
        if score > self.assignment.points_possible:
            raise ValidationError(f'Score cannot exceed {self.assignment.points_possible} points.')
        return score
