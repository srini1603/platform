from django.urls import path
from . import views

urlpatterns = [
    path('modules/', views.create_module, name='create_module'),
    path('modules/<str:module_name>/fields/', views.create_field, name='create_field'),
    path('records/<str:module_name>/', views.list_or_create_records, name='list_or_create_records'),
    path('records/<str:module_name>/<str:record_id>/', views.record_detail, name='record_detail'),
    
    # Picklists
    path('modules/<str:module_name>/fields/<str:field_name>/picklists/', views.list_or_create_picklists, name='list_or_create_picklists'),
    path('picklists/<str:picklist_id>/', views.picklist_detail, name='picklist_detail'),
    
    # Layouts
    path('modules/<str:module_name>/layouts/', views.list_or_create_layouts, name='list_or_create_layouts'),
    path('layouts/<str:layout_id>/', views.layout_detail, name='layout_detail'),
]
