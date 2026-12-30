import io
import json
from datetime import datetime
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db import transaction
from .models import Inventory, MenuItem, DiningTable, Reservation, Order
from .services import place_order, reserve_table, Conflict

def home(request):
    orders = []

    if request.user.is_authenticated and request.user.is_staff:
        orders = Order.objects.filter(
            status__in=['placed', 'preparing']
        ).select_related('table').prefetch_related(
            'items__menu_item'
        ).order_by('-created_at')

    return render(request, 'operations/home.html', {
        'menu': MenuItem.objects.filter(available=True),
        'tables': DiningTable.objects.filter(active=True),
        'orders': orders
    })

def body(request):
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError()
        return data
    except (ValueError, UnicodeDecodeError):
        raise ValueError('Invalid JSON object.')


def fail(e):
    return JsonResponse(
        {'error': str(e)},
        status=409 if isinstance(e, Conflict) else 400
    )


def staff(request):
    return request.user.is_authenticated and request.user.is_staff


def menu_data(m):
    return {
        'id': m.id,
        'name': m.name,
        'description': m.description,
        'price': str(m.price),
        'available': m.available
    }


@require_http_methods(['GET'])
def menu(request):
    return JsonResponse({
        'menu': [
            menu_data(m)
            for m in MenuItem.objects.filter(available=True)
        ]
    })


@require_http_methods(['GET'])
def tables(request):
    try:
        start = timezone.datetime.fromisoformat(request.GET['start'])
        end = timezone.datetime.fromisoformat(request.GET['end'])

        if timezone.is_naive(start) or timezone.is_naive(end) or end <= start:
            raise ValueError('Use valid timezone-aware start and end.')

    except (KeyError, ValueError) as e:
        return fail(e)

    busy = Reservation.objects.filter(
        cancelled=False,
        start__lt=end,
        end__gt=start
    ).values_list('table_id', flat=True)

    return JsonResponse({
        'tables': [
            {
                'id': t.id,
                'number': t.number,
                'capacity': t.capacity
            }
            for t in DiningTable.objects.filter(
                active=True
            ).exclude(id__in=busy)
        ]
    })


@require_http_methods(['POST'])
def order(request):
    try:
        d = body(request)
        o = place_order(d['table_id'], d['items'])

        return JsonResponse({
            'id': o.id,
            'total': str(o.total),
            'status': o.status
        }, status=201)

    except (ValueError, KeyError, TypeError, DiningTable.DoesNotExist) as e:
        return fail(e)


@require_http_methods(['POST'])
def reserve(request):
    try:
        d = body(request)

        r = reserve_table(
            d['table_id'],
            d['guest'],
            d['guests'],
            datetime.fromisoformat(d['start']),
            datetime.fromisoformat(d['end'])
        )

        return JsonResponse({
            'id': r.id,
            'message': 'Reservation confirmed'
        }, status=201)

    except (ValueError, KeyError, TypeError, DiningTable.DoesNotExist) as e:
        return fail(e)


@require_http_methods(['GET', 'PATCH'])
def inventory(request, pk=None):
    if not staff(request):
        return JsonResponse({'error': 'Staff login required.'}, status=403)

    if request.method == 'GET':
        return JsonResponse({
            'inventory': [
                {
                    'id': s.id,
                    'name': s.name,
                    'quantity': s.quantity,
                    'unit': s.unit,
                    'reorder_level': s.reorder_level
                }
                for s in Inventory.objects.all()
            ]
        })

    try:
        d = body(request)
        qty = d['quantity']

        if type(qty) is not int or qty < 0:
            raise ValueError('Quantity must be a nonnegative integer.')

        with transaction.atomic():
            s = Inventory.objects.select_for_update().get(pk=pk)
            s.quantity = qty
            s.save(update_fields=['quantity'])

        return JsonResponse({
            'id': s.id,
            'quantity': s.quantity
        })

    except (ValueError, KeyError, Inventory.DoesNotExist) as e:
        return fail(e)


@require_http_methods(['POST'])
def order_status(request, pk):
    if not staff(request):
        return JsonResponse(
            {'error': 'Staff login required.'},
            status=403
        )

    try:
        from datetime import timedelta

        d = body(request)
        status = d['status']

        with transaction.atomic():
            o = Order.objects.select_for_update().get(pk=pk)

            allowed = {
                'placed': ['preparing', 'cancelled'],
                'preparing': ['completed', 'cancelled'],
                'completed': [],
                'cancelled': []
            }

            if status not in allowed[o.status]:
                raise Conflict('Invalid status transition.')

            if status == 'preparing':
                minutes = d.get('minutes', 15)

                if type(minutes) is not int or minutes <= 0:
                    raise ValueError('Enter valid preparation time.')

                o.estimated_ready_at = (
                    timezone.now() + timedelta(minutes=minutes)
                )

            o.status = status
            o.save()

        return JsonResponse({
            'id': o.id,
            'status': o.status,
            'estimated_ready_at': o.estimated_ready_at
        })

    except (ValueError, KeyError, Order.DoesNotExist) as e:
        return fail(e)


@require_http_methods(['GET'])
def report(request):
    if not staff(request):
        return JsonResponse(
            {'error': 'Staff login required.'},
            status=403
        )

    from django.db.models import Sum, F

    completed = Order.objects.filter(
        status='completed',
        created_at__date=timezone.localdate()
    )

    return JsonResponse({
        'date': str(timezone.localdate()),
        'completed_orders': completed.count(),
        'sales': str(completed.aggregate(total=Sum('total'))['total'] or 0),
        'low_stock': [
            {
                'name': s.name,
                'quantity': s.quantity,
                'unit': s.unit
            }
            for s in Inventory.objects.filter(
                quantity__lte=F('reorder_level')
            )
        ]
    })


@require_http_methods(['GET'])
def counter_dashboard(request):
    if not staff(request):
        return JsonResponse(
            {'error': 'Staff login required.'},
            status=403
        )

    orders = Order.objects.filter(
        status__in=['placed', 'preparing']
    ).select_related('table').prefetch_related(
        'items__menu_item'
    ).order_by('-created_at')

    return render(
        request,
        'operations/counter.html',
        {'orders': orders}
    )


@require_http_methods(['GET'])
def track_order(request, pk):
    try:
        order = Order.objects.select_related('table').get(pk=pk)

    except Order.DoesNotExist:
        return JsonResponse(
            {'error': 'Order not found.'},
            status=404
        )

    return render(
        request,
        'operations/track_order.html',
        {'order': order}
    )
    
    import io
import qrcode

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required


@staff_member_required
def table_qr_dashboard(request):
    tables = DiningTable.objects.filter(active=True)

    return render(
        request,
        'operations/table_qr.html',
        {'tables': tables}
    )


@staff_member_required
def generate_table_qr(request, table_id):
    table = get_object_or_404(
        DiningTable, id=table_id, active=True
    )

    url = request.build_absolute_uri(
        f'/?table={table.id}'
    )

    qr = qrcode.QRCode(
        box_size=10,
        border=4
    )

    qr.add_data(url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color='black',
        back_color='white'
    )

    buffer = io.BytesIO()
    image.save(buffer, format='PNG')

    response = HttpResponse(
        buffer.getvalue(),
        content_type='image/png'
    )

    if request.GET.get('download') == '1':
        response['Content-Disposition'] = (
            f'attachment; filename="Table_{table.number}_QR.png"'
        )

    return response