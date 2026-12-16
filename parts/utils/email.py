from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string

# ================= ADMIN: PART REQUEST RECEIVED =================

def send_admin_part_request_notification(part_request):

    subject = f"🔧 New Part Request - {part_request.id}"

    message = f"""
    A new part request has been submitted.

    ==============================
    CUSTOMER INFORMATION
    ==============================

    Customer: {part_request.customer_name}
    Phone: {part_request.phone}
    Email: {part_request.email or 'Not provided'}


    ==============================
    VEHICLE INFORMATION
    ==============================

    Make: {part_request.vehicle_make}
    Model: {part_request.vehicle_model}
    Year: {part_request.vehicle_year or 'Not specified'}
    Engine: {part_request.engine_size or 'Not specified'}
    Fuel Type: {part_request.fuel_type or 'Not specified'}


    ==============================
    PART INFORMATION
    ==============================

    Part Name: {part_request.part_name}
    OEM Number: {part_request.oem_number or 'Not provided'}
    Quantity: {part_request.quantity}
    Urgency: {part_request.urgency}
    Preferred Part: {part_request.preferred_part}


    ==============================
    ADDITIONAL NOTES
    ==============================

    {part_request.notes or 'No additional notes provided.'}


    ==============================
    Please review the request and contact the customer.

    {settings.COMPANY_NAME}
    """

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.ADMIN_EMAIL],
    )

    # ==========================================
    # ATTACH UPLOADED PHOTOS
    # ==========================================

    for field_name in [
        "part_photo",
        "old_part_photo",
        "vin_photo",
    ]:

        uploaded_file = getattr(
            part_request,
            field_name,
            None
        )

        if uploaded_file:

            try:

                email.attach_file(
                    uploaded_file.path
                )

            except (FileNotFoundError, ValueError):

                pass

    email.send(fail_silently=False)


# ================= ADMIN: ORDER PLACED =================
def send_admin_order_notification(order):

    subject = f"🛒 New Order Placed - {order.invoice_number}"

    message = f"""
    A new order has been placed.

    Invoice: {order.invoice_number}
    Customer: {order.first_name or ''} {order.last_name or ''}
    Phone: {order.phone}
    Total: KES {order.total}

    Delivery Type: {order.delivery_type}
    City: {order.city}
    """

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.ADMIN_EMAIL],
    )

    email.send(fail_silently=False)

    # log_order_event(
    #     order,
    #     "ADMIN_EMAIL_SENT",
    #     "Admin new order email sent"
    # )


# ================= ADMIN: PAYMENT RECEIVED =================
def send_admin_payment_notification(order):

    subject = f"💰 Payment Received - {order.invoice_number}"

    message = f"""
    Payment has been successfully completed.

    Invoice: {order.invoice_number}
    Phone: {order.phone}
    Amount: KES {order.total}
    Receipt: {order.mpesa_receipt}

    Status: PAID
    """

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.ADMIN_EMAIL],
    )

    email.send(fail_silently=False)


# ================= CUSTOMER: RECEIPT =================
def send_customer_receipt(order, pdf_file=None):

    # If no email provided, skip
    if not order.email:
        return

    subject = f"Your Receipt - {order.invoice_number}"

    message = f"""
    Dear {order.first_name or 'Customer'},

    Thank you for your order.

    Invoice Number: {order.invoice_number}
    Total Paid: KES {order.total}

    Your payment has been successfully received.

    We will process your order shortly.

    Thank you for choosing us.
    """

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )

    # 🔥 Attach PDF if available
    if pdf_file:
        email.attach(
            f"Invoice_{order.invoice_number}.pdf",
            pdf_file,
            'application/pdf'
        )

    email.send(fail_silently=False)