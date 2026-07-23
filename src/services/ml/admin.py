from django.contrib import admin
from .models import *

admin.site.register(ModelArtifact)
admin.site.register(MLPrediction)
admin.site.register(Customer)
admin.site.register(TrainingLog)
