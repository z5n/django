from django.conf import settings
from django.db import migrations


def create_role_groups_and_assign_users(apps, schema_editor):
    db = schema_editor.connection.alias
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    Profile = apps.get_model('gradebook', 'Profile')

    student_group, _ = Group.objects.using(db).get_or_create(name = 'Student')
    instructor_group, _ = Group.objects.using(db).get_or_create(name = 'Instructor')
    profiles = {
        profile.user_id: profile.role
        for profile in Profile.objects.using(db).all()
    }

    for user in User.objects.using(db).all().iterator():
        if profiles.get(user.pk) == 'instructor' or user.is_staff:
            user.groups.add(instructor_group)
        else:
            user.groups.add(student_group)


class Migration(migrations.Migration):
    dependencies = [
        ('gradebook', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_role_groups_and_assign_users, migrations.RunPython.noop),
    ]
