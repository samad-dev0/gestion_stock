from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Category, Product, Vente, Facture
from .forms import CategoryForm, ProductForm, VenteForm
from django.db import transaction
from django.db.models import F, Sum, Q
from django.utils import timezone
from django.http import HttpResponse
import datetime

@login_required
def dashboard(request):
    total_products_count = Product.objects.count()
    low_stock_products = Product.objects.filter(quantite__lt=5).count()
    recent_ventes = Vente.objects.select_related('produit', 'utilisateur').order_by('-date')[:5]
    
    context = {
        'total_products': total_products_count,
        'low_stock_products': low_stock_products,
        'recent_ventes': recent_ventes,
    }

    if request.user.is_admin():
        valeur_totale_stock = sum(p.valeur_stock for p in Product.objects.all())
        today = timezone.now().date()
        ventes_du_jour = Vente.objects.filter(date__date=today).aggregate(Sum('montant_total'))['montant_total__sum'] or 0
        total_ventes = Vente.objects.aggregate(Sum('montant_total'))['montant_total__sum'] or 0
        
        context.update({
            'valeur_totale_stock': valeur_totale_stock,
            'ventes_jour': ventes_du_jour,
            'total_ventes': total_ventes,
        })
        
    return render(request, 'inventory/dashboard.html', context)

# --- CATEGORIES ---
class CategoryListView(LoginRequiredMixin, ListView):
    model = Category
    template_name = 'inventory/category_list.html'
    context_object_name = 'categories'

class CategoryCreateView(LoginRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = 'inventory/category_form.html'
    success_url = reverse_lazy('category-list')

class CategoryUpdateView(LoginRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = 'inventory/category_form.html'
    success_url = reverse_lazy('category-list')

class CategoryDeleteView(LoginRequiredMixin, DeleteView):
    model = Category
    template_name = 'inventory/category_confirm_delete.html'
    success_url = reverse_lazy('category-list')

# --- PRODUITS ---
class ProductListView(LoginRequiredMixin, ListView):
    model = Product
    template_name = 'inventory/product_list.html'
    context_object_name = 'products'

    def get_queryset(self):
        queryset = super().get_queryset()
        sort = self.request.GET.get('sort')
        if sort == 'date_asc':
            queryset = queryset.order_by('date_ajout')
        elif sort == 'date_desc':
            queryset = queryset.order_by('-date_ajout')
        return queryset

class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'
    success_url = reverse_lazy('product-list')

class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'
    success_url = reverse_lazy('product-list')

class ProductDeleteView(LoginRequiredMixin, DeleteView):
    model = Product
    template_name = 'inventory/product_confirm_delete.html'
    success_url = reverse_lazy('product-list')

# --- VENTES ---
class VenteListView(LoginRequiredMixin, ListView):
    model = Vente
    template_name = 'inventory/vente_list.html'
    context_object_name = 'ventes'

# --- POS (VENTE RAPIDE) ---
@login_required
def pos_view(request):
    categories = Category.objects.all()
    products = Product.objects.filter(quantite__gt=0)
    
    category_id = request.GET.get('category')
    search_query = request.GET.get('search')
    
    if category_id:
        products = products.filter(categorie_id=category_id)
    
    if search_query:
        products = products.filter(
            Q(nom__icontains=search_query) | 
            Q(code__icontains=search_query)
        )
        
    context = {
        'categories': categories,
        'products': products,
        'selected_category': category_id,
        'search_query': search_query,
    }
    return render(request, 'inventory/pos.html', context)

# --- PANIER (CART) LOGIC ---
@login_required
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product.quantite <= 0:
        messages.error(request, f"Le produit {product.nom} est épuisé.")
        return redirect('pos-view')
    
    qty = 1
    if request.method == 'POST':
        try:
            qty = int(request.POST.get('quantity', 1))
        except ValueError:
            qty = 1
            
    if qty <= 0:
        messages.error(request, "La quantité doit être supérieure à 0.")
        return redirect('pos-view')

    cart = request.session.get('cart', {})
    pid = str(product_id)
    
    current_in_cart = cart.get(pid, {}).get('quantity', 0)
    if current_in_cart + qty > product.quantite:
        messages.warning(request, f"Stock insuffisant pour {product.nom} (Max: {product.quantite}).")
        return redirect('pos-view')

    if pid in cart:
        cart[pid]['quantity'] += qty
    else:
        cart[pid] = {
            'name': product.nom,
            'price': str(product.prix_unitaire),
            'quantity': qty
        }
    
    request.session['cart'] = cart
    messages.success(request, f"{qty}x {product.nom} ajouté au panier.")
    
    return redirect(request.META.get('HTTP_REFERER', 'pos-view'))

@login_required
def cart_detail(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    
    for pid, item in cart.items():
        subtotal = float(item['price']) * item['quantity']
        total += subtotal
        cart_items.append({
            'id': pid,
            'name': item['name'],
            'price': item['price'],
            'quantity': item['quantity'],
            'subtotal': subtotal
        })
        
    return render(request, 'inventory/cart_detail.html', {'cart_items': cart_items, 'total': total})

@login_required
def cart_remove(request, product_id):
    cart = request.session.get('cart', {})
    pid = str(product_id)
    if pid in cart:
        del cart[pid]
        request.session['cart'] = cart
    return redirect('cart-detail')

@login_required
@transaction.atomic
def cart_validate(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, "Votre panier est vide.")
        return redirect('product-list')
    
    items_to_create = []
    total_invoice = 0
    
    for pid, item in cart.items():
        product = get_object_or_404(Product, id=pid)
        if product.quantite < item['quantity']:
            messages.error(request, f"Stock insuffisant pour {product.nom} ({product.quantite} disponibles).")
            return redirect('cart-detail')
        
        items_to_create.append((product, item['quantity']))
        total_invoice += product.prix_unitaire * item['quantity']

    now = timezone.now()
    facture_id = f"FAC-{now.strftime('%Y%m%d%H%M%S')}"
    facture = Facture.objects.create(
        id=facture_id,
        date=now,
        utilisateur=request.user,
        total_montant=total_invoice
    )

    for product, qty in items_to_create:
        Vente.objects.create(
            facture=facture,
            produit=product,
            quantite=qty,
            prix_unitaire=product.prix_unitaire,
            montant_total=product.prix_unitaire * qty,
            utilisateur=request.user,
            date=now
        )
        product.quantite = F('quantite') - qty
        product.save()

    request.session['cart'] = {}
    messages.success(request, "Vente validée avec succès !")
    return redirect('receipt-detail', facture_id=facture.id)

@login_required
def receipt_detail(request, facture_id):
    facture = get_object_or_404(Facture, id=facture_id)
    return render(request, 'inventory/receipt_detail.html', {'facture': facture})

# --- RAPPORTS FINANCE ---
@login_required
def print_finance_report(request):
    if not request.user.is_admin():
        return HttpResponse("Accès refusé", status=403)
        
    ventes = Vente.objects.filter()
    total_ventes = ventes.aggregate(Sum('montant_total'))['montant_total__sum'] or 0
    quantites_vendues = ventes.aggregate(Sum('quantite'))['quantite__sum'] or 0
    
    context = {
        'ventes': ventes.order_by('-date')[:50],
        'total_ventes': total_ventes,
        'quantites_vendues': quantites_vendues,
    }
    return render(request, 'inventory/report_print.html', context)

@login_required
def reports_home(request):
    if not request.user.is_admin():
        return HttpResponse("Accès refusé", status=403)
    return render(request, 'inventory/reports.html')
