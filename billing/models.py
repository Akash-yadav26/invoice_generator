from django.db import models
from django.utils import timezone
import uuid


class Client(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    gstin = models.CharField(max_length=15, blank=True, verbose_name="GSTIN")
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_invoice_count(self):
        return self.invoices.count()


class Invoice(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
        ('OVERDUE', 'Overdue'),
    ]

    invoice_number = models.CharField(max_length=50, unique=True, blank=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name='invoices')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    issue_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    notes = models.TextField(blank=True, help_text="Additional notes for the client")
    terms = models.TextField(blank=True, help_text="Terms and conditions")

    # Tax fields (stored for record-keeping)
    cgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=9.00)
    sgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=9.00)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Invoice #{self.invoice_number} — {self.client.name}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self._generate_invoice_number()
        super().save(*args, **kwargs)

    def _generate_invoice_number(self):
        year = timezone.now().year
        count = Invoice.objects.filter(
            created_at__year=year
        ).count() + 1
        return f"INV-{year}-{str(count).zfill(4)}"

    # ── Calculated properties ──────────────────────────────────────────────

    @property
    def subtotal(self):
        return sum(item.line_total for item in self.items.all())

    @property
    def cgst_amount(self):
        return round(self.subtotal * (self.cgst_rate / 100), 2)

    @property
    def sgst_amount(self):
        return round(self.subtotal * (self.sgst_rate / 100), 2)

    @property
    def total_tax(self):
        return self.cgst_amount + self.sgst_amount

    @property
    def grand_total(self):
        return self.subtotal + self.total_tax

    @property
    def is_overdue(self):
        from datetime import date
        return self.due_date < date.today() and self.status not in ('PAID', 'CANCELLED')

    @property
    def status_badge_class(self):
        mapping = {
            'DRAFT': 'badge-draft',
            'PENDING': 'badge-pending',
            'PAID': 'badge-paid',
            'CANCELLED': 'badge-cancelled',
            'OVERDUE': 'badge-overdue',
        }
        return mapping.get(self.status, 'badge-draft')


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=300)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    hsn_code = models.CharField(max_length=20, blank=True, verbose_name="HSN/SAC Code")

    class Meta:
        order_with_respect_to = 'invoice'

    def __str__(self):
        return f"{self.description} × {self.quantity}"

    @property
    def line_total(self):
        return round(self.quantity * self.unit_price, 2)
