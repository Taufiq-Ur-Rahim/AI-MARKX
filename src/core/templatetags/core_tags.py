from datetime import datetime, timedelta
from django.db import models
from django import template
from django.urls import reverse
import re

register = template.Library()


@register.simple_tag
def relative_url(value, field_name, urlencode=None):
    url = '?{}={}'.format(field_name, value)
    if urlencode:
        querystring = urlencode.split('&')
        filtered_querystring = filter(lambda p: p.split('=')[0] != field_name, querystring)
        encoded_querystring = '&'.join(filtered_querystring)
        url = '{}&{}'.format(url, encoded_querystring)
    return url


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.inclusion_tag('include/model_form_create.html')
def model_form_create(action_url, form, obj):
    action_url = reverse(action_url)
    return {
        'form': form,
        'action_url': action_url,
        'obj': obj
    }


@register.inclusion_tag('include/model_form_create.html')
def model_form_create_detail(action_url, form, obj):
    """
    Same as `model_form_create`, but expects `action_url` to be a full URL, not a view name.
    """
    return {
        'form': form,
        'action_url': action_url,  # already a resolved URL
        'obj': obj
    }


@register.inclusion_tag('include/model_form_detail.html')
def model_form_detail(action_url, instance):
    action_url = reverse(action_url, kwargs={'pk': instance.pk})
    return {
        'action_url': action_url,
        'instance_id': instance.pk,
        'instance_model_name': instance._meta.model_name,
        'instance': instance,
    }


@register.inclusion_tag('include/model_form_update.html')
def model_form_update(action_url, instance, form):
    action_url = reverse(action_url, kwargs={'pk': instance.pk})
    return {
        'form': form,
        'action_url': action_url,
        'instance_id': instance.pk,
        'instance_model_name': instance._meta.model_name,
    }


@register.inclusion_tag('include/model_form_detail.html')
def model_form_detail(action_url, instance):
    action_url = reverse(action_url, kwargs={'pk': instance.pk})
    return {
        'action_url': action_url,
        'instance_id': instance.pk,
        'instance_model_name': instance._meta.model_name,
        'instance': instance,
    }


@register.inclusion_tag('include/model_form_delete.html')
def model_form_delete(action_url, instance, instance_id):
    action_url = reverse(action_url, kwargs={'pk': instance_id})
    return {
        'instance': instance,
        'action_url': action_url,
        'instance_id': instance_id,
    }


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def get_field_value(obj, field_name):
    """
    Given an object and field name, return the value of that field.
    If it's a related field, try to fetch its string representation.
    If it's a DateTimeField, format it to only show the date.
    """
    try:
        field_value = getattr(obj, field_name)

        # If it's a DateTimeField, format it to show only the date
        if isinstance(field_value, datetime):
            return field_value.date()  # Returns only the date part

        # If the field is a ForeignKey or a related field, try to return its string representation
        if field_value is not None and hasattr(field_value, '__str__'):
            return str(field_value)

        return field_value
    except AttributeError:
        return None


@register.filter
def format_field_name(value):
    """Format field names to be capitalized and space-separated."""
    # Convert snake_case to space-separated words and capitalize first letter
    value = re.sub(r'(_|\b)([a-zA-Z])', lambda m: ' ' + m.group(2).upper(), value).strip()
    return value


@register.filter
def action_urls_for(obj, user):
    return obj.get_action_urls(user)


@register.filter
def create_action_url_for(model_class, user):
    """Returns appropriate create URL based on modal preference"""
    action_urls = model_class.get_action_urls(user)
    # Return modal_create if using modals, otherwise create
    if action_urls.get('use_modal_create', True):
        return action_urls.get("modal_create")
    return action_urls.get("create")


@register.filter
def get_verbose_name(model_class):
    return model_class._meta.verbose_name.title()


@register.filter
def get_list_url(model_class, user):
    """
    Reversed: True
    Returns the list URL for the given model class based on its action URLs.
    """
    action_urls = model_class.get_action_urls(user)
    return reverse(action_urls.get("list")) if action_urls.get('list') else '#'


@register.filter
def get_create_url(model_class, user):
    """
    Reversed: False
    Returns the creation URL for the given model class based on its action URLs.
    """
    action_urls = model_class.get_action_urls(user)
    return action_urls.get("create", '#')


@register.filter
def get_model_name(model_class):
    """
    Get Model Name From Model Class
    """
    return model_class._meta.model_name


@register.filter
def get_field_display_value(instance, field_name):
    display_method = f'get_{field_name}_display'
    if hasattr(instance, display_method):
        return getattr(instance, display_method)()
    value = getattr(instance, field_name, '-')
    return value if value is not None else ''


