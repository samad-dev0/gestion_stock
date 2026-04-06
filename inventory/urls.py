from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    
    path('categories/', views.CategoryListView.as_view(), name='category-list'),
    path('categories/add/', views.CategoryCreateView.as_view(), name='category-add'),
    path('categories/<int:pk>/edit/', views.CategoryUpdateView.as_view(), name='category-edit'),
    path('categories/<int:pk>/delete/', views.CategoryDeleteView.as_view(), name='category-delete'),
    
    path('produits/', views.ProductListView.as_view(), name='product-list'),
    path('produits/add/', views.ProductCreateView.as_view(), name='product-add'),
    path('produits/<int:pk>/edit/', views.ProductUpdateView.as_view(), name='product-edit'),
    path('produits/<int:pk>/delete/', views.ProductDeleteView.as_view(), name='product-delete'),
    
    # Panier & Ventes
    path('vendre/', views.pos_view, name='pos-view'),
    path('ventes/', views.VenteListView.as_view(), name='vente-list'),
    path('panier/', views.cart_detail, name='cart-detail'),
    path('panier/add/<int:product_id>/', views.cart_add, name='cart-add'),
    path('panier/remove/<int:product_id>/', views.cart_remove, name='cart-remove'),
    path('panier/validate/', views.cart_validate, name='cart-validate'),
    path('facture/<str:facture_id>/', views.receipt_detail, name='receipt-detail'),
    
    path('rapports/', views.reports_home, name='reports-home'),
    path('rapports/print/', views.print_finance_report, name='print-report'),
]
