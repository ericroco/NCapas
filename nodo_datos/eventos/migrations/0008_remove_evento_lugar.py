import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('eventos', '0007_evento_sede_datos'),
    ]

    operations = [
        # Con default='' el reverso puede volver a crear la columna en SQLite aunque haya filas.
        migrations.AlterField(
            model_name='evento',
            name='lugar',
            field=models.CharField(default='', max_length=200, verbose_name='Lugar'),
        ),
        migrations.RemoveField(
            model_name='evento',
            name='lugar',
        ),
        migrations.AlterField(
            model_name='evento',
            name='sede',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='eventos',
                to='eventos.sede',
                verbose_name='Sede',
            ),
        ),
    ]
