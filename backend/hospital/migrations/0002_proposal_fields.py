"""Adds the 3 columns the proposal needs that the first version did not have:
   Doctor.salary, Admission.nurse (Nurse_ID), Payment.cashier (Cashier_ID)."""
from decimal import Decimal

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hospital', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='doctor',
            name='salary',
            field=models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10),
        ),
        migrations.AddField(
            model_name='admission',
            name='nurse',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='admissions', to='hospital.nurse'),
        ),
        migrations.AddField(
            model_name='payment',
            name='cashier',
            field=models.ForeignKey(blank=True, limit_choices_to={'role': 'Cashier'}, null=True,
                                    on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='payments_collected', to='hospital.staff'),
        ),
    ]
