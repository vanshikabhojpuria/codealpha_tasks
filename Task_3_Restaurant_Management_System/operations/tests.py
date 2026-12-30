from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Inventory,MenuItem,DiningTable,Reservation,Order
from .services import place_order,reserve_table,Conflict

class RestaurantTests(TestCase):
    def setUp(self):
        self.stock=Inventory.objects.create(name='Portions',quantity=5)
        self.menu=MenuItem.objects.create(name='Pizza',price=100,ingredient=self.stock)
        self.table=DiningTable.objects.create(number=1,capacity=4)
        self.start=timezone.now()+timedelta(days=1)
        self.end=self.start+timedelta(hours=1)
    def test_menu(self):
        self.assertEqual(self.client.get('/api/menu/').json()['menu'][0]['name'],'Pizza')
    def test_order_stock_and_total(self):
        o=place_order(self.table.id,[{'menu_item_id':self.menu.id,'quantity':2}])
        self.stock.refresh_from_db(); self.assertEqual(self.stock.quantity,3); self.assertEqual(o.total,200)
    def test_insufficient_stock(self):
        with self.assertRaises(Conflict): place_order(self.table.id,[{'menu_item_id':self.menu.id,'quantity':6}])
        self.stock.refresh_from_db(); self.assertEqual(self.stock.quantity,5); self.assertFalse(Order.objects.exists())
    def test_reservation_overlap_and_capacity(self):
        reserve_table(self.table.id,'Guest',2,self.start,self.end)
        with self.assertRaises(Conflict): reserve_table(self.table.id,'Other',2,self.start,self.end)
        with self.assertRaises(Conflict): reserve_table(self.table.id,'Other',5,self.end,self.end+timedelta(hours=1))
    def test_available_tables(self):
        reserve_table(self.table.id,'Guest',2,self.start,self.end)
        r=self.client.get('/api/tables/available/',{'start':self.start.isoformat(),'end':self.end.isoformat()})
        self.assertEqual(r.json()['tables'],[])
    def test_inventory_requires_staff(self):
        self.assertEqual(self.client.get('/api/inventory/').status_code,403)
    def test_staff_inventory_update(self):
        u=get_user_model().objects.create_user(username='staff',password='test12345',is_staff=True)
        self.client.force_login(u)
        r=self.client.patch('/api/inventory/%s/'%self.stock.id,data='{"quantity": 8}',content_type='application/json')
        self.assertEqual(r.status_code,200); self.stock.refresh_from_db(); self.assertEqual(self.stock.quantity,8)