@register.filter
def get_long_text_fields(instance):
    """
    Returns a list of field names that are TextFields on the instance's model.
    """
    if not instance:
        return []

    model = instance.__class__
    long_fields = [
        field.name
        for field in model._meta.get_fields()
        if isinstance(field, models.TextField)
    ]
    return long_fields


@register.filter
def get_field_type(instance, field_name):
    try:
        return instance._meta.get_field(field_name).get_internal_type()
    except Exception:
        return ''


@register.filter
def image_or_placeholder(image, placeholder=None):
    if image:
        return image.url

    if placeholder:
        return f"https://placehold.co/{placeholder}"
    return "https://placehold.co/100"


@register.filter
def multiply(value, arg):
    return value * arg


@register.filter
def add_days(date, days):
    return date + timedelta(days=days)


@register.filter
def get_badge(value):
    if value is None:
        return f'<span class="badge rounded-pill bg-secondary text-white">None</span>'

    value_str = str(value).strip()
    value_lower = value_str.lower()

    # Warning/Yellow statuses - Needs attention, in progress
    warning_statuses = [
        # General
        'pending', 'applied', 'processing', 'in_progress', 'in progress', 'in-review',
        'under review', 'waiting', 'queued', 'scheduled', 'draft', 'on_hold', 'on hold',
        'partially', 'partial', 'awaiting', 'pending_approval', 'pending approval',
        'submitted', 'initial', 'staged', 'processing', 'pending_verification',

        # E-commerce
        'pre_order', 'pre order', 'backorder', 'awaiting_stock', 'awaiting stock',
        'payment_pending', 'payment pending', 'order_processing', 'order processing',
        'awaiting_fulfillment', 'awaiting fulfillment', 'awaiting_shipment',

        # Project Management
        'planning', 'in_planning', 'estimation', 'scoping', 'requirements',
        'in_development', 'development', 'testing', 'design', 'documentation',
        'needs_review', 'needs review', 'code_review',

        # Financial
        'pending_clearance', 'pending clearance', 'hold', 'review_required',
        'authorized', 'pre_auth', 'estimated', 'pending_settlement',

        # Support/Ticketing
        'in_triage', 'assigned', 'investigating', 'work_in_progress',

        # Content Management
        'unpublished', 'scheduled', 'needs_approval', 'draft_version'
    ]

    # Success/Green statuses - Positive completion
    success_statuses = [
        # General
        'completed', 'success', 'approved', 'paid', 'card', 'active', 'completed',
        'resolved', 'items', 'verified', 'confirmed', 'accepted', 'published',
        'live', 'running', 'fulfilled', 'delivered', 'shipped', 'installed',
        'valid', 'successful', 'done', 'finished', 'closed', 'won', 'passed',
        'connected', 'enabled', 'available', 'healthy', 'stable',

        # E-commerce
        'in_stock', 'available', 'shipped', 'delivered', 'confirmed', 'fulfilled',
        'completed', 'paid', 'settled', 'in_stock', 'active_listing',

        # Project Management
        'deployed', 'launched', 'released', 'completed', 'accepted', 'delivered',
        'verified', 'approved', 'signed_off',

        # Financial
        'cleared', 'settled', 'posted', 'reconciled', 'paid', 'completed',
        'confirmed', 'verified_transaction',

        # User Management
        'verified', 'active', 'premium', 'vip', 'authenticated', 'registered',

        # System/Technical
        'online', 'up', 'running', 'healthy', 'synced', 'connected'
    ]

    # Danger/Red statuses - Errors, failures, negative states
    danger_statuses = [
        # General
        'cancel', 'cancelled', 'unpaid', 'failed', 'banned', 'rejected', 'order',
        'declined', 'denied', 'expired', 'suspended', 'terminated', 'blocked',
        'invalid', 'error', 'lost', 'refunded', 'chargeback', 'fraud', 'deleted',
        'removed', 'void', 'overdue', 'default', 'critical', 'fatal', 'corrupt',

        # E-commerce
        'out_of_stock', 'out of stock', 'discontinued', 'returned', 'refunded',
        'cancelled', 'payment_failed', 'payment failed', 'fraudulent',

        # Project Management
        'blocked', 'cancelled', 'postponed', 'failed', 'rejected', 'abandoned',

        # Financial
        'disputed', 'reversed', 'nsf', 'overdrawn', 'declined', 'failed',
        'chargeback', 'fraud', 'overdue',

        # User Management
        'suspended', 'banned', 'inactive', 'locked', 'compromised',

        # System/Technical
        'offline', 'down', 'error', 'failed', 'corrupt', 'broken', 'disconnected'
    ]

    # Info/Blue statuses - Informational, intermediate states
    info_statuses = [
        # General
        'new', 'info', 'information', 'notice', 'pending_payment', 'pending payment',
        'awaiting_payment', 'awaiting payment', 'shipping', 'in_transit', 'in transit',
        'processing_payment', 'processing payment', 'review', 'needs_review',
        'needs review', 'updated', 'modified', 'changed', 'notified',

        # E-commerce
        'reserved', 'allocated', 'preorder', 'backordered', 'partially_shipped',

        # Project Management
        'feedback', 'review', 'qa', 'quality_assurance', 'user_acceptance',

        # System
        'maintenance', 'updating', 'syncing', 'backup', 'migrating'
    ]

    # Primary/Blue statuses - Main/default states
    primary_statuses = [
        'primary', 'main', 'default', 'standard', 'normal', 'regular',
        'featured', 'promoted', 'highlighted', 'popular', 'trending',
        'current', 'latest', 'new', 'fresh', 'basic', 'essential'
    ]

    # Secondary/Gray statuses - Inactive, historical, less important
    secondary_statuses = [
        'archived', 'historical', 'old', 'inactive', 'disabled', 'hidden',
        'dormant', 'legacy', 'deprecated', 'obsolete', 'backup', 'template',
        'readonly', 'read_only', 'expired', 'completed_old', 'historical_data',
        'guest', 'anonymous', 'temporary', 'test', 'demo', 'sample'
    ]

    # Light/Default - Neutral states
    light_statuses = [
        'unknown', 'not_set', 'not set', 'null', 'undefined', 'other',
        'misc', 'miscellaneous', 'custom', 'user_defined'
    ]

    # Check each category
    if value_lower in [s.lower() for s in warning_statuses]:
        return f'<span class="badge rounded-pill bg-warning text-dark">{value_str}</span>'
    elif value_lower in [s.lower() for s in success_statuses]:
        return f'<span class="badge rounded-pill bg-success text-white">{value_str}</span>'
    elif value_lower in [s.lower() for s in danger_statuses]:
        return f'<span class="badge rounded-pill bg-danger text-white">{value_str}</span>'
    elif value_lower in [s.lower() for s in info_statuses]:
        return f'<span class="badge rounded-pill bg-info text-white">{value_str}</span>'
    elif value_lower in [s.lower() for s in primary_statuses]:
        return f'<span class="badge rounded-pill bg-primary text-white">{value_str}</span>'
    elif value_lower in [s.lower() for s in secondary_statuses]:
        return f'<span class="badge rounded-pill bg-secondary text-white">{value_str}</span>'
    elif value_lower in [s.lower() for s in light_statuses]:
        return f'<span class="badge rounded-pill bg-light text-dark">{value_str}</span>'
    else:
        return f'<span class="badge rounded-pill bg-light text-dark">{value_str}</span>'


