from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


# =========================================================
# BASE EMAIL SENDER
# =========================================================

def send_email(
    subject,
    recipient_list,
    template_name,
    context,
    pdf_file=None,
    pdf_filename=None
):

    html_content = render_to_string(
        template_name,
        context
    )

    email = EmailMultiAlternatives(
        subject=subject,
        body=html_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
    )

    email.attach_alternative(
        html_content,
        "text/html"
    )

    # ================= PDF ATTACHMENT =================

    if pdf_file and pdf_filename:

        email.attach(
            pdf_filename,
            pdf_file,
            "application/pdf"
        )

    email.send(fail_silently=False)


# =========================================================
# ADMIN: NEW ORDER
# =========================================================

def send_admin_order_notification(order):

    send_email(

        subject=f"🛒 New Order - {order.invoice_number}",

        recipient_list=[settings.ADMIN_EMAIL],

        template_name="emails/new_order_admin.html",

        context={
            "order": order
        }
    )


# =========================================================
# ADMIN: PAYMENT RECEIVED
# =========================================================

def send_admin_payment_notification(order):

    send_email(

        subject=f"💰 Payment Received - {order.invoice_number}",

        recipient_list=[settings.ADMIN_EMAIL],

        template_name="emails/order_confirmation.html",

        context={
            "order": order
        }
    )


# =========================================================
# CUSTOMER RECEIPT
# =========================================================

def send_customer_receipt(order, pdf_file=None):

    if not order.email:
        return

    send_email(

        subject=f"Receipt - {order.invoice_number}",

        recipient_list=[order.email],

        template_name="emails/order_confirmation.html",

        context={
            "order": order
        },

        pdf_file=pdf_file,

        pdf_filename=f"Invoice_{order.invoice_number}.pdf"
    )


# =========================================================
# ORDER SHIPPED
# =========================================================

def send_order_shipped_notification(order):

    if not order.email:
        return

    send_email(

        subject=f"Order Shipped - {order.invoice_number}",

        recipient_list=[order.email],

        template_name="emails/order_shipped.html",

        context={
            "order": order
        }
    )