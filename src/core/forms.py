"""
DynamicFormBuilder
========================

A utility class for dynamically building Django ModelForms with Crispy Forms integration.
Simplifies form creation with automatic layouts, field configurations, and responsive designs.

Features:
---------
- Specify fields to include (list, tuple, or "__all__")
- Exclude specific fields with the `exclude` parameter
- Configure per-field widgets, placeholders, labels, and column layouts
- Automatic Bootstrap-compatible crispy layout generation
- Smart defaults for placeholders, empty labels, and help texts
- HTML5 widgets and input formats for Date, DateTime, and Time fields
- Extensible through subclassing for custom validation and save logic

Author: Saqib-DevSecOps
"""

from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column
from django.utils.text import capfirst
from smart_selects.form_fields import ChainedModelChoiceField


class DynamicFormBuilder:
    """
    Factory class that creates and returns customized Django ModelForm classes with Crispy Forms support.

    Usage:
        # Basic usage with all fields
        DepartmentForm = DynamicFormBuilder(Department)

        # Selected fields only
        DepartmentForm = DynamicFormBuilder(Department, fields=['name', 'status'])

        # Custom configuration
        DepartmentForm = DynamicFormBuilder(
            Department,
            fields=['name', 'status'],
            widgets={'status': forms.Select(attrs={'class': 'custom-select'})},
            placeholders={'name': 'Enter department name'},
            column_classes={'name': 'col-md-6', 'status': 'col-md-6'},
        )
    """

    def __new__(
            cls,
            model,
            fields='__all__',
            exclude=None,
            widgets=None,
            placeholders=None,
            column_classes=None,
            empty_labels=None,
            enable_help_texts=True,
            form_class='row g-3',
            label_class='form-label',
            user=None,
            queryset_overrides=None,
    ):
        """
        Build and return a crispy ModelForm class for the specified model.

        Args:
            model (Model): Django model class
            fields (list|tuple|str): Field names to include or "__all__" (default: "__all__")
            exclude (list): Field names to exclude from the form (default: None)
            widgets (dict): Field name to widget mappings (default: None)
            placeholders (dict): Field name to placeholder text mappings (default: None)
            column_classes (dict): Field name to Bootstrap column class mappings (default: None)
            empty_labels (dict): Field name to empty label text for select fields (default: None)
            enable_help_texts (bool): Whether to display help texts (default: True)
            form_class (str): CSS class for the form element (default: "row g-3")
            label_class (str): CSS class for label elements (default: "form-label")

        Returns:
            type: A Django ModelForm subclass with crispy forms integration
        """
        # Initialize builder instance
        self = super().__new__(cls)
        self.model = model
        self.fields = fields
        self.exclude = exclude or []
        self.widgets = widgets or {}
        self.placeholders = placeholders or {}
        self.column_classes = column_classes or {}
        self.empty_labels = empty_labels or {}
        self.enable_help_texts = enable_help_texts
        self.form_class = form_class
        self.label_class = label_class
        self.user = user
        self.queryset_overrides = queryset_overrides or {}

        model_name = model._meta.verbose_name.title()

        # Define Meta class for the ModelForm
        class DynamicMeta:
            model = self.model
            fields = self.fields
            exclude = self.exclude

        builder = self

        class BaseDynamicForm(forms.ModelForm):
            """
            Dynamically generated ModelForm with crispy forms integration.

            Features:
            - Automatic layout configuration
            - Smart field defaults
            - Responsive Bootstrap grid layout
            """
            Meta = DynamicMeta

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._configure_fields()
                self._setup_crispy_layout()

            def _configure_fields(self):
                """Configure individual field attributes and widgets."""
                for field_name, field in self.fields.items():
                    verbose_field = field_name.replace("_", " ")

                    # Disable help texts if requested
                    if not builder.enable_help_texts:
                        field.help_text = ''

                    # Placeholder for text fields
                    if isinstance(field.widget, (forms.TextInput, forms.Textarea)):
                        placeholder = (
                                builder.placeholders.get(field_name)
                                or f"Enter {model_name} {verbose_field}"
                        )
                        field.widget.attrs['placeholder'] = placeholder

                    # Configure datetime widgets
                    self._configure_datetime_field(field_name, field)

                    # Custom widget overrides
                    if field_name in builder.widgets:
                        field.widget = builder.widgets[field_name]

                    # --------------------------
                    # Generic dynamic queryset filtering (added)
                    # --------------------------
                    if isinstance(field, forms.ModelChoiceField) and field_name in getattr(builder,'queryset_overrides', {}):
                        if field_name in builder.queryset_overrides:
                            override = builder.queryset_overrides[field_name]
                            if callable(override):
                                field.queryset = override(getattr(builder, 'user', None))
                            else:
                                field.queryset = override

            def _configure_datetime_field(self, field_name, field):
                """Configure date and time fields with HTML5 widgets."""
                if isinstance(field, forms.DateTimeField):
                    field.widget = forms.DateTimeInput(
                        attrs={'type': 'datetime-local', 'class': 'form-control'},
                        format='%Y-%m-%dT%H:%M'
                    )
                    field.input_formats = [
                        '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M',
                        '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'
                    ]
                elif isinstance(field, forms.DateField):
                    field.widget = forms.DateInput(
                        attrs={'type': 'date', 'class': 'form-control'},
                        format='%Y-%m-%d'
                    )
                    field.input_formats = ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y']
                elif isinstance(field, forms.TimeField):
                    field.widget = forms.TimeInput(
                        attrs={'type': 'time', 'class': 'form-control'},
                        format='%H:%M'
                    )
                    field.input_formats = ['%H:%M:%S', '%H:%M']

            def _setup_crispy_layout(self):
                """Set up the crispy forms helper and layout."""
                self.helper = FormHelper()
                self.helper.form_class = builder.form_class
                self.helper.label_class = builder.label_class

                # Create responsive column layout
                self.helper.layout = Layout(
                    Row(
                        *[
                            Column(
                                field_name,
                                css_class=builder.column_classes.get(field_name, 'col-md-12')
                            )
                            for field_name in self.fields
                        ]
                    )
                )

            def clean(self):
                """
                Validate form data, particularly date/time fields.

                If the builder has a custom clean method, it will be called.
                """
                cleaned_data = super().clean()

                # Validate date/time fields
                for field_name, field in self.fields.items():
                    if isinstance(field, (forms.DateTimeField, forms.DateField, forms.TimeField)):
                        value = cleaned_data.get(field_name)
                        if value and isinstance(value, str):
                            try:
                                # Field validation happens automatically in Django,
                                # but we can add additional validation here if needed
                                pass
                            except ValueError:
                                self.add_error(
                                    field_name,
                                    f'Invalid {field_name.replace("_", " ")} format.'
                                )

                # Call custom clean method from builder if available
                if hasattr(builder, 'clean') and builder.clean != DynamicFormBuilder.clean:
                    cleaned_data = builder.clean(self)

                return cleaned_data

            def save(self, commit=True):
                """
                Save the form instance.

                If the builder has a custom save method, it will be called.

                Args:
                    commit (bool): Whether to commit the save to the database

                Returns:
                    Model: The saved model instance
                """
                instance = super().save(commit=False)

                # Call custom save method from builder if available
                if hasattr(builder, 'save') and builder.save != DynamicFormBuilder.save:
                    instance = builder.clean(self, commit=False)

                if commit:
                    instance.save()
                    self.save_m2m()

                return instance

        return BaseDynamicForm
