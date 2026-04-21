from django.template.loader import get_template
from django.http import HttpResponse
from xhtml2pdf import pisa


def render_to_pdf(template_src, context_dict=None):
    """Render an HTML template to a PDF and return an HttpResponse."""
    if context_dict is None:
        context_dict = {}
    template = get_template(template_src)
    html = template.render(context_dict)
    response = HttpResponse(content_type='application/pdf')
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse(f'PDF generation error: {pisa_status.err}', status=500)
    return response
