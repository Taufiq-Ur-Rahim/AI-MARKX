# src/services/ml/urls.py
from django.urls import path
from . import views

app_name = "ml"

urlpatterns = [
    # Dashboard
    path('ml/dashboard/', views.dashboard, name='dashboard'),

    # Data Management
    path('ml/upload/', views.upload_dataset, name='upload'),
    path('ml/customers/', views.customers_list, name='customers'),
    path('ml/customers/<str:customer_id>/', views.customer_detail, name='customer_detail'),
    path('ml/customers/<str:customer_id>/predict/', views.customer_predict, name='customer_predict'),

    # Analysis
    path('ml/pca-lda/', views.pca_lda_results, name='pca_lda_results'),
    path('ml/run-pca-lda/', views.run_pca_lda, name='run_pca_lda'),

    # Models
    path('ml/models/', views.models_view, name='models'),
    path('ml/train-classifier/', views.train_classifier, name='train_classifier'),
    path('ml/train-regressor/', views.train_regressor, name='train_regressor'),

    # RL
    path('ml/rl-dashboard/', views.rl_dashboard, name='rl_dashboard'),
    path('ml/train-rl/', views.train_rl, name='train_rl'),

    # Reports
    path('ml/reports/', views.reports, name='reports'),
]