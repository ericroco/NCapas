from django.db import models
from django.core.validators import EmailValidator


class Deporte(models.Model):
    """Modelo para representar un deporte"""
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre")
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Deporte"
        verbose_name_plural = "Deportes"
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Participante(models.Model):
    """Modelo para representar un participante"""
    nombre = models.CharField(max_length=100, verbose_name="Nombre")
    apellido = models.CharField(max_length=100, verbose_name="Apellido")
    email = models.EmailField(unique=True, validators=[EmailValidator()], verbose_name="Email")
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Participante"
        verbose_name_plural = "Participantes"
        ordering = ['apellido', 'nombre']

    def __str__(self):
        return f"{self.nombre} {self.apellido}"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class Sede(models.Model):
    """Modelo para representar una sede o escenario deportivo"""
    nombre = models.CharField(max_length=150, unique=True, verbose_name="Nombre")
    direccion = models.CharField(max_length=255, verbose_name="Dirección")
    ciudad = models.CharField(max_length=100, verbose_name="Ciudad")
    capacidad = models.PositiveIntegerField(verbose_name="Capacidad")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Sede"
        verbose_name_plural = "Sedes"
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Evento(models.Model):
    """Modelo para representar un evento deportivo"""
    nombre = models.CharField(max_length=200, verbose_name="Nombre")
    deporte = models.ForeignKey(
        Deporte,
        on_delete=models.CASCADE,
        related_name='eventos',
        verbose_name="Deporte"
    )
    fecha = models.DateTimeField(verbose_name="Fecha del Evento")
    sede = models.ForeignKey(
        Sede,
        on_delete=models.PROTECT,
        related_name='eventos',
        verbose_name="Sede"
    )
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")
    cupo_maximo = models.PositiveIntegerField(blank=True, null=True, verbose_name="Cupo Máximo")
    participantes = models.ManyToManyField(
        Participante,
        through='EventoParticipante',
        related_name='eventos',
        verbose_name="Participantes"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Evento"
        verbose_name_plural = "Eventos"
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.nombre} - {self.deporte.nombre}"


class EventoParticipante(models.Model):
    """Modelo intermedio para la relación Many-to-Many entre Evento y Participante"""
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, verbose_name="Evento")
    participante = models.ForeignKey(Participante, on_delete=models.CASCADE, verbose_name="Participante")
    fecha_inscripcion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Inscripción")
    numero_inscripcion = models.CharField(max_length=50, blank=True, null=True, verbose_name="Número de Inscripción")

    class Meta:
        verbose_name = "Inscripción"
        verbose_name_plural = "Inscripciones"
        unique_together = ['evento', 'participante']
        ordering = ['-fecha_inscripcion']

    def __str__(self):
        return f"{self.participante.nombre_completo} - {self.evento.nombre}"


class Categoria(models.Model):
    """Modelo para representar una categoría dentro de un evento (Sub-17, Femenino, Libre)"""
    evento = models.ForeignKey(
        Evento,
        on_delete=models.CASCADE,
        related_name='categorias',
        verbose_name="Evento"
    )
    nombre = models.CharField(max_length=100, verbose_name="Nombre")
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")
    cupo_maximo = models.PositiveIntegerField(blank=True, null=True, verbose_name="Cupo Máximo")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(fields=['evento', 'nombre'], name='categoria_unica_por_evento'),
        ]

    def __str__(self):
        return f"{self.nombre} - {self.evento.nombre}"


class Equipo(models.Model):
    """Modelo para representar un equipo o club deportivo"""
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre")
    deporte = models.ForeignKey(
        Deporte,
        on_delete=models.PROTECT,
        related_name='equipos',
        verbose_name="Deporte"
    )
    ciudad = models.CharField(max_length=100, verbose_name="Ciudad")
    fecha_fundacion = models.DateField(blank=True, null=True, verbose_name="Fecha de Fundación")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Equipo"
        verbose_name_plural = "Equipos"
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.deporte.nombre})"


class Arbitro(models.Model):
    """Modelo para representar un árbitro o juez"""
    NIVELES = [
        ('provincial', 'Provincial'),
        ('nacional', 'Nacional'),
        ('internacional', 'Internacional'),
    ]

    nombre = models.CharField(max_length=100, verbose_name="Nombre")
    apellido = models.CharField(max_length=100, verbose_name="Apellido")
    documento = models.CharField(max_length=20, unique=True, verbose_name="Documento de Identidad")
    deporte = models.ForeignKey(
        Deporte,
        on_delete=models.PROTECT,
        related_name='arbitros',
        verbose_name="Deporte"
    )
    nivel = models.CharField(max_length=20, choices=NIVELES, verbose_name="Nivel / Certificación")
    eventos = models.ManyToManyField(
        Evento,
        through='AsignacionArbitro',
        related_name='arbitros',
        verbose_name="Eventos"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Árbitro"
        verbose_name_plural = "Árbitros"
        ordering = ['apellido', 'nombre']

    def __str__(self):
        return self.nombre_completo

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class AsignacionArbitro(models.Model):
    """Asignación de un árbitro a un evento"""
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, verbose_name="Evento")
    arbitro = models.ForeignKey(Arbitro, on_delete=models.CASCADE, verbose_name="Árbitro")
    fecha_asignacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Asignación")

    class Meta:
        verbose_name = "Asignación de Árbitro"
        verbose_name_plural = "Asignaciones de Árbitros"
        unique_together = ['evento', 'arbitro']
        ordering = ['-fecha_asignacion']

    def __str__(self):
        return f"{self.arbitro.nombre_completo} - {self.evento.nombre}"


class InscripcionEquipo(models.Model):
    evento = models.ForeignKey(
        Evento, on_delete=models.CASCADE, related_name="inscripciones_equipos", verbose_name="Evento"
    )
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name="inscripciones", verbose_name="Equipo")
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inscripciones_equipos",
        verbose_name="Categoría",
    )
    numero_inscripcion = models.CharField(max_length=50, verbose_name="Número de Inscripción")
    fecha_inscripcion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Inscripción")

    class Meta:
        verbose_name = "Inscripción de Equipo"
        verbose_name_plural = "Inscripciones de Equipos"
        ordering = ["-fecha_inscripcion"]
        constraints = [models.UniqueConstraint(fields=["evento", "equipo"], name="equipo_unico_por_evento")]

    def __str__(self) -> str:
        return f"{self.equipo.nombre} - {self.evento.nombre}"
