from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import HttpResponse
from django.utils import timezone
from decimal import Decimal

from .models import Client, Invoice, InvoiceItem
from .forms import ClientForm, InvoiceForm, InvoiceItemFormSet
from .utils import render_to_pdf


# ── Dashboard ──────────────────────────────────────────────────────────────

def dashboard(request):
    invoices = Invoice.objects.select_related('client').all()

    # Stats
    total_invoices = invoices.count()
    paid_invoices = invoices.filter(status='PAID')
    pending_invoices = invoices.filter(status='PENDING')
    draft_invoices = invoices.filter(status='DRAFT')

    total_revenue = sum(inv.grand_total for inv in paid_invoices)
    total_pending = sum(inv.grand_total for inv in pending_invoices)
    total_clients = Client.objects.count()

    recent_invoices = invoices[:8]

    context = {
        'total_invoices': total_invoices,
        'paid_count': paid_invoices.count(),
        'pending_count': pending_invoices.count(),
        'draft_count': draft_invoices.count(),
        'total_revenue': total_revenue,
        'total_pending_amount': total_pending,
        'total_clients': total_clients,
        'recent_invoices': recent_invoices,
        'page_title': 'Dashboard',
    }
    return render(request, 'billing/dashboard.html', context)


# ── Invoice List ───────────────────────────────────────────────────────────

def invoice_list(request):
    invoices = Invoice.objects.select_related('client').all()

    # Search
    q = request.GET.get('q', '')
    if q:
        invoices = invoices.filter(
            Q(invoice_number__icontains=q) |
            Q(client__name__icontains=q)
        )

    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter:
        invoices = invoices.filter(status=status_filter)

    context = {
        'invoices': invoices,
        'q': q,
        'status_filter': status_filter,
        'status_choices': Invoice.STATUS_CHOICES,
        'page_title': 'Invoices',
    }
    return render(request, 'billing/invoice_list.html', context)


# ── Invoice Detail ─────────────────────────────────────────────────────────

def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice.objects.select_related('client').prefetch_related('items'), pk=pk)
    context = {
        'invoice': invoice,
        'page_title': f'Invoice #{invoice.invoice_number}',
    }
    return render(request, 'billing/invoice_detail.html', context)


# ── Invoice Create ─────────────────────────────────────────────────────────

def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save()
            formset.instance = invoice
            formset.save()
            messages.success(request, f'Invoice #{invoice.invoice_number} created successfully!')
            return redirect('invoice_detail', pk=invoice.pk)
    else:
        form = InvoiceForm(initial={
            'issue_date': timezone.now().date(),
            'due_date': timezone.now().date() + timezone.timedelta(days=30),
        })
        formset = InvoiceItemFormSet()

    context = {
        'form': form,
        'formset': formset,
        'clients': Client.objects.all(),
        'page_title': 'Create Invoice',
        'action': 'Create',
    }
    return render(request, 'billing/invoice_form.html', context)


# ── Invoice Update ─────────────────────────────────────────────────────────

def invoice_update(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f'Invoice #{invoice.invoice_number} updated!')
            return redirect('invoice_detail', pk=invoice.pk)
    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)

    context = {
        'form': form,
        'formset': formset,
        'invoice': invoice,
        'page_title': f'Edit Invoice #{invoice.invoice_number}',
        'action': 'Update',
    }
    return render(request, 'billing/invoice_form.html', context)


# ── Invoice Delete ─────────────────────────────────────────────────────────

def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        num = invoice.invoice_number
        invoice.delete()
        messages.success(request, f'Invoice #{num} deleted.')
        return redirect('invoice_list')
    return render(request, 'billing/invoice_confirm_delete.html', {'invoice': invoice, 'page_title': 'Delete Invoice'})


# ── PDF Download ───────────────────────────────────────────────────────────

def invoice_pdf(request, pk):
    invoice = get_object_or_404(Invoice.objects.select_related('client').prefetch_related('items'), pk=pk)
    response = render_to_pdf('billing/invoice_pdf.html', {'invoice': invoice})
    response['Content-Disposition'] = f'attachment; filename="Invoice-{invoice.invoice_number}.pdf"'
    return response


# ── Mark Paid ──────────────────────────────────────────────────────────────

def invoice_mark_paid(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    invoice.status = 'PAID'
    invoice.save()
    messages.success(request, f'Invoice #{invoice.invoice_number} marked as Paid!')
    return redirect('invoice_detail', pk=pk)


# ── Client Views ───────────────────────────────────────────────────────────

def client_list(request):
    clients = Client.objects.all()
    q = request.GET.get('q', '')
    if q:
        clients = clients.filter(Q(name__icontains=q) | Q(email__icontains=q))
    context = {'clients': clients, 'q': q, 'page_title': 'Clients'}
    return render(request, 'billing/client_list.html', context)


def client_create(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Client "{client.name}" created!')
            return redirect('client_list')
    else:
        form = ClientForm()
    return render(request, 'billing/client_form.html', {'form': form, 'page_title': 'Add Client', 'action': 'Add'})


def client_update(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, f'Client "{client.name}" updated!')
            return redirect('client_list')
    else:
        form = ClientForm(instance=client)
    return render(request, 'billing/client_form.html', {'form': form, 'client': client, 'page_title': 'Edit Client', 'action': 'Update'})


def client_delete(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        client.delete()
        messages.success(request, 'Client deleted.')
        return redirect('client_list')
    return render(request, 'billing/client_confirm_delete.html', {'client': client, 'page_title': 'Delete Client'})
