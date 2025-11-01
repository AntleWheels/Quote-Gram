from django.urls import path
from . import views
urlpatterns = [
    path('',views.feed, name='feed'),
    path('profile/<str:username>/', views.profile, name='profile'),
    path('random/', views.random_quote, name='random_quote'),
    path('add/', views.add_quote, name='add_quote'),
    path('register/', views.register, name='register'),
    path('add_album/', views.add_album, name='add_album'),
    path('update_profile/', views.update_profile, name='update_profile'),
    path('album/<int:album_id>/', views.album_detail, name='album_detail'),
    path('quote/<int:quote_id>/', views.quote_detail, name='quote_detail'),
    path('ajax/search/', views.ajax_search, name='ajax_search'),
    path('live-search/', views.live_search_page, name='live_search_page'),
    path('delete_quote/<int:quote_id>/', views.delete_quote, name='delete_quote'),
    path('delete_album/<int:album_id>/', views.delete_album, name='delete_album'),
    path('toggle_quote_visibility/<int:quote_id>/', views.toggle_quote_visibility, name='toggle_quote_visibility'),
    path('toggle_album_visibility/<int:album_id>/', views.toggle_album_visibility, name='toggle_album_visibility'),
    path('ajax/comment/<int:quote_id>/', views.add_comment_ajax, name='add_comment_ajax'),
    path('ajax/delete_comment/<int:comment_id>/', views.delete_comment_ajax, name='delete_comment_ajax'),
    path('ajax/like/<int:quote_id>/', views.toggle_like, name='toggle_like'),
    path('ajax/likes_list/<int:quote_id>/', views.get_likes_list, name='get_likes_list'),
    path('ajax/likes_list/<int:quote_id>/', views.get_likes_list, name='get_likes_list'),
]