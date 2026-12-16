from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('eventos', '0008_remove_evento_lugar'),
    ]

    operations = [
        migrations.CreateModel(
            name='InscripcionEquipo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero_inscripcion', models.CharField(max_length=50, verbose_name='Número de Inscripción')),
                ('fecha_inscripcion', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Inscripción')),
                ('categoria', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='inscripciones_equipos', to='eventos.categoria', verbose_name='Categoría')),
                ('equipo', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='inscripciones', to='eventos.equipo', verbose_name='Equipo')),
                ('evento', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='inscripciones_equipos', to='eventos.evento', verbose_name='Evento')),
            ],
            options={
                'verbose_name': 'Inscripción de Equipo',
                'verbose_name_plural': 'Inscripciones de Equipos',
                'ordering': ['-fecha_inscripcion'],
            },
        ),
        migrations.AddConstraint(
            model_name='inscripcionequipo',
            constraint=models.UniqueConstraint(fields=('evento', 'equipo'), name='equipo_unico_por_evento'),
        ),
    ]
