def get_action_urls(instance, user, include_create=False):
    """
    Returns action URLs dynamically based on instance metadata and allowed actions,
    with support for both modal and page-based forms.
    """
    model_meta = instance._meta
    app_label = model_meta.app_label
    model_name = model_meta.model_name
    allowed_actions = getattr(instance, "allowed_actions", ["update", "delete", "detail"])

    # Get modal preferences or use defaults (both True by default)
    use_modal = getattr(instance, "use_modal", {"create": True, "update": True})

    route_base = f"{app_label}:{model_name}"
    action_urls = {}

    # Standard URLs
    if "detail" in allowed_actions:
        action_urls["detail"] = f"{route_base}_detail"

    if "list" in allowed_actions:
        action_urls["list"] = f"{route_base}_list"

    if "export_excel" in allowed_actions:
        action_urls["export_excel"] = True

    if "export_csv" in allowed_actions:
        action_urls["export_csv"] = True

    if "import_excel" in allowed_actions:
        action_urls["import_excel"] = True

    if "import_csv" in allowed_actions:
        action_urls["import_csv"] = True

    # Create URLs - include both modal and standard URLs
    create_perm = user.has_perm(f"{app_label}.add_{model_name}")
    if include_create and create_perm:
        # Include both URLs but mark which one to use
        action_urls["create"] = f"{route_base}_create"
        action_urls["modal_create"] = f"{route_base}_create"
        action_urls["use_modal_create"] = use_modal.get("create", True)

    # Update URLs - include both modal and standard URLs
    if "update" in allowed_actions and (user.has_perm(f"{app_label}.change_{model_name}")):
        action_urls["update"] = f"{route_base}_update"
        action_urls["modal_update"] = f"{route_base}_update"
        action_urls["use_modal_update"] = use_modal.get("update", True)

    # Delete URLs
    if "delete" in allowed_actions and (user.has_perm(f"{app_label}.delete_{model_name}")):
        action_urls["delete"] = f"{route_base}_delete"

    # Modal detail if needed
    if "modal_detail" in allowed_actions:
        action_urls["modal_detail"] = f"{route_base}_modal_detail"

    if "export_excel" in allowed_actions and (user.has_perm(f"{app_label}.view_{model_name}")):
        action_urls["export_excel"] = True

    if "export_csv" in allowed_actions and (user.has_perm(f"{app_label}.view_{model_name}")):
        action_urls["export_csv"] = True

    if "import_excel" in allowed_actions and (user.has_perm(f"{app_label}.add_{model_name}")):
        action_urls["import_excel"] = True

    if "import_csv" in allowed_actions and (user.has_perm(f"{app_label}.add_{model_name}")):
        action_urls["import_csv"] = True

    return action_urls