from django.contrib import admin
from .models import Assignment, Course, Enrollment, Grade

class AssignmentInline(admin.TabularInline):
    model = Assignment
    extra = 0

class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'instructor')
    search_fields = ('code', 'name', 'instructor__username')
    inlines = (AssignmentInline, EnrollmentInline)

@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'due_date', 'points_possible')
    list_filter = ('course',)

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('student', 'assignment', 'score', 'updated_at')
    list_filter = ('assignment__course',)
