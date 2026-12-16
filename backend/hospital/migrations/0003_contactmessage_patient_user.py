

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

PATIENT_VIEW_SQL = """
CREATE VIEW Patient AS
SELECT  id                                        AS Patient_ID,
        TRIM(first_name || ' ' || last_name)      AS Name,
        CASE WHEN date_of_birth IS NULL THEN NULL
             ELSE CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) END AS Age,
        gender                                    AS Gender,
        phone                                     AS Phone,
        address                                   AS Address
FROM    hospital_patient;
"""


def drop_patient_view_if_sqlite(apps, schema_editor):
    if schema_editor.connection.vendor != 'sqlite':
        return
    with schema_editor.connection.cursor() as cursor:
        row = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='view' AND name='Patient'"
        ).fetchone()
        if row:
            cursor.execute("DROP VIEW IF EXISTS Patient")


def recreate_patient_view_if_sqlite(apps, schema_editor):
    if schema_editor.connection.vendor != 'sqlite':
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("DROP VIEW IF EXISTS Patient")
        cursor.execute(PATIENT_VIEW_SQL)


class Migration(migrations.Migration):

    dependencies = [
        ('hospital', '0002_proposal_fields'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ContactMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(max_length=150)),
                ('email', models.EmailField(max_length=254)),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('subject', models.CharField(blank=True, max_length=200)),
                ('message', models.TextField()),
                ('is_resolved', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),
        migrations.RunPython(drop_patient_view_if_sqlite, recreate_patient_view_if_sqlite),
        migrations.AddField(
            model_name='patient',
            name='user',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='patient_profile', to=settings.AUTH_USER_MODEL),
        ),
        migrations.RunPython(recreate_patient_view_if_sqlite, drop_patient_view_if_sqlite),
    ]
