from django import template

register = template.Library()

@register.filter
def get_item(d, key):
    # evita crash si d viene como None, "", lista, etc.
    if d is None:
        return None
    if hasattr(d, "get"):
        return d.get(key)
    return None