from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('eventos', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='evento',
            name='cupo_maximo',
            field=models.PositiveIntegerField(blank=True, null=True, verbose_name='Cupo Máximo'),
        ),
    ]
