from django.contrib.auth.models import Group, Permission

ROLE_ACCESS = {
    "coach": {
        "group": "Coaches",
        "permissions": {
            "myapp.team": ("add", "change", "delete", "view"),
            "myapp.match": ("add", "change", "delete", "view"),
            "myapp.trainingsession": ("add", "change", "delete", "view"),
            "myapp.feedback": ("view",),
        },
    },
    "player": {
        "group": "Players",
        "permissions": {},
    },
}

def _permission_queryset(permissions):
    query = Permission.objects.none()
    for model_path, actions in permissions.items():
        app_label, model = model_path.split(".")
        query |= Permission.objects.filter(
            content_type__app_label=app_label,
            codename__in=[f"{action}_{model}" for action in actions],
        )
    return query

def get_role_group(role):
    config = ROLE_ACCESS[role]
    group, _ = Group.objects.get_or_create(name=config["group"])
    group.permissions.set(_permission_queryset(config["permissions"]))
    return group

def sync_staff_access(user):

    if user.is_superuser:
        return
    role_groups = Group.objects.filter(name__in=[c["group"] for c in ROLE_ACCESS.values()])
    current = user.groups.filter(pk__in=role_groups)
    config = ROLE_ACCESS.get(user.role)
    eligible = bool(config and config["permissions"]) and user.is_approved and user.is_active

    if eligible:
        group = get_role_group(user.role)
        user.groups.remove(*current.exclude(pk=group.pk))
        user.groups.add(group)
        want_staff = True
    elif current.exists():
        user.groups.remove(*current)
        want_staff = False
    else:
        return
    if user.is_staff != want_staff:
        user.is_staff = want_staff
        type(user).objects.filter(pk=user.pk).update(is_staff=want_staff)
