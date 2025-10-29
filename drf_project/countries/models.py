from django.db import models

# Create your models here.
class Country(models.Model):
    name = models.CharField(max_length=100, unique=True, db_index=True)
    capital = models.CharField(max_length=100, null=True, blank=True)
    region = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    population = models.BigIntegerField()
    currency_code = models.CharField(max_length=10, null=True, blank=True, db_index=True)
    exchange_rate = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    estimated_gdp = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, default=0.0)
    flag_url = models.URLField(max_length=500, null=True, blank=True)
    last_refreshed_at = models.DateTimeField(auto_now=True)

class Status(models.Model):
    last_updated_at = models.DateTimeField(auto_now=True, blank=True)
    total_countries = models.IntegerField(default=0)
    summary_image = models.ImageField(upload_to='summary', null=True, blank=True)


    @classmethod
    def get_instance(cls):
        obj, created = cls.objects.get_or_create(id=1)
        return obj 
    



    def __str__(self):
        return f"{self.total_countries} countries as of {self.last_updated_at}"