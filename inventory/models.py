from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrateur'),
        ('MANAGER', 'Gestionnaire de stock'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='MANAGER')

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def is_admin(self):
        return self.role == 'ADMIN' or self.is_superuser

    def save(self, *args, **kwargs):
        if self.role == 'MANAGER':
            self.is_staff = False
            self.is_superuser = False
        elif self.role == 'ADMIN':
            self.is_staff = True
            self.is_superuser = True
        super().save(*args, **kwargs)


class Category(models.Model):
    nom = models.CharField(max_length=100, unique=True, verbose_name="Nom de la catégorie")

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"

    def __str__(self):
        return self.nom


class Product(models.Model):
    nom = models.CharField(max_length=200, verbose_name="Nom du produit")
    code = models.CharField(max_length=50, unique=True, verbose_name="Code produit")
    categorie = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name="produits", verbose_name="Catégorie")
    quantite = models.PositiveIntegerField(default=0, verbose_name="Quantité en stock")
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix unitaire", default=0.00)
    date_ajout = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ['-date_ajout']

    @property
    def valeur_stock(self):
        return self.quantite * self.prix_unitaire

    @property
    def est_epuise(self):
        return self.quantite <= 0

    def __str__(self):
        return f"[{self.code}] {self.nom}"


class Facture(models.Model):
    id = models.CharField(max_length=20, primary_key=True, verbose_name="N° Facture")
    date = models.DateTimeField(default=timezone.now, verbose_name="Date")
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Caissier")
    total_montant = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Total", default=0.00)

    class Meta:
        verbose_name = "Facture"
        verbose_name_plural = "Factures"
        ordering = ['-date']

    def __str__(self):
        return f"Facture {self.id} ({self.date.strftime('%d/%m/%Y')})"

class Vente(models.Model):
    facture = models.ForeignKey(Facture, on_delete=models.CASCADE, related_name="lignes", null=True, blank=True)
    produit = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="ventes")
    quantite = models.PositiveIntegerField(verbose_name="Quantité vendue")
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix unitaire applicable", default=0.00)
    montant_total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant total", default=0.00)
    date = models.DateTimeField(default=timezone.now, verbose_name="Date de la vente")
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Vendeur")

    class Meta:
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"
        ordering = ['-date']

    def __str__(self):
        date_str = self.date.strftime("%d/%m/%Y %H:%M")
        return f"Vente de {self.quantite}x {self.produit.nom} ({date_str})"
