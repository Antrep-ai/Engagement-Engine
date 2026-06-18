from services.template_render_service import render_template

def test_render_template():
    template = "Hello {{ name }}, welcome to {{ company }}."
    context = {"name": "Jane", "company": "Project Alpha"}
    rendered = render_template(template, context)
    assert rendered == "Hello Jane, welcome to Project Alpha."
