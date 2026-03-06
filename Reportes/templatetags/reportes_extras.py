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


@register.filter
def chunk(iterable, size):
    """
    Divide una lista en bloques de tamaño 'size'.
    Ej:
      [1,2,3,4,5,6] |chunk:4
      => [[1,2,3,4],[5,6]]
    """
    try:
        size = int(size)
    except Exception:
        return [iterable]

    iterable = list(iterable) if iterable else []
    return [iterable[i:i+size] for i in range(0, len(iterable), size)]