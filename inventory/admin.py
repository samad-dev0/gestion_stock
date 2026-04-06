from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Category, Product, Vente, Facture

class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ['username', 'email', 'role', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('Rôle personnalisé', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Rôle personnalisé', {'fields': ('role',)}),
    )

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('nom',)
    search_fields = ('nom',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('code', 'nom', 'categorie', 'quantite', 'prix_unitaire', 'valeur_stock', 'date_ajout')
    list_filter = ('categorie', 'date_ajout')
    search_fields = ('code', 'nom')

@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ('produit', 'quantite', 'prix_unitaire', 'montant_total', 'date', 'utilisateur')
    list_filter = ('date', 'utilisateur')
    search_fields = ('produit__nom', 'produit__code')

@admin.register(Facture)
class FactureAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'utilisateur', 'total_montant')
    list_filter = ('date', 'utilisateur')
    search_fields = ('id',)

admin.site.register(User, CustomUserAdmin)
