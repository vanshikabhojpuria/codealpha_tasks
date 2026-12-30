from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('api/menu/', views.menu),

    path('api/tables/available/', views.tables),

    path('api/orders/', views.order),

    path('api/reservations/', views.reserve),

    path('api/inventory/', views.inventory),

    path('api/inventory/<int:pk>/', views.inventory),

    path('api/orders/<int:pk>/status/', views.order_status),

    path('api/reports/daily/', views.report),

    path('counter/', views.counter_dashboard, name='counter'),

    path('track/<int:pk>/', views.track_order, name='track_order'),

    # QR Code Dashboard
    path('table-qr/', views.table_qr_dashboard, name='table_qr'),

    # Generate Table QR Code
    path('table-qr/image/<int:table_id>/',
         views.generate_table_qr, name='generate_table_qr'),
]