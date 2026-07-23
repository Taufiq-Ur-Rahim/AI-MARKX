import csv
from collections import defaultdict
from json import loads
import os
import json
from datetime import datetime
from django.conf import settings
from django.db.models import ForeignKey, ManyToManyField, DateField, DateTimeField, BooleanField, NOT_PROVIDED
import pandas as pd
from dateutil import parser as date_parser
from django.core.exceptions import PermissionDenied, ImproperlyConfigured
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction, IntegrityError
from django.forms import model_to_dict
from django.template import loader, TemplateDoesNotExist
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import get_template
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from src.core.filters import DynamicFilterBuilder
from src.core.forms import DynamicFormBuilder


class CustomPermissionMixin:
    permission_prefix = ''
    permission_action = ''

    def get_permission_name(self):
        # noinspection PyUnresolved References
        print(f'{self.permission_prefix}.{self.permission_action}_{self.model._meta.model_name}')
        return f'{self.permission_prefix}.{self.permission_action}_{self.model._meta.model_name}'

    def check_permission(self, user):
        permission_name = self.get_permission_name()
        if permission_name:
            if not user.has_perm(permission_name):
                raise PermissionDenied("You do not have permission to access this.")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())

        if not request.user.is_superuser:
            try:
                self.check_permission(request.user)
            except PermissionDenied:
                template = loader.get_template('403.html')
                return HttpResponse(template.render({}, request), status=403)
        return super().dispatch(request, *args, **kwargs)


class AjaxCRUDView(View):
    model = None
    form_class = None
    redirect_url = None
    redirect_kwargs = None

    def get_form_class(self):
        if self.form_class:
            return self.form_class

        if self.model is None:
            raise ValueError("You must set the model or form_class attribute.")
        return DynamicFormBuilder(self.model)

    def get_object(self):
        return get_object_or_404(self.model, pk=self.kwargs['pk'])

    def get_redirect_url(self, instance):
        if self.redirect_url:
            kwargs = self.redirect_kwargs or {}
            kwargs.setdefault('pk', instance.pk)
            return reverse(self.redirect_url, kwargs=kwargs)
        return None

    def post_additional_data(self, instance):
        """Hook to modify the instance before saving."""
        pass

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        obj = self.get_object() if 'pk' in kwargs else None
        form_class = self.get_form_class()
        form = form_class(request.POST, request.FILES, instance=obj)

        if form.is_valid():
            instance = form.save(commit=False)
            self.post_additional_data(instance)
            instance.save()
            return self.handle_success(instance)
        return self.handle_error(form)

    def handle_success(self, instance):
        redirect_url = self.get_redirect_url(instance)
        return JsonResponse(
            {'status': 'success', 'message': f'{self.model.__name__} saved successfully', 'id': instance.pk,
             'redirect_url': redirect_url, })

    def handle_error(self, form):
        return JsonResponse(
            {'status': 'error', 'error_list': loads(form.errors.as_json()), 'message': 'Form validation failed', },
            status=400)


class AjaxDetailView(View):
    model = None  # Must be set

    def get_object(self):
        return get_object_or_404(self.model, pk=self.kwargs['pk'])

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        fields = obj.get_detail_fields if hasattr(obj, 'get_detail_fields') else [f.name for f in
                                                                                  self.model._meta.fields]
        data = model_to_dict(obj, fields=fields)

        return JsonResponse({'status': 'success', 'data': data}, encoder=DjangoJSONEncoder)