@register.filter
def get_long_text_fields(instance):
    """
    Returns a list of field names that are TextFields on the instance's model.
    """
    if not instance:
        return []

    model = instance.__class__
    long_fields = [
        field.name
        for field in model._meta.get_fields()
        if isinstance(field, models.TextField)
    ]
    return long_fields


@register.filter
def get_field_display_value(instance, field_name):
    display_method = f'get_{field_name}_display'
    if hasattr(instance, display_method):
        return getattr(instance, display_method)()
    value = getattr(instance, field_name, '-')
    return value if value is not None else ''

@register.filter
def underscore_to_space(value):
    """Replace underscores with spaces."""
    if not value:
        return ''
    return value.replace('_', ' ')

@register.filter
def get_detail_fields_safe(self):
    fields_attr = getattr(self, "get_detail_fields", None)
    if callable(fields_attr):
        fields = fields_attr()
        if fields:
            return fields
    elif isinstance(fields_attr, (list, tuple)):
        return fields_attr
    return [f.name for f in self._meta.fields]


@register.filter
def filter_payment_status(contributions, status):
    """Filter contributions by payment status"""
    return [c for c in contributions if c.payment_status == status]


@register.filter
def filter_overdue(contributions, is_overdue):
    """Filter contributions by overdue status"""
    if is_overdue:
        return [c for c in contributions if getattr(c, 'is_overdue', False)]
    return [c for c in contributions if not getattr(c, 'is_overdue', False)]


@register.filter
def class_name(obj):
    return obj.__class__.__name__

@register.filter
def model_name(obj):
    return obj._meta.model_name