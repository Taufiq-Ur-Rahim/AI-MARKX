from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Customer(models.Model):
    """Customer data from Online Retail dataset - Matches notebook output"""
    customer_id = models.CharField(max_length=50, unique=True, db_index=True)

    # RFM Features (from notebook)
    recency = models.IntegerField(help_text="Days since last purchase")
    frequency = models.IntegerField(help_text="Number of transactions")
    monetary = models.FloatField(help_text="Total spend")

    # Additional features (from notebook)
    product_diversity = models.IntegerField(help_text="Unique products purchased")
    avg_spend = models.FloatField(help_text="Average spend per transaction")

    # Category spend percentages (from notebook)
    homeware_pct = models.FloatField(default=0, help_text="Homeware percentage of total spend")
    stationery_pct = models.FloatField(default=0, help_text="Stationery percentage of total spend")
    gadgets_pct = models.FloatField(default=0, help_text="Gadgets percentage of total spend")
    decorations_pct = models.FloatField(default=0, help_text="Decorations percentage of total spend")
    kitchenware_pct = models.FloatField(default=0, help_text="Kitchenware percentage of total spend")
    other_pct = models.FloatField(default=0, help_text="Other category percentage of total spend")

    # Target labels (from notebook - threshold 80th percentile)
    is_high_value = models.BooleanField(
        default=False,
        help_text="Top 20% by monetary value (80th percentile threshold)"
    )

    # PCA/LDA components (from notebook)
    pc1 = models.FloatField(null=True, blank=True, help_text="First principal component")
    pc2 = models.FloatField(null=True, blank=True, help_text="Second principal component")
    lda_1 = models.FloatField(null=True, blank=True, help_text="First LDA component")

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ml_customers'
        ordering = ['-monetary']

    def __str__(self):
        return f"Customer {self.customer_id} - ${self.monetary:,.2f}"


class ModelArtifact(models.Model):
    """Store trained ML models - Updated to match notebook outputs"""

    MODEL_TYPES = [
        # From notebook 02 - PCA/LDA
        ('scaler', 'Standard Scaler'),
        ('pca', 'PCA Model'),
        ('lda', 'LDA Model'),

        # From notebook 03 - Classification
        ('classifier_raw', 'Logistic Regression (Raw Features)'),
        ('classifier_pca', 'Logistic Regression (PCA Features)'),
        ('classifier_lda', 'Logistic Regression (LDA Features)'),
        ('classifier_nn', 'Neural Network Classifier'),
        ('classifier_rf', 'Random Forest Classifier'),

        # From notebook 04 - Regression
        ('regressor_linear', 'Linear Regression'),
        ('regressor_nn', 'Neural Network Regressor'),
        ('regressor_rf', 'Random Forest Regressor'),

        # From notebook 05 - RL
        ('q_learning', 'Q-Learning Agent'),
        ('dqn', 'DQN Agent'),
    ]

    model_type = models.CharField(max_length=30, choices=MODEL_TYPES)
    model_file = models.FileField(upload_to='models/', help_text="Path to saved model file")
    version = models.CharField(max_length=20, default='1.0', help_text="Model version")

    # Metrics field - expanded to match notebook outputs
    metrics = models.JSONField(
        default=dict,
        help_text="Model performance metrics and configuration"
    )

    # Training metadata
    training_date = models.DateTimeField(null=True, blank=True, help_text="When the model was trained")
    training_data_shape = models.JSONField(
        null=True, blank=True,
        help_text="Shape of training data: [samples, features]"
    )
    feature_names = models.JSONField(
        null=True, blank=True,
        help_text="List of feature names used for training"
    )

    # Status
    is_active = models.BooleanField(default=True, help_text="Is this model currently active?")
    is_pre_trained = models.BooleanField(
        default=False,
        help_text="Was this model pre-trained from notebook?"
    )

    # Notebook reference
    notebook_source = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Notebook file name if pre-trained"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ml_model_artifacts'
        ordering = ['-created_at']

    def __str__(self):
        status = "✓" if self.is_active else "✗"
        pre = "📓 " if self.is_pre_trained else ""
        return f"{status} {pre}{self.get_model_type_display()} v{self.version}"


class MLPrediction(models.Model):
    """Store predictions for each customer - Updated"""

    ACTION_CHOICES = [
        (0, 'No Action'),
        (1, '10% Discount'),
        (2, 'Free Trial'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='predictions'
    )

    # Classification predictions (from notebook 03)
    predicted_class = models.BooleanField(
        default=False,
        help_text="Predicted high-value status"
    )
    confidence_score = models.FloatField(
        default=0.0,
        help_text="Prediction confidence (0-1)"
    )

    # Probability scores for each class
    probability_low = models.FloatField(
        default=0.0,
        help_text="Probability of low-value class"
    )
    probability_high = models.FloatField(
        default=0.0,
        help_text="Probability of high-value class"
    )

    # Regression predictions (from notebook 04)
    predicted_spend = models.FloatField(
        default=0.0,
        help_text="Predicted next quarter spend"
    )
    spend_confidence = models.FloatField(
        default=0.0,
        help_text="Confidence in spend prediction (R² based)"
    )

    # RL predictions (from notebook 05)
    action_taken = models.IntegerField(
        choices=ACTION_CHOICES,
        default=0,
        help_text="Recommended action for customer"
    )
    q_values = models.JSONField(
        default=list,
        help_text="[Q0, Q1, Q2] values for each action"
    )
    expected_reward = models.FloatField(
        default=0.0,
        help_text="Expected net profit from action"
    )

    # Which models were used
    classifier_model = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Which classifier model was used"
    )
    regressor_model = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Which regressor model was used"
    )
    rl_model = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Which RL model was used"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ml_predictions'
        ordering = ['-created_at']

    def __str__(self):
        return f"Prediction for {self.customer.customer_id} - Class: {self.predicted_class}"


class TrainingLog(models.Model):
    """Log training runs - Useful for tracking notebook outputs"""

    NOTEBOOKS = [
        ('01_data_preprocessing', 'Data Preprocessing'),
        ('02_pca_lda', 'PCA & LDA Analysis'),
        ('03_classification', 'Classification'),
        ('04_regression', 'Regression'),
        ('05_reinforcement_learning', 'Reinforcement Learning'),
    ]

    notebook_name = models.CharField(max_length=50, choices=NOTEBOOKS)
    execution_date = models.DateTimeField(auto_now_add=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('success', 'Success'),
            ('failed', 'Failed'),
            ('running', 'Running'),
            ('pending', 'Pending'),
        ],
        default='pending'
    )
    message = models.TextField(blank=True, null=True)

    # Output metadata
    models_created = models.JSONField(default=list, help_text="List of models created")
    data_shape = models.JSONField(null=True, blank=True, help_text="Data shape info")
    metrics_summary = models.JSONField(default=dict, help_text="Summary of key metrics")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ml_training_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_notebook_name_display()} - {self.status} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"