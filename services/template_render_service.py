def render_template(template_str: str, context: dict) -> str:
    """
    MVP: basic string replacement.
    Future: Use Jinja2.
    """
    from jinja2 import Template
    t = Template(template_str)
    return t.render(**context)
