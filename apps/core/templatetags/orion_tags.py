from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.inclusion_tag("components/kpi_card.html")
def kpi_card(title, icon="activity", main_value=None, sub_items=None, delta=None, delta_direction="neutral"):
    return {
        "title": title,
        "icon": icon,
        "main_value": main_value,
        "sub_items": sub_items or [],
        "delta": delta,
        "delta_direction": delta_direction,
    }


@register.inclusion_tag("components/chart_card.html")
def chart_card(chart_id, title, icon="bar-chart-2", subtitle=None, min_height="280px"):
    return {
        "chart_id": chart_id,
        "title": title,
        "icon": icon,
        "subtitle": subtitle,
        "min_height": min_height,
    }


@register.inclusion_tag("components/period_selector.html")
def period_selector(default_range="30"):
    shortcuts = [
        ("7", "7 dias"),
        ("15", "15 dias"),
        ("30", "30 dias"),
        ("90", "90 dias"),
        ("180", "180 dias"),
    ]
    return {
        "period_shortcuts": shortcuts,
        "default_range": default_range,
    }


@register.inclusion_tag("components/ranking_list.html")
def ranking_list(items, title, icon="list"):
    return {"items": items, "title": title, "icon": icon}


@register.inclusion_tag("components/okr_card.html")
def okr_card(metric, current, target, unit="", period=""):
    try:
        progress = min((float(current) / float(target)) * 100, 100) if float(target) > 0 else 0
    except (ValueError, TypeError, ZeroDivisionError):
        progress = 0

    if progress >= 90:
        status, status_class = "No Prazo", "on-track"
        bar_color = "var(--success)"
    elif progress >= 70:
        status, status_class = "Em Risco", "at-risk"
        bar_color = "var(--warning)"
    else:
        status, status_class = "Atrasado", "off-track"
        bar_color = "var(--danger)"

    return {
        "metric": metric,
        "current": current,
        "target": target,
        "unit": unit,
        "period": period,
        "progress": round(progress, 1),
        "status": status,
        "status_class": status_class,
        "bar_color": bar_color,
    }


@register.simple_tag
def orion_icon(name, size=16, color="currentColor", class_=""):
    return mark_safe(
        f'<i data-lucide="{name}" style="width:{size}px;height:{size}px;color:{color};" class="{class_}"></i>'
    )


@register.filter
def user_role_label(user):
    if user.is_portal_admin:
        return "Administrador"
    if user.is_guardian_admin:
        return "Guardian Admin"
    if user.is_nivel2:
        return "N2"
    return "Agente"