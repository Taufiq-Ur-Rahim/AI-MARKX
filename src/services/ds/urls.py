from django.urls import path
from . import views

app_name = "ds"

urlpatterns = [
    path("ds/", views.dashboard, name="dashboard"),
    path("ds/wrangling/", views.wrangling, name="wrangling"),
    path("ds/eda/", views.eda, name="eda"),
    path("ds/preprocessing/", views.preprocessing, name="preprocessing"),
    path("ds/classification/", views.classification, name="classification"),
    path("ds/regression/", views.regression, name="regression"),
]
