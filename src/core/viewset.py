from django.urls import path
from src.core.filters import DynamicFilterBuilder
from src.core.forms import DynamicFormBuilder
from src.core.mixins import (
    CustomListViewMixin, CustomDetailViewMixin,
    CustomCreateViewMixin, CustomUpdateViewMixin, CustomDeleteViewMixin,
    AjaxCRUDView, AjaxDetailView
)


class ViewSetMetaclass(type):
    """
    Metaclass to automatically register view_classes based on allowed_actions and use_modal preferences
    """

    def __new__(mcs, name, bases, attrs):
        new_class = super().__new__(mcs, name, bases, attrs)

        # Skip abstract base
        if name == 'ModelViewSet':
            return new_class

        # Ensure model is defined
        if not attrs.get('model'):
            raise ValueError(f"{name} must define a 'model' attribute")

        # Initialize dictionary for view classes
        new_class.view_classes = {}
        model = attrs['model']
        # Allowed actions
        _ = getattr(model, 'allowed_actions', ['list', 'detail', 'create', 'update', 'delete'])
        return new_class


class ModelViewSet(metaclass=ViewSetMetaclass):
    """Dynamic ViewSet factory with modal and standard CRUD views."""
    model = None
    exclude_fields = []
    form_class = None
    filter_class = None
    success_url_name = None
    permission_prefix = None

    # ===========================
    #  URLS
    # ===========================

    @classmethod
    def get_urls(cls):
        """Generate URL patterns for allowed actions"""
        # noinspection PyProtectedMember
        model_meta = cls.model._meta
        app_label = model_meta.app_label
        model_name = model_meta.model_name
        allowed_actions = getattr(cls.model, 'allowed_actions', ['list', 'detail', 'create', 'update', 'delete'])
        use_modal = getattr(cls.model, 'use_modal', {"create": True, "update": True})

        urls = []

        if 'list' in allowed_actions:
            urls.append(path('', cls.get_list_view().as_view(), name=f'{model_name}_list'))

        if 'create' in allowed_actions:
            if use_modal.get('create', True):
                urls.append(path('create/', cls.get_modal_create_view().as_view(), name=f'{model_name}_create'))
            else:
                urls.append(path('create/', cls.get_create_view().as_view(), name=f'{model_name}_create'))

        if 'detail' in allowed_actions:
            urls.append(path('<int:pk>/', cls.get_detail_view().as_view(), name=f'{model_name}_detail'))

        if 'modal_detail' in allowed_actions:
            urls.append(
                path('<int:pk>/modal/', cls.get_modal_detail_view().as_view(), name=f'{model_name}_modal_detail'))

        if 'update' in allowed_actions:
            if use_modal.get('update', True):
                urls.append(
                    path('<int:pk>/update/', cls.get_modal_update_view().as_view(), name=f'{model_name}_update'))
            else:
                urls.append(path('<int:pk>/update/', cls.get_update_view().as_view(), name=f'{model_name}_update'))

        if 'delete' in allowed_actions:
            urls.append(path('<int:pk>/delete/', cls.get_delete_view().as_view(), name=f'{model_name}_delete'))

        return urls

    # ===========================
    #  HELPERS
    # ===========================

    @classmethod
    def get_permission_prefix(cls):
        """Get permission prefix"""
        # noinspection PyProtectedMember
        return cls.permission_prefix or cls.model._meta.app_label

    @classmethod
    def get_form_class(cls):
        """Return dynamic or custom form"""
        return cls.form_class or DynamicFormBuilder(cls.model, exclude=cls.exclude_fields)

    @classmethod
    def get_filter_class(cls):
        """Return dynamic or custom filter"""
        return cls.filter_class or DynamicFilterBuilder(cls.model, exclude=cls.exclude_fields)

    @classmethod
    def get_success_url(cls):
        """Return redirect URL name"""
        # noinspection PyProtectedMember
        if cls.success_url_name:
            return cls.success_url_name
        return f"{cls.model._meta.app_label}:{cls.model._meta.model_name}_list"

    # ===========================
    #  LIST VIEW
    # ===========================

    @classmethod
    def get_list_view(cls):
        """Generate list view"""
        _permission_prefix = cls.get_permission_prefix()
        _filter_class = cls.get_filter_class()

        class ListViewMixin(CustomListViewMixin):
            permission_prefix = _permission_prefix

        class ListView(ListViewMixin):
            model = cls.model
            filter_class = _filter_class

        return ListView

    # ===========================
    #  DETAIL VIEW
    # ===========================

    @classmethod
    def get_detail_view(cls):
        """Generate detail view"""
        _permission_prefix = cls.get_permission_prefix()
        _form_class = cls.get_form_class()

        class DetailViewMixin(CustomDetailViewMixin):
            permission_prefix = _permission_prefix

        class DetailView(DetailViewMixin):
            model = cls.model
            form_class = _form_class

        return DetailView

    # ===========================
    #  MODAL DETAIL VIEW
    # ===========================

    @classmethod
    def get_modal_detail_view(cls):
        """Generate modal detail view"""

        class ModalDetailView(AjaxDetailView):
            model = cls.model

            def dispatch(self, request, *args, **kwargs):
                if not request.user.is_authenticated:
                    from django.contrib.auth.views import redirect_to_login
                    return redirect_to_login(request.get_full_path())

                # noinspection PyProtectedMember
                permission_name = f'{cls.get_permission_prefix()}.view_{cls.model._meta.model_name}'
                if not request.user.is_superuser and not request.user.has_perm(permission_name):
                    from django.template import loader
                    from django.http import HttpResponse
                    template = loader.get_template('403.html')
                    return HttpResponse(template.render({}, request), status=403)

                return super().dispatch(request, *args, **kwargs)

        return ModalDetailView

    # ===========================
    #  CREATE VIEW
    # ===========================

    @classmethod
    def get_create_view(cls):
        """Generate create view"""
        _permission_prefix = cls.get_permission_prefix()
        _success_url = cls.get_success_url()
        _form_class = cls.get_form_class()

        class CreateViewMixin(CustomCreateViewMixin):
            permission_prefix = _permission_prefix

        class CreateView(CreateViewMixin):
            model = cls.model
            form_class = _form_class
            success_url = _success_url

        return CreateView

    # ===========================
    #  MODAL CREATE VIEW
    # ===========================

    @classmethod
    def get_modal_create_view(cls):
        """Generate modal create view"""
        _permission_prefix = cls.get_permission_prefix()
        _success_url = cls.get_success_url()
        _form_class = cls.get_form_class()

        class ModalCreateView(AjaxCRUDView):
            model = cls.model
            form_class = _form_class
            redirect_url = _success_url
            permission_prefix = _permission_prefix
            permission_action = 'add'

            def get_object(self):
                return None

            def post(self, request, *args, **kwargs):
                form = self.get_form_class()(request.POST, request.FILES)
                if form.is_valid():
                    instance = form.save(commit=False)
                    self.post_additional_data(instance)
                    instance.save()
                    form.save_m2m()
                    return self.handle_success(instance)
                return self.handle_error(form)

            def dispatch(self, request, *args, **kwargs):
                if not request.user.is_authenticated:
                    from django.contrib.auth.views import redirect_to_login
                    return redirect_to_login(request.get_full_path())

                # noinspection PyProtectedMember
                permission_name = f'{self.permission_prefix}.{self.permission_action}_{self.model._meta.model_name}'
                if not request.user.is_superuser and not request.user.has_perm(permission_name):
                    from django.template import loader
                    from django.http import HttpResponse
                    template = loader.get_template('403.html')
                    return HttpResponse(template.render({}, request), status=403)

                return super(AjaxCRUDView, self).dispatch(request, *args, **kwargs)

        return ModalCreateView

    # ===========================
    #  UPDATE VIEW
    # ===========================

    @classmethod
    def get_update_view(cls):
        """Generate update view"""
        _permission_prefix = cls.get_permission_prefix()
        _success_url = cls.get_success_url()
        _form_class = cls.get_form_class()

        class UpdateViewMixin(CustomUpdateViewMixin):
            permission_prefix = _permission_prefix

        class UpdateView(UpdateViewMixin):
            model = cls.model
            form_class = _form_class
            success_url = _success_url

        return UpdateView

    # ===========================
    #  MODAL UPDATE VIEW
    # ===========================

    @classmethod
    def get_modal_update_view(cls):
        """Generate modal update view"""
        _permission_prefix = cls.get_permission_prefix()
        _success_url = cls.get_success_url()
        _form_class = cls.get_form_class()

        class ModalUpdateView(AjaxCRUDView):
            model = cls.model
            form_class = _form_class
            redirect_url = _success_url
            permission_prefix = _permission_prefix
            permission_action = 'change'

            def dispatch(self, request, *args, **kwargs):
                if not request.user.is_authenticated:
                    from django.contrib.auth.views import redirect_to_login
                    return redirect_to_login(request.get_full_path())

                # noinspection PyProtectedMember
                permission_name = f'{self.permission_prefix}.{self.permission_action}_{self.model._meta.model_name}'
                if not request.user.is_superuser and not request.user.has_perm(permission_name):
                    from django.template import loader
                    from django.http import HttpResponse
                    template = loader.get_template('403.html')
                    return HttpResponse(template.render({}, request), status=403)

                return super().dispatch(request, *args, **kwargs)

        return ModalUpdateView

    # ===========================
    #  DELETE VIEW
    # ===========================

    @classmethod
    def get_delete_view(cls):
        """Generate delete view"""
        _permission_prefix = cls.get_permission_prefix()
        _success_url = cls.get_success_url()

        class DeleteViewMixin(CustomDeleteViewMixin):
            permission_prefix = _permission_prefix

        class DeleteView(DeleteViewMixin):
            model = cls.model
            redirect_url = _success_url

        return DeleteView
