from django.db import transaction
from django.utils import timezone
from .models import Inventory, MenuItem, DiningTable, Reservation, Order, OrderItem

class Conflict(ValueError): pass

@transaction.atomic
def place_order(table_id, items):
    table=DiningTable.objects.select_for_update().get(pk=table_id, active=True)
    if not isinstance(items,list) or not items or len(items)>100: raise ValueError('Provide 1 to 100 order items.')
    counts={}
    for item in items:
        if not isinstance(item,dict): raise ValueError('Invalid item.')
        mid=item.get('menu_item_id'); qty=item.get('quantity')
        if type(mid) is not int or type(qty) is not int or not 1<=qty<=100: raise ValueError('Invalid item ID or quantity.')
        counts[mid]=counts.get(mid,0)+qty
    menu=list(MenuItem.objects.select_related('ingredient').filter(pk__in=counts,available=True))
    if len(menu)!=len(counts): raise ValueError('Menu item unavailable.')
    needed={}
    for m in menu: needed[m.ingredient_id]=needed.get(m.ingredient_id,0)+m.units_per_item*counts[m.id]
    stock=list(Inventory.objects.select_for_update().filter(pk__in=needed).order_by('pk'))
    for s in stock:
        if s.quantity<needed[s.id]: raise Conflict('Insufficient stock: '+s.name)
    for s in stock:
        s.quantity-=needed[s.id]; s.save(update_fields=['quantity'])
    total=sum(m.price*counts[m.id] for m in menu)
    order=Order.objects.create(table=table,total=total)
    OrderItem.objects.bulk_create([OrderItem(order=order,menu_item=m,quantity=counts[m.id],unit_price=m.price) for m in menu])
    return order

@transaction.atomic
def reserve_table(table_id,guest,guests,start,end):
    if not isinstance(guest,str) or not guest.strip() or len(guest)>120: raise ValueError('Enter guest name.')
    if type(guests) is not int or guests<1: raise ValueError('Invalid guest count.')
    if not start or not end or timezone.is_naive(start) or timezone.is_naive(end) or start<timezone.now() or end<=start: raise ValueError('Invalid reservation time.')
    table=DiningTable.objects.select_for_update().get(pk=table_id,active=True)
    if guests>table.capacity: raise Conflict('Table capacity exceeded.')
    if Reservation.objects.filter(table=table,cancelled=False,start__lt=end,end__gt=start).exists(): raise Conflict('Table already reserved for this time.')
    return Reservation.objects.create(table=table,guest=guest.strip(),guests=guests,start=start,end=end)
