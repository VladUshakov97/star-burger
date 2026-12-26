from django.db import models
from django.utils import timezone


class Place(models.Model):
	address = models.CharField(
		max_length=200, unique=True
	)
	latitude = models.FloatField(
		verbose_name='Широта',
		blank=True,
		null=True
	)
	longitude = models.FloatField(
		verbose_name='Долгота',
		blank=True,
		null=True
	)
	fetched_at = models.DateTimeField(
		default=timezone.now
	)