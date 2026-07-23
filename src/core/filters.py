"""
DynamicFilterBuilder
====================

A fully OOP/DRY, extensible utility for generating dynamic django-filters.FilterSet classes.

Features:
---------
- Specify fields to include (`fields`), or use all model fields (default)
- Specify fields to exclude (`exclude`)
- Per-field widgets, labels, custom filter overrides, and custom filter methods
- Automatic filter type selection:
    - ChoiceField: dropdown (exact)
    - CharField/TextField: text search (icontains)
    - ForeignKey: dropdown (exact)
    - ForeignKey attribute (e.g. employee__name): text search (icontains)
    - DateField/DateTimeField: date input (exact)
    - Numeric fields: exact match
    - BooleanField: exact match
- Extensible: Subclass and override `filter_for_field` for custom behavior

Usage Examples:
--------------
from utils.dynamic_filter import DynamicFilterBuilder

# 1. All fields, default logic:
DepartmentFilter = DynamicFilterBuilder(Department)

# 2. Only selected fields:
DepartmentFilter = DynamicFilterBuilder(Department, fields=['name', 'status'])

# 3. Exclude fields (shows all except listed):
DepartmentFilter = DynamicFilterBuilder(Department, exclude=['created_at', 'updated_at'])

# 4. With FK attribute text search:
PayrollFilter = DynamicFilterBuilder(Payroll, fields=['employee', 'employee__name', 'status', 'period'])

# 5. Custom widget/labels:
DepartmentFilter = DynamicFilterBuilder(
    Department,
    fields=['name', 'status', 'created_at'],
    widgets={'created_at': forms.DateInput(attrs={'type': 'date'})},
    labels={'created_at': 'Created Date'}
)

# 6. Advanced: override filter, add method, exclude field, label, etc.
CustomFilter = DynamicFilterBuilder(
    MyModel,
    fields=['name', 'status', 'created_at'],
    exclude=['updated_at'],
    widgets={'created_at': forms.DateInput(attrs={'type': 'date'})},
    labels={'status': 'State'},
    field_overrides={'name': django_filters.CharFilter(lookup_expr='startswith')},
    method_overrides={'status': my_custom_filter_method},
)
"""

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Type, Union

import django_filters
from django import forms
from django.core.exceptions import FieldDoesNotExist
from django.db import models


