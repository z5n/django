from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender = get_user_model())
def add_default_student_group(sender, instance, created, **kwargs):
    if created:
        student_group, _ = Group.objects.get_or_create(name = 'Student')
        instance.groups.add(student_group)
