from django.contrib import admin
from .models import Client, Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1
    fields = ['description', 'hsn_code', 'quantity', 'unit_price']
    readonly_fields = []


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'phone', 'gstin', 'city', 'state', 'created_at']
    search_fields = ['name', 'email', 'gstin']
    list_filter = ['state']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'client', 'status', 'issue_date', 'due_date', 'grand_total_display']
    list_filter = ['status', 'issue_date']
    search_fields = ['invoice_number', 'client__name']
    readonly_fields = ['invoice_number', 'created_at', 'updated_at']
    inlines = [InvoiceItemInline]

    def grand_total_display(self, obj):
        return f'₹{obj.grand_total:,.2f}'
    grand_total_display.short_description = 'Grand Total'


@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'description', 'quantity', 'unit_price', 'line_total_display']
    search_fields = ['description', 'invoice__invoice_number']

    def line_total_display(self, obj):
        return f'₹{obj.line_total:,.2f}'
    line_total_display.short_description = 'Line Total'
