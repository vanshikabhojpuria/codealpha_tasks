from django.db import models
from django.core.validators import MinValueValidator

class Inventory(models.Model):
    name=models.CharField(max_length=100, unique=True)
    unit=models.CharField(max_length=30, default='units')
    quantity=models.PositiveIntegerField(default=0)
    reorder_level=models.PositiveIntegerField(default=5)
    def __str__(self): return self.name

class MenuItem(models.Model):
    name=models.CharField(max_length=120, unique=True)
    description=models.TextField(blank=True)
    price=models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(0)])
    available=models.BooleanField(default=True)
    ingredient=models.ForeignKey(Inventory,on_delete=models.PROTECT,related_name='menu_items')
    units_per_item=models.PositiveIntegerField(default=1,validators=[MinValueValidator(1)])
    def __str__(self): return self.name

class DiningTable(models.Model):
    number=models.PositiveIntegerField(unique=True)
    capacity=models.PositiveIntegerField(validators=[MinValueValidator(1)])
    active=models.BooleanField(default=True)
    def __str__(self): return f'Table {self.number}'

class Reservation(models.Model):
    table=models.ForeignKey(DiningTable,on_delete=models.PROTECT,related_name='reservations')
    guest=models.CharField(max_length=120)
    guests=models.PositiveIntegerField(validators=[MinValueValidator(1)])
    start=models.DateTimeField()
    end=models.DateTimeField()
    cancelled=models.BooleanField(default=False)
    def __str__(self): return f'{self.guest} - {self.table}'

class Order(models.Model):
    class Status(models.TextChoices):
        PLACED='placed','Placed'
        PREPARING='preparing','Preparing'
        COMPLETED='completed','Completed'
        CANCELLED='cancelled','Cancelled'
    table=models.ForeignKey(DiningTable,on_delete=models.PROTECT,related_name='orders')
    created_at=models.DateTimeField(auto_now_add=True)
    status=models.CharField(max_length=15,choices=Status.choices,default=Status.PLACED)
    total=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    estimated_ready_at=models.DateTimeField(null=True, blank=True)
    def __str__(self): return f'Order #{self.pk}'

class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    menu_item=models.ForeignKey(MenuItem,on_delete=models.PROTECT)
    quantity=models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price=models.DecimalField(max_digits=10,decimal_places=2)
    def __str__(self): return f'{self.quantity} x {self.menu_item}'