class CustomListViewMixin(CustomPermissionMixin, ListView):
    """
      Generic ListView mixin with dynamic user role filtering.

      Set role_lookups as a dict mapping user.role to lookup fields.
      Example:
          role_lookups = {
              "owner": "owner_field",
              "doctor": "doctor_field",
              "pharmacist": "pharmacist_field",
              "patient": "patient_field",
              "biller": "biller_field",
              # Add more as needed!
          }
      Or pass via kwargs on instantiation.
      """

    permission_action = 'view'
    model = None
    form_class = None
    paginated_items = 20
    filter_class = None
    role_lookups = None

    from django.template.loader import get_template
    def get_template_names(self):
        """Return developer, model-specific, or default template."""
        if getattr(self, "template_name", None):
            return [self.template_name]
        if getattr(self, "model", None):
            tpl = f"{self.model._meta.app_label}/{self.model._meta.model_name}_list.html"
            try:
                get_template(tpl)
                return [tpl]
            except TemplateDoesNotExist:
                pass
        return ["include/object_list.html"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Allow role_lookups via kwargs for max flexibility
        if "role_lookups" in kwargs:
            self.role_lookups = kwargs["role_lookups"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        # Generic role-based filtering
        if self.role_lookups and hasattr(user, "role"):
            lookup_field = self.role_lookups.get(user.role)
            if lookup_field:
                return queryset.filter(**{lookup_field: user})

        return queryset

    def get_form_class(self):
        if self.form_class is not None:
            return self.form_class
        if self.model is None:
            raise ValueError("You must set the model attribute before calling get_form_class")
        return DynamicFormBuilder(self.model)

    def get_filter_class(self):
        if self.filter_class is None:
            return DynamicFilterBuilder(self.model)
        elif isinstance(self.filter_class, (list, tuple)):
            return DynamicFilterBuilder(self.model, fields=self.filter_class)
        elif isinstance(self.filter_class, type):
            return self.filter_class
        else:
            raise ValueError("filter_class must be None, a list/tuple, or a FilterSet class")

    # Export Functionality
    def export_to_excel(self, queryset):
        import openpyxl

        model = self.model
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = model._meta.verbose_name_plural.title()

        # Dynamically detect fields, excluding specified ones
        exclude_export_fields = getattr(self, "exclude_export_fields", [])
        fields = [f.name for f in model._meta.fields if f.name not in exclude_export_fields]

        # Add headers
        headers = [field.replace("_", " ").title() for field in fields]
        sheet.append(headers)

        # Add data rows
        for obj in queryset:
            row = []
            for field in fields:
                value = getattr(obj, field, "")
                # Handle file fields or related models
                if hasattr(value, 'url'):  # FileField or ImageField
                    value = value.name
                elif hasattr(value, 'name') or hasattr(value, 'username'):
                    value = getattr(value, 'name', getattr(value, 'username', str(value)))
                row.append(str(value) if value is not None else "")
            sheet.append(row)

        # Create Excel response
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        filename = f"{model._meta.model_name}_export.xlsx"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        workbook.save(response)
        return response

    def export_to_csv(self, queryset):
        """Exports queryset to CSV with optional exclude_from_export support."""
        model = self.model
        exclude_export_fields = getattr(self, "exclude_export_fields", [])
        fields = [f.name for f in model._meta.fields if f.name not in exclude_export_fields]

        response = HttpResponse(content_type='text/csv')
        filename = f"{model._meta.model_name}_export.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        headers = [field.replace("_", " ").title() for field in fields]
        writer.writerow(headers)

        for obj in queryset:
            row = []
            for field in fields:
                value = getattr(obj, field, "")
                if hasattr(value, 'url'):
                    value = value.name
                elif hasattr(value, 'name') or hasattr(value, 'username'):
                    value = getattr(value, 'name', getattr(value, 'username', str(value)))
                row.append(str(value) if value is not None else "")
            writer.writerow(row)

        return response

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset().order_by("-id")

        if request.GET.get("export_excel") == "true":  # Excel
            return self.export_to_excel(queryset)
        elif request.GET.get("export_csv") == "true":  # CSV
            return self.export_to_csv(queryset)

        return super().get(request, *args, **kwargs)

    # End Export Functionality
    # Helper utilities For Import Functionality

    def _normalize_header(self, h):
        """Normalize header to map to model field names."""
        if h is None:
            return ""
        return str(h).strip().lower().replace(" ", "_").replace("-", "_")

    def _field_name_map_from_model(self, model):
        """Return dict mapping normalized header -> (field_name, field_obj). Skip M2M & reverse fields."""
        mapping = {}
        for f in model._meta.get_fields():
            # skip auto created or reverse relations or m2m (we don't import m2m here)
            if getattr(f, "auto_created", False):
                continue
            if isinstance(f, ManyToManyField):
                continue
            if not getattr(f, "concrete", True):
                continue
            name = f.name
            norm = self._normalize_header(name)
            mapping[norm] = (name, f)

            # ADDED: Map common field variations for 'id'
            if name == 'id':
                mapping['sr'] = (name, f)
                mapping['sr_no'] = (name, f)
                mapping['no'] = (name, f)
                mapping['number'] = (name, f)

            # also map verbose_name if helpful
            if hasattr(f, "verbose_name") and f.verbose_name:
                vn = self._normalize_header(f.verbose_name)
                if vn and vn not in mapping:
                    mapping[vn] = (name, f)
        return mapping

    def _convert_value_to_field(self, raw_value, field):
        """Convert a raw value (from pandas) to python object for given Django field.
           For ForeignKey, returns raw value (resolution happens separately)."""
        import pandas as _pd
        from django.db.models import IntegerField, FloatField, DecimalField
        from django.db.models.fields.files import FileField, ImageField

        if raw_value is None or (isinstance(raw_value, float) and _pd.isna(raw_value)):
            return None

        # Strings
        if isinstance(raw_value, str):
            raw_value = raw_value.strip()

        # File fields: skip (importer does not handle file uploads)
        if isinstance(field, (FileField, ImageField)):
            return None

        if isinstance(field, ForeignKey):
            # return raw value (string or int). Later resolver will find instance.
            if raw_value == "":
                return None
            return raw_value

        if isinstance(field, BooleanField):
            if isinstance(raw_value, bool):
                return raw_value
            v = str(raw_value).strip().lower()
            if v in ("1", "true", "yes", "y"):
                return True
            if v in ("0", "false", "no", "n"):
                return False
            return None

        if isinstance(field, (DateField, DateTimeField)):
            try:
                # pandas timestamp -> native, else parse string
                return raw_value if isinstance(raw_value, (datetime,)) else date_parser.parse(str(raw_value))
            except Exception:
                return None

        if isinstance(field, IntegerField):
            try:
                return int(float(raw_value))
            except Exception:
                return None

        if isinstance(field, FloatField) or isinstance(field, DecimalField):
            try:
                return float(raw_value)
            except Exception:
                return None

        # default: return as-is
        return raw_value

    def _resolve_foreign_key_instance(self, field_obj, raw_value):
        """
        Try to resolve raw_value (string or int) to actual related instance.
        Strategy:
          1. If raw_value looks like an integer -> try PK
          2. Try to get by common unique fields on related model:
             ['name','title','code','registration_no','username','slug']
          3. Fall back to try exact match against __str__ (dangerous but helpful)
        Returns: (instance or None, error_message or None)
        """
        related_model = field_obj.remote_field.model
        if raw_value is None:
            return None, None

        # 1) PK lookup if integer-like
        try:
            if str(raw_value).strip().isdigit():
                pk = int(str(raw_value).strip())
                inst = related_model.objects.filter(pk=pk).first()
                if inst:
                    return inst, None
        except Exception:
            pass

        # 2) Try common fields
        common_fields = ["name", "title", "code", "registration_no", "username", "slug"]
        for fname in common_fields:
            if fname in [f.name for f in related_model._meta.fields]:
                q = {f"{fname}__iexact": str(raw_value).strip()}
                inst = related_model.objects.filter(**q).first()
                if inst:
                    return inst, None

        # 3) Try exact match on a unique field (if any)
        unique_fields = [f.name for f in related_model._meta.fields if getattr(f, "unique", False)]
        for fname in unique_fields:
            q = {f"{fname}__iexact": str(raw_value).strip()}
            inst = related_model.objects.filter(**q).first()
            if inst:
                return inst, None

        # 4) Try __str__ match (last resort)
        for inst in related_model.objects.all()[:1000]:
            if str(inst).strip().lower() == str(raw_value).strip().lower():
                return inst, None

        # not found
        return None, f"{related_model.__name__} '{raw_value}' not found"

    def _save_import_report(self, report):
        """Save JSON report into MEDIA_ROOT/import_reports and return relative path or None."""
        try:
            reports_dir = os.path.join(settings.MEDIA_ROOT, "import_reports")
            os.makedirs(reports_dir, exist_ok=True)
            filename = f"import_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            full = os.path.join(reports_dir, filename)
            with open(full, "w", encoding="utf-8") as fh:
                json.dump(report, fh, default=str, indent=2)
            return os.path.join("import_reports", filename)
        except Exception:
            return None

    def post(self, request, *args, **kwargs):
        """
        Generic import handler with proper update detection and signal support.
        """
        if "import_excel" in request.GET:
            import_type = "import_excel"
        elif "import_csv" in request.GET:
            import_type = "import_csv"
        else:
            messages.error(request, "Import type not specified.")
            return redirect(request.path)

        file = request.FILES.get("file")
        if not file:
            messages.error(request, "No file uploaded.")
            return redirect(request.path)

        # Load into DataFrame
        try:
            if import_type == "import_excel":
                df = pd.read_excel(file, dtype=object)
            elif import_type == "import_csv":
                try:
                    df = pd.read_csv(file, dtype=object)
                except Exception:
                    file.seek(0)
                    df = pd.read_csv(file, encoding="latin1", dtype=object)
            else:
                messages.error(request, "Unsupported import type.")
                return redirect(request.path)
        except Exception as e:
            messages.error(request, f"Failed to parse uploaded file: {e}")
            return redirect(request.path)

        if df is None or df.empty:
            messages.warning(request, "Uploaded file contains no rows.")
            return redirect(request.path)

        # Normalize headers
        original_columns = list(df.columns)
        norm_map = {col: self._normalize_header(col) for col in original_columns}
        df.rename(columns={old: norm_map[old] for old in original_columns}, inplace=True)

        model = self.model
        field_map = self._field_name_map_from_model(model)

        # Match columns
        matched_cols = {}
        unmatched_cols = []
        for col in df.columns:
            if col in field_map:
                matched_cols[col] = field_map[col]
            else:
                unmatched_cols.append(col)

        # Determine import keys (for update detection)
        import_keys = getattr(self, "import_key_fields", ['id'])
        if not import_keys:
            import_keys = [model._meta.pk.name] if model._meta.pk is not None else []

        # Prepare report
        report = {"model": f"{model._meta.app_label}.{model._meta.model_name}", "import_type": import_type,
                  "timestamp": datetime.now().isoformat(), "total_rows": len(df), "created": 0, "updated": 0,
                  "skipped": 0, "errors": [], "unmatched_columns": unmatched_cols, "missing_required_fields_rows": [],
                  "missing_foreign_keys": defaultdict(list), }

        # === VALIDATION PASS (no DB writes) ===
        for row_idx, row in df.iterrows():
            row_num = int(row_idx) + 1
            data_for_instance = {}
            # Convert values
            for col_norm, (field_name, field_obj) in matched_cols.items():
                raw_val = row.get(col_norm, None)
                converted = self._convert_value_to_field(raw_val, field_obj)
                data_for_instance[field_name] = converted

                # If FK and has value, try to resolve to instance now
                if isinstance(field_obj, ForeignKey) and converted not in (None, ""):
                    related_inst, fk_err = self._resolve_foreign_key_instance(field_obj, converted)
                    if fk_err:
                        report["missing_foreign_keys"][field_name].append(
                            {"row": row_num, "value": converted, "message": fk_err})

            # Check required fields
            required_missing = []
            for f in model._meta.fields:
                if getattr(f, "auto_created", False):
                    continue
                if not f.null and not f.blank and f.default is NOT_PROVIDED:
                    if data_for_instance.get(f.name) in (None, ""):
                        required_missing.append(f.name)
            if required_missing:
                report["missing_required_fields_rows"].append({"row": row_num, "missing_fields": required_missing})

        # Abort if validation problems
        problems = False
        if report["missing_required_fields_rows"]:
            problems = True
        if report["missing_foreign_keys"]:
            problems = True

        if problems:
            report["missing_foreign_keys"] = dict(report["missing_foreign_keys"])
            path = self._save_import_report(report)
            if report["missing_foreign_keys"]:
                messages.error(request, "Import aborted: missing foreign key references.")
            if report["missing_required_fields_rows"]:
                messages.error(request,
                               f"Import aborted: required fields missing in {len(report['missing_required_fields_rows'])} rows.")
            if report["unmatched_columns"]:
                messages.warning(request, f"Unmatched columns ignored: {', '.join(report['unmatched_columns'])}")
            if path:
                messages.info(request, f"Full import report saved: {path}")
            return redirect(request.path)

        # === ALL VALID - PERFORM IMPORT WITH GET_OR_CREATE ===
        try:
            with transaction.atomic():
                for row_idx, row in df.iterrows():
                    data_for_instance = {}

                    # Convert row data
                    for col_norm, (field_name, field_obj) in matched_cols.items():
                        raw_val = row.get(col_norm, None)
                        converted = self._convert_value_to_field(raw_val, field_obj)

                        # Resolve FK to instance
                        if isinstance(field_obj, ForeignKey) and converted not in (None, ""):
                            related_inst, _ = self._resolve_foreign_key_instance(field_obj, converted)
                            data_for_instance[field_name] = related_inst
                        else:
                            data_for_instance[field_name] = converted

                    # Build lookup for existing record using import_keys
                    lookup_params = {}
                    valid_lookup = False

                    for key_field in import_keys:
                        if key_field in data_for_instance and data_for_instance[key_field] not in (None, ""):
                            lookup_params[key_field] = data_for_instance[key_field]
                            valid_lookup = True

                    try:
                        if valid_lookup:
                            # Try to find existing object using the lookup parameters
                            existing_objs = model.objects.filter(**lookup_params)

                            if existing_objs.exists():
                                # Update existing object
                                obj = existing_objs.first()
                                for field_name, value in data_for_instance.items():
                                    setattr(obj, field_name, value)
                                obj.save()
                                report["updated"] += 1
                            else:
                                # Create new object
                                obj = model.objects.create(**data_for_instance)
                                report["created"] += 1
                        else:
                            # No valid lookup keys, always create new
                            obj = model.objects.create(**data_for_instance)
                            report["created"] += 1

                    except IntegrityError as e:
                        report["skipped"] += 1
                        report["errors"].append({"row": int(row_idx) + 1, "error": f"Integrity error: {str(e)}",
                                                 "data": {k: str(v) for k, v in data_for_instance.items()}})
                    except Exception as e:
                        report["skipped"] += 1
                        report["errors"].append({"row": int(row_idx) + 1, "error": str(e),
                                                 "data": {k: str(v) for k, v in data_for_instance.items()}})

        except Exception as e:
            report["errors"].append({"error": f"Transaction failed: {str(e)}"})
            path = self._save_import_report(report)
            messages.error(request, f"Database error during import: {e}")
            if path:
                messages.info(request, f"Full import report saved: {path}")
            return redirect(request.path)

        # Save final report & show summary
        report["missing_foreign_keys"] = dict(report["missing_foreign_keys"])
        path = self._save_import_report(report)

        messages.success(request, f"Import completed successfully — {report['created']} created, "
                                  f"{report['updated']} updated, {report['skipped']} skipped.")

        if report["unmatched_columns"]:
            messages.warning(request, f"Unmatched columns ignored: {', '.join(report['unmatched_columns'])}")

        if report["errors"]:
            messages.warning(request,
                             f"{len(report['errors'])} errors occurred during import. Check report for details.")

        if path:
            messages.info(request, f"Detailed import report saved at: {path}")

        return redirect(request.path)

    # End of import Fuctionality post()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        base_queryset = self.get_queryset().order_by('-id')  # deterministic ordering
        sort = self.request.GET.get("sort", "recent")
        obj_id = self.kwargs.get("pk")

        if sort == "recent":
            base_queryset = base_queryset.order_by("-id")
        elif sort == "oldest":
            base_queryset = base_queryset.order_by("id")
        else:
            base_queryset = base_queryset.order_by("-id")

        filter_class = self.get_filter_class()
        queryset = filter_class(self.request.GET, queryset=base_queryset)
        paginator = Paginator(queryset.qs, self.paginated_items)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        form_class = self.get_form_class()
        object_forms = {obj.id: form_class(instance=obj) for obj in page_obj}

        context['form'] = form_class()
        context['filter_form'] = queryset.form
        context['object_list'] = page_obj
        context['object_forms'] = object_forms
        context['model_class'] = self.model
        context['obj_id'] = obj_id
        context['model_verbose_name'] = self.model._meta.verbose_name
        context['current_sort'] = sort
        return context


class CustomDetailViewMixin(CustomPermissionMixin, DetailView):
    related_object_managers = []
    permission_action = 'view'
    permission_prefix = None
    form_class = None
    owner_lookup = None
    doctor_lookup = None
    pharmacist_lookup = None
    patient_lookup = None
    biller_lookup = None

    def get_object(self):
        user = self.request.user
        pk = self.kwargs.get('pk')
        lookup_attr = f"{user.role}_lookup"
        lookup_field = getattr(self, lookup_attr, None)
        if lookup_field:
            return get_object_or_404(self.model, pk=pk, **{lookup_field: user})
        return get_object_or_404(self.model, pk=pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['model_verbose_name'] = self.model._meta.verbose_name.capitalize()
        context['model_verbose_name_plural'] = self.model._meta.verbose_name_plural.capitalize()
        context['update_form'] = self.form_class(instance=self.object) if self.form_class else None

        related_data = {}
        for manager in self.related_object_managers:
            related_name = manager.related_name
            objs, forms, page_obj = manager.get_objects_and_forms(self.object, self.request)

            model_meta = manager.model_class._meta

            related_data[related_name] = {'verbose_name': model_meta.verbose_name.capitalize(),
                                          'verbose_name_plural': model_meta.verbose_name_plural.capitalize(),
                                          'objects': objs, 'update_forms': forms,
                                          'create_form': manager.get_create_form(self.object), 'page_obj': page_obj, }

        context['related_data'] = related_data
        return context


class CustomCreateViewMixin(CustomPermissionMixin, CreateView):
    permission_action = 'add'
    template_name = 'include/object_form.html'

    def get_form_class(self):
        if self.form_class is not None:
            return self.form_class
        if self.model is None:
            raise ValueError("You must set the model attribute before calling get_form_class")
        return DynamicFormBuilder(self.model)

    def get_success_url(self):
        app_label = self.model._meta.app_label
        model_name = self.model._meta.model_name
        messages.success(self.request, f"{model_name} has been successfully Created.")
        if getattr(self, 'success_url', None):
            return self.success_url
        return reverse_lazy(f"{app_label}:{model_name}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        model_meta = self.model._meta

        context["model_name"] = model_meta.model_name
        context["model_verbose_name"] = model_meta.verbose_name
        context["model_verbose_name_plural"] = model_meta.verbose_name_plural
        context["app_label"] = model_meta.app_label

        context["mode"] = "create"

        return context


class CustomUpdateViewMixin(CustomPermissionMixin, UpdateView):
    permission_action = 'change'
    redirect_url = None
    template_name = 'include/object_form.html'

    def get_form_class(self):
        if self.form_class is not None:
            return self.form_class
        if self.model is None:
            raise ValueError("You must set the model attribute before calling get_form_class")
        return DynamicFormBuilder(self.model)

    def get_success_url(self):
        app_label = self.model._meta.app_label
        model_name = self.model._meta.model_name
        messages.success(self.request, f"{model_name} has been successfully Updated.")
        if getattr(self, 'success_url', None):
            return self.success_url
        return reverse_lazy(f"{app_label}:{model_name}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        model_meta = self.model._meta

        context["model_name"] = model_meta.model_name
        context["model_verbose_name"] = model_meta.verbose_name
        context["model_verbose_name_plural"] = model_meta.verbose_name_plural
        context["app_label"] = model_meta.app_label

        context["mode"] = "update"
        context["object_instance"] = self.get_object()

        return context


class CustomDeleteViewMixin(CustomPermissionMixin, View):
    permission_action = 'delete'
    model = None
    redirect_url = None
    redirect_kwargs = {}

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(self.model, pk=kwargs['pk'])
        obj.delete()
        messages.success(request, f"{self.model._meta.verbose_name} deleted successfully.")
        try:
            success_url = self.get_success_url()
            return redirect(success_url)
        except (NotImplementedError, AttributeError):
            if self.redirect_url:
                redirect_kwargs = self.redirect_kwargs or {}
                return redirect(reverse(self.redirect_url, kwargs=redirect_kwargs))
            raise ImproperlyConfigured("Either get_success_url must be implemented or redirect_url must be set")