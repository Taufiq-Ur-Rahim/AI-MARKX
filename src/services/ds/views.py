import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import services

logger = logging.getLogger(__name__)


def _render_page(request, template, context=None, active_page="ds_dashboard"):
    data = {"active_page": active_page}
    if context:
        data.update(context)
    return render(request, template, data)


@login_required
def dashboard(request):
    try:
        return _render_page(
            request, "ds/dashboard.html",
            {"overview": services.get_dashboard_overview()},
        )
    except Exception as exc:
        logger.exception("Data Science dashboard failed")
        messages.error(request, str(exc))
        return _render_page(request, "ds/dashboard.html", {"error": str(exc)})


@login_required
def wrangling(request):
    try:
        return _render_page(
            request, "ds/wrangling.html",
            {"report": services.get_wrangling_report()}, "ds_wrangling",
        )
    except Exception as exc:
        logger.exception("Data wrangling report failed")
        messages.error(request, str(exc))
        return _render_page(request, "ds/wrangling.html", {"error": str(exc)}, "ds_wrangling")


@login_required
def eda(request):
    try:
        return _render_page(
            request, "ds/eda.html", {"report": services.get_eda_report()}, "ds_eda"
        )
    except Exception as exc:
        logger.exception("EDA report failed")
        messages.error(request, str(exc))
        return _render_page(request, "ds/eda.html", {"error": str(exc)}, "ds_eda")


@login_required
def preprocessing(request):
    try:
        return _render_page(
            request, "ds/preprocessing.html",
            {"report": services.get_preprocessing_report()}, "ds_preprocessing",
        )
    except Exception as exc:
        logger.exception("Preprocessing report failed")
        messages.error(request, str(exc))
        return _render_page(request, "ds/preprocessing.html", {"error": str(exc)}, "ds_preprocessing")


@login_required
def classification(request):
    context = {"result": None, "selected_model": request.POST.get("model", "logistic")}
    if request.method == "POST":
        try:
            context["result"] = services.evaluate_classification(context["selected_model"])
            messages.success(request, "Classification evaluation completed using a fresh train/test split.")
        except Exception as exc:
            logger.exception("Classification evaluation failed")
            messages.error(request, str(exc))
    return _render_page(request, "ds/classification.html", context, "ds_classification")


@login_required
def regression(request):
    context = {"result": None, "selected_model": request.POST.get("model", "linear")}
    if request.method == "POST":
        try:
            context["result"] = services.evaluate_regression(context["selected_model"])
            messages.success(request, "Regression evaluation completed using a fresh train/test split.")
        except Exception as exc:
            logger.exception("Regression evaluation failed")
            messages.error(request, str(exc))
    return _render_page(request, "ds/regression.html", context, "ds_regression")
