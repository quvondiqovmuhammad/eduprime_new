from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Wallet, Transaction

# Inline for managing wallet balance directly inside User admin view
class WalletInline(admin.StackedInline):
    model = Wallet
    can_delete = False
    verbose_name_plural = 'Hamyon ma\'lumoti'
    readonly_fields = ('balance',)  # Balance should ideally be updated via transactions, but kept visible

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    # Columns displayed in the list view
    list_display = ('unique_id', 'username', 'email', 'first_name', 'last_name', 'user_type', 'is_staff')
    
    # Search capability
    search_fields = ('unique_id', 'username', 'email', 'first_name', 'last_name')
    
    # Sidebar filters
    list_filter = ('user_type', 'is_staff', 'is_active', 'date_joined')
    
    # Grouping fields in the detail edit form
    fieldsets = UserAdmin.fieldsets + (
        ('Platforma Sozlamalari', {'fields': ('unique_id', 'user_type', 'subject', 'avatar')}),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Platforma Sozlamalari', {'fields': ('unique_id', 'user_type', 'subject')}),
    )
    
    # Include the inline wallet editor
    inlines = (WalletInline,)

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user_display', 'balance')
    search_fields = ('user__unique_id', 'user__email', 'user__username')
    
    def user_display(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name} (ID: {obj.user.unique_id})"
    user_display.short_description = 'Foydalanuvchi'

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('wallet_user', 'amount', 'transaction_type', 'description', 'created_at')
    list_filter = ('transaction_type', 'created_at')
    search_fields = ('wallet__user__unique_id', 'wallet__user__email', 'description')
    readonly_fields = ('created_at',)
    
    def wallet_user(self, obj):
        return f"{obj.wallet.user.first_name} {obj.wallet.user.last_name} (ID: {obj.wallet.user.unique_id})"
    wallet_user.short_description = 'Foydalanuvchi'