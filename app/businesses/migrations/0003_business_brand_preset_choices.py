from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("businesses", "0002_businessmembership"),
    ]

    operations = [
        migrations.AlterField(
            model_name="business",
            name="theme_key",
            field=models.CharField(
                max_length=80, default="default",
                choices=[
                    ("default", "Default"),
                    ("adventures", "Mad Mallards Adventures"),
                    ("personal_training", "Mad Mallard Personal Training"),
                    ("solutions", "Mad Mallard Solutions"),
                ],
            ),
        ),
        migrations.AlterField(
            model_name="business",
            name="template_key",
            field=models.CharField(
                max_length=80, default="default",
                choices=[
                    ("default", "Default"),
                    ("adventures", "Mad Mallards Adventures"),
                    ("personal_training", "Mad Mallard Personal Training"),
                    ("solutions", "Mad Mallard Solutions"),
                ],
            ),
        ),
    ]