class DynamicFilterBuilder:
    """
    OOP/DRY builder for dynamic Django FilterSets.

    Instantiating this class returns a FilterSet class.
    Example:
        # >>> DepartmentFilter = DynamicFilterBuilder(Department, fields=['name', 'status'])
    """

    def __new__(
            cls,
            model: Type[models.Model],
            fields: Optional[List[str]] = None,
            exclude: Optional[List[str]] = None,
            field_overrides: Optional[Dict[str, django_filters.Filter]] = None,
            widgets: Optional[Dict[str, forms.Widget]] = None,
            labels: Optional[Dict[str, str]] = None,
            method_overrides: Optional[Dict[str, Callable]] = None,
            empty_labels: Optional[Dict[str, str]] = None,
            placeholders: Optional[Dict[str, str]] = None,
    ) -> Type[django_filters.FilterSet]:
        """
        Build and return a FilterSet class for the model.

        Arguments:
        ----------
        model            : Django model class
        fields           : List of field names to filter (if omitted, all model fields)
        exclude          : List of field names to exclude (default: [])
        field_overrides  : Dict mapping field names to custom filter instances
        widgets          : Dict mapping field names to custom widgets
        labels           : Dict mapping field names to custom labels
        method_overrides : Dict mapping field names to custom filter methods
        empty_labels     : Dict mapping field names to custom empty labels for choice fields
        placeholders     : Dict mapping field names to custom placeholder text
        """
        self = super().__new__(cls)
        self.model = model
        self.fields = fields
        self.exclude = set(exclude or [])
        self.field_overrides = field_overrides or {}
        self.widgets = widgets or {}
        self.labels = labels or {}
        self.method_overrides = method_overrides or {}
        self.empty_labels = empty_labels or {}
        self.placeholders = placeholders or {}

        # If fields not provided, use all editable/non-auto fields except excluded
        if self.fields is None:
            fields_to_use = [
                f.name for f in self.model._meta.fields
                if not f.auto_created and f.editable and f.name not in self.exclude
                   and not isinstance(f, (models.ImageField, models.FileField))
            ]
        else:
            all_image_fields = {f.name for f in self.model._meta.fields
                                if isinstance(f, (models.ImageField, models.FileField))}
            fields_to_use = [f for f in self.fields
                             if f not in self.exclude and f not in all_image_fields]

        # Dynamic FilterSet class
        builder = self  # for extensibility

        class DynamicFilterSet(django_filters.FilterSet):
            """Dynamically generated FilterSet class."""

            class Meta:
                model = builder.model
                fields = fields_to_use

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                # Apply placeholders and empty labels after form initialization
                for field_name, field in self.form.fields.items():
                    field_title = field.label or field_name.replace('_', ' ').title()

                    # Apply placeholder for text inputs
                    if isinstance(field.widget, forms.TextInput):
                        placeholder = builder.placeholders.get(field_name, f"Enter {field_title}")
                        field.widget.attrs['placeholder'] = placeholder

                    # Apply placeholder for number inputs
                    elif isinstance(field.widget, forms.NumberInput):
                        placeholder = builder.placeholders.get(field_name, f"Enter {field_title}")
                        field.widget.attrs['placeholder'] = placeholder

                    # Apply empty label for select fields (including Boolean filters)
                    if isinstance(field.widget, forms.Select):
                        # For normal select fields that have an empty_label attribute
                        if hasattr(field, 'empty_label'):
                            empty_label = builder.empty_labels.get(field_name, f"Select {field_title}")
                            field.empty_label = empty_label

        for field_name in fields_to_use:
            # Skip if already defined
            if hasattr(DynamicFilterSet, field_name):
                continue

            # Custom override
            if field_name in builder.field_overrides:
                setattr(DynamicFilterSet, field_name, builder.field_overrides[field_name])
                continue

            # Try direct model field lookup
            field_obj = None
            try:
                field_obj = builder.get_field_object(field_name)
            except (FieldDoesNotExist, ValueError):
                # If we can't resolve the field, skip it
                continue

            filter_args = {}

            # Apply custom label if provided
            if field_name in builder.labels:
                filter_args['label'] = builder.labels[field_name]

            # Apply method override if provided
            if field_name in builder.method_overrides:
                filter_args['method'] = builder.method_overrides[field_name]

            # Use the builder's filter_for_field for extensibility
            filter_cls, lookup_expr, extra_args = builder.filter_for_field(field_obj, field_name)
            filter_args.update(extra_args)

            # Apply custom widget if provided - do this after filter_for_field so it overrides defaults
            if field_name in builder.widgets:
                widget = builder.widgets[field_name]
                # If it's a text input widget and we have a placeholder, preserve it
                if isinstance(widget, forms.TextInput) and field_name in builder.placeholders:
                    widget.attrs['placeholder'] = builder.placeholders[field_name]
                filter_args['widget'] = widget
            # If no custom widget but we have a placeholder, make sure it's applied
            elif field_name in builder.placeholders and 'widget' in filter_args:
                if isinstance(filter_args['widget'], (forms.TextInput, forms.NumberInput)):
                    filter_args['widget'].attrs['placeholder'] = builder.placeholders[field_name]

            # Apply empty label for choice fields
            if field_name in builder.empty_labels and issubclass(filter_cls, (
                    django_filters.ChoiceFilter, django_filters.ModelChoiceFilter)):
                filter_args['empty_label'] = builder.empty_labels[field_name]

            # Add filter to class
            setattr(DynamicFilterSet, field_name, filter_cls(
                field_name=field_name, lookup_expr=lookup_expr, **filter_args
            ))

        return DynamicFilterSet

    def get_field_object(self, field_name: str) -> models.Field:
        """
        Retrieve a field object by name, supporting nested relationships.

        Arguments:
        ----------
        field_name : Field name, can include relationships using double underscore notation

        Returns:
        --------
        Django model field object

        Raises:
        -------
        FieldDoesNotExist: If the field doesn't exist on the model
        ValueError: If the relationship path is invalid
        """
        if "__" not in field_name:
            return self.model._meta.get_field(field_name)

        # Handle related fields (field__related_field__other_field)
        parts = field_name.split("__")
        current_model = self.model

        # Follow the relationship chain
        for i, part in enumerate(parts[:-1]):
            field = current_model._meta.get_field(part)

            # For ForeignKey, ManyToMany, or OneToOne fields
            if hasattr(field, 'related_model'):
                current_model = field.related_model
            else:
                raise ValueError(f"Field '{part}' in path '{field_name}' is not a relation field")

        # Get the final field
        return current_model._meta.get_field(parts[-1])

    @staticmethod
    def filter_for_field(
            field_obj: models.Field, field_name: str
    ) -> Tuple[Type[django_filters.Filter], str, Dict[str, Any]]:
        """
        Determine the appropriate filter class and lookup type for a field.

        This method can be overridden in subclasses for custom behavior.

        Arguments:
        ----------
        field_obj  : Django model field object
        field_name : Name of the field (may include relations)

        Returns:
        --------
        Tuple of (filter_class, lookup_expr, extra_args_dict)
        """
        extra_args = {}
        field_title = field_obj.verbose_name.title()

        # Choice fields get dropdown filters
        if isinstance(field_obj, models.CharField) and field_obj.choices:
            return django_filters.ChoiceFilter, 'exact', {
                'choices': field_obj.choices,
                'empty_label': f"Select {field_title}"  # Default empty label
            }

        # Text fields get case-insensitive contains filters
        elif isinstance(field_obj, (models.CharField, models.TextField)):
            placeholder = f"Enter {field_title}"
            extra_args['widget'] = forms.TextInput(attrs={"placeholder": placeholder})
            return django_filters.CharFilter, 'icontains', extra_args

        # Boolean fields get boolean filters
        elif isinstance(field_obj, models.BooleanField):
            return django_filters.BooleanFilter, 'exact', {}  # Empty label will be handled in __init__

        # Number fields get number filters
        elif isinstance(field_obj, (models.DecimalField, models.FloatField, models.IntegerField)):
            placeholder = f"Enter {field_title}"
            extra_args['widget'] = forms.NumberInput(attrs={"placeholder": placeholder})
            return django_filters.NumberFilter, 'exact', extra_args

        # Date fields get date filters
        elif isinstance(field_obj, models.DateField):
            extra_args['widget'] = forms.DateInput(attrs={'type': 'date'})
            return django_filters.DateFilter, 'exact', extra_args

        # DateTime fields get datetime filters
        elif isinstance(field_obj, models.DateTimeField):
            extra_args['widget'] = forms.DateTimeInput(attrs={'type': 'datetime-local'})
            return django_filters.DateTimeFilter, 'exact', extra_args

        # Foreign keys get model choice filters
        elif isinstance(field_obj, models.ForeignKey):
            return django_filters.ModelChoiceFilter, 'exact', {
                'queryset': field_obj.related_model.objects.all(),
                'empty_label': f"Select {field_title}"  # Default empty label
            }

        # Default case - use text search
        else:
            placeholder = f"Enter {field_title}"
            extra_args['widget'] = forms.TextInput(attrs={"placeholder": placeholder})
            return django_filters.CharFilter, 'icontains', extra_args
