from django.core.management.base import BaseCommand
from operations.models import Inventory, MenuItem, DiningTable
class Command(BaseCommand):
    help='Create sample menu, inventory and tables (safe to run repeatedly).'
    def handle(self,*args,**kwargs):
        for n,cap in [(1,2),(2,4),(3,6)]: DiningTable.objects.get_or_create(number=n,defaults={'capacity':cap})
        for name,price,stock in [('Pizza','249.00',30),('Burger','149.00',40),('Pasta','199.00',25),('Coffee','99.00',50)]:
            inv,_=Inventory.objects.get_or_create(name=name+' portions',defaults={'quantity':stock,'unit':'portions','reorder_level':5})
            MenuItem.objects.get_or_create(name=name,defaults={'price':price,'ingredient':inv,'units_per_item':1,'description':'Freshly prepared '+name.lower()})
        self.stdout.write(self.style.SUCCESS('Demo data ready.'))
