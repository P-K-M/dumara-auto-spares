from parts.models import OrderTimeline


def log_order_event(order, event_type, description):

    OrderTimeline.objects.create(
        order=order,
        event_type=event_type,
        description=description
    )