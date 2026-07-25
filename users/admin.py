from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Wallet, Transaction, TeacherProfile, StudentProfile, UserCategoryRating

# Inline for managing wallet balance directly inside User admin view
class WalletInline(admin.StackedInline):
    model = Wallet
    can_delete = False
    verbose_name_plural = 'Hamyon ma\'lumoti'
    readonly_fields = ('balance',)  # Balance should ideally be updated via transactions, but kept visible

class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    can_delete = False
    verbose_name_plural = 'Ustoz Profillari'

class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = 'O\'quvchi Profillari'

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
        ('Platforma Sozlamalari', {'fields': ('unique_id', 'user_type', 'is_onboarded', 'avatar')}),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Platforma Sozlamalari', {'fields': ('unique_id', 'user_type', 'is_onboarded')}),
    )
    
    # Include the inline wallet editor
    inlines = (WalletInline, TeacherProfileInline, StudentProfileInline)

@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'allowed_categories', 'rating')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'target_university')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'target_university')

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




@admin.register(UserCategoryRating)
class UserCategoryRatingAdmin(admin.ModelAdmin):
    list_display = ('student', 'category', 'category_rating_points', 'tests_taken_in_category')
    list_filter = ('category',)
    search_fields = ('student__username', 'student__first_name', 'student__last_name')
    ordering = ('-category_rating_points',)