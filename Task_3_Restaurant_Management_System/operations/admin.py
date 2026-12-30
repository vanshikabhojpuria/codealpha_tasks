from django.contrib import admin
from .models import Inventory, MenuItem, DiningTable, Reservation, Order, OrderItem
admin.site.register(Inventory)
admin.site.register(MenuItem)
admin.site.register(DiningTable)
admin.site.register(Reservation)
class OrderItemInline(admin.TabularInline):
    model=OrderItem
    extra=0
    readonly_fields=('menu_item','quantity','unit_price')
    def has_add_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display=('id','table','status','total','created_at')
    readonly_fields=('table','status','total','created_at')
    inlines=[OrderItemInline]
    def has_add_permission(self,request): return False
    def has_delete_permission(self,request,obj=None): return False
