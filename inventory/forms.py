from django import forms
from .models import Category, Product, Vente

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['nom']

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['nom', 'code', 'categorie', 'quantite', 'prix_unitaire']

class VenteForm(forms.ModelForm):
    class Meta:
        model = Vente
        fields = ['produit', 'quantite']

    def clean_quantite(self):
        quantite = self.cleaned_data.get('quantite')
        if quantite <= 0:
            raise forms.ValidationError("La quantité doit être supérieure à zéro.")
        return quantite

    def clean(self):
        cleaned_data = super().clean()
        produit = cleaned_data.get('produit')
        quantite = cleaned_data.get('quantite')

        if produit and quantite:
            if produit.est_epuise:
                raise forms.ValidationError("Produit en rupture de stock.")
            if produit.quantite < quantite:
                raise forms.ValidationError(f"Stock insuffisant. Il ne reste que {produit.quantite} unité(s) de ce produit.")
                
        return cleaned_data
