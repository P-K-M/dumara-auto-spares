from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Order, OrderItem

from .utils.email import (
    send_admin_payment_notification,
    send_customer_receipt
)

from .utils.invoice import generate_invoice_pdf


@receiver(post_save, sender=Order)
def order_payment_notifications(sender, instance, created, **kwargs):

    """
    Trigger notifications after successful payment.
    """

    # Ignore new order creation
    if created:
        return

    # ONLY run for successful payments
    if instance.payment_status != "PAID":
        return

    # Prevent duplicate email sending
    if not instance.mpesa_receipt:
        return

    try:

        items = OrderItem.objects.filter(order=instance)

        # ================= PDF =================

        pdf_file = None

        try:

            pdf_file = generate_invoice_pdf(instance, items)

        except Exception as e:

            print("❌ PDF generation error:", e)

        # ================= ADMIN EMAIL =================

        try:

            send_admin_payment_notification(instance)

        except Exception as e:

            print("❌ Admin email error:", e)

        # ================= CUSTOMER EMAIL =================

        try:

            send_customer_receipt(instance, pdf_file)

        except Exception as e:

            print("❌ Customer email error:", e)

        print(f"✅ Payment notifications sent for {instance.invoice_number}")

    except Exception as e:

        print("❌ Signal error:", e)