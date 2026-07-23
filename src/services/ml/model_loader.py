import os
import joblib
import json
from django.conf import settings
from .models import ModelArtifact, TrainingLog


def load_notebook_models(notebook_type='all'):
    """
    Load models from notebooks into database
    notebook_type: 'all', 'pca_lda', 'classification', 'regression', 'rl'
    """
    model_dir = os.path.join(settings.BASE_DIR, 'models')
    results = []

    # Define what each notebook saves
    notebook_models = {
        '02_pca_lda': [
            {
                'model_type': 'scaler',
                'file': 'scaler.pkl',
                'metrics': {'note': 'StandardScaler from PCA/LDA notebook'}
            },
            {
                'model_type': 'pca',
                'file': 'pca_model.pkl',
                'metrics': {'note': 'PCA from notebook 02'}
            },
            {
                'model_type': 'lda',
                'file': 'lda_model.pkl',
                'metrics': {'note': 'LDA from notebook 02'}
            },
            {
                'model_type': 'classifier_raw',
                'file': 'logistic_model.pkl',
                'metrics': {'note': 'Logistic Regression on raw features'}
            },
        ],
        '03_classification': [
            {
                'model_type': 'classifier_nn',
                'file': 'neural_network_classifier.pkl',
                'metrics': {'note': 'Neural Network classifier'}
            },
            {
                'model_type': 'classifier_rf',
                'file': 'random_forest_classifier.pkl',
                'metrics': {'note': 'Random Forest classifier'}
            },
        ],
        '04_regression': [
            {
                'model_type': 'regressor_linear',
                'file': 'regression_model.pkl',
                'metrics': {'note': 'Linear Regression model'}
            },
            {
                'model_type': 'regressor_nn',
                'file': 'regression_nn_model.pkl',
                'metrics': {'note': 'Neural Network Regressor'}
            },
        ],
        '05_rl': [
            {
                'model_type': 'q_learning',
                'file': 'q_learning_model.pkl',
                'metrics': {'note': 'Q-Learning agent'}
            },
            {
                'model_type': 'dqn',
                'file': 'dqn_model.pth',
                'metrics': {'note': 'DQN agent'}
            },
        ]
    }

    if notebook_type != 'all':
        notebook_models = {notebook_type: notebook_models[notebook_type]}

    for notebook, models in notebook_models.items():
        for model_data in models:
            file_path = os.path.join(model_dir, model_data['file'])
            if os.path.exists(file_path):
                # Create or update ModelArtifact
                obj, created = ModelArtifact.objects.get_or_create(
                    model_type=model_data['model_type'],
                    defaults={
                        'model_file': f'models/{model_data["file"]}',
                        'version': '1.0',
                        'metrics': model_data['metrics'],
                        'is_active': True,
                        'is_pre_trained': True,
                        'notebook_source': notebook
                    }
                )
                results.append({
                    'model': model_data['model_type'],
                    'file': model_data['file'],
                    'created': created,
                    'status': 'loaded'
                })

    return results


def get_model_metrics_summary():
    """Get summary of all loaded models"""
    models = ModelArtifact.objects.filter(is_active=True)
    summary = {
        'total': models.count(),
        'by_type': {},
        'pre_trained': models.filter(is_pre_trained=True).count(),
        'active': models.filter(is_active=True).count(),
    }

    for model in models:
        model_type = model.get_model_type_display()
        if model_type not in summary['by_type']:
            summary['by_type'][model_type] = 0
        summary['by_type'][model_type] += 1

    return summary