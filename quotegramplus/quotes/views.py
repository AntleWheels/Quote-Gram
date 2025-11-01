from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render,get_object_or_404
from .forms import QuoteForm,RegisterForm,AlbumForm,UpdateProfileForm,CommentForm
from django.contrib.auth import login
from .models import Quote, UserProfile,Album,Comment,SharedQuote
from django.contrib.auth.models import User
import random
from django.db.models import Q
from django.http import JsonResponse, HttpResponseForbidden
from urllib.parse import unquote
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_exempt
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'quotes/register.html', {'form': form})

def feed(request):
    quotes = Quote.objects.filter(is_public=True).order_by('-created_at')
    paginator = Paginator(quotes, 10)
    page_number = request.GET.get('page',1)
    page_obj = paginator.get_page(page_number)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        html = render_to_string('quotes/partials/quote_list.html', {'quotes': page_obj}, request=request)
        return JsonResponse({'html': html})
    return render(request, 'quotes/feed.html', {'quotes': quotes})

@login_required
def add_quote(request):
    if request.method == 'POST':
        form = QuoteForm(request.POST,user =request.user)
        if form.is_valid():
            quote = form.save(commit=False)
            quote.user = request.user
            quote.save()
            return redirect('profile', username=request.user.username)
    else:
        form = QuoteForm(user =request.user)
    return render(request, 'quotes/add_quote.html', {'form': form})
@login_required
def random_quote(request):
    all_quotes = Quote.objects.filter(is_public=True, album__is_public=True)
    quote_list = random.sample(list(all_quotes), min(len(all_quotes), 3))
    return render(request, 'quotes/random_quote.html', {'quotes': quote_list})

@login_required   
def other_profile(request, username):
    user = User.objects.get(username=username)
    profile = UserProfile.objects.get(user=user)
    quotes = Quote.objects.filter(user=user, is_public=True).order_by('-created_at')
    albums = Album.objects.filter(user=user, is_public=True).order_by('-created_at')
    return render(request, 'quotes/profile.html', {
        'profile_user': user,
        'user_profile': profile,
        'quotes': quotes,
        'albums': albums
    })
@login_required
def profile(request, username):
    user = get_object_or_404(User, username=username)
    
    profile = UserProfile.objects.filter(user=user).first()
    quote_param = request.GET.get('quote')
    is_own_profile = (request.user == user)

    if quote_param:
        quote_param = unquote(quote_param)
        if is_own_profile:
            quotes = Quote.objects.filter(user=user, content__icontains=quote_param)
        else:
            quotes = Quote.objects.filter(user=user, content__icontains=quote_param, is_public=True)
        albums = None
        show_all = False
    else:
        if is_own_profile:
            quotes = Quote.objects.filter(user=user)
            albums = Album.objects.filter(user=user)
        else:
            quotes = Quote.objects.filter(user=user, is_public=True)
            albums = Album.objects.filter(user=user, is_public=True)
        show_all = True
    total_posts = Quote.objects.filter(user=user).count()
    public_posts = Quote.objects.filter(user=user, is_public=True).count()
    private_posts = Quote.objects.filter(user=user, is_public=False).count()
    total_albums = Album.objects.filter(user=user).count()

    return render(request, 'quotes/profile.html', {
        'profile_user': user,
        'quotes': quotes,
        'albums': albums,
        'user_profile': profile,
        'show_all': show_all,
        'selected_quote': quote_param if quote_param else None,
        'is_own_profile': is_own_profile,
        'total_posts': total_posts,
        'public_posts': public_posts,
        'private_posts': private_posts,
        'total_albums': total_albums
    })
@login_required
def add_album(request):
    if request.method == 'POST':
        form = AlbumForm(request.POST)
        if form.is_valid():
            album = form.save(commit=False)
            album.user = request.user
            album.save()
            return redirect('profile', username=request.user.username)
    else:
        form = AlbumForm()
    return render(request, 'quotes/add_album.html', {'form': form})

@login_required
def update_profile(request):
    profile = get_object_or_404(UserProfile, user=request.user)
    if request.user != profile.user:
        return HttpResponseForbidden("You are not allowed to edit this profile.")
    if request.method == 'POST':
        form = UpdateProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('profile', username=request.user.username)
    else:
        form = UpdateProfileForm(instance=profile)

    quotes = Quote.objects.filter(user=request.user)
    albums = Album.objects.filter(user=request.user)

    return render(request, 'quotes/update_profile.html', {
        'form': form,
        'quotes': quotes,
        'albums': albums
    })

@login_required
def album_detail(request, album_id):
    album = get_object_or_404(Album, id=album_id)
    quotes = Quote.objects.filter(album=album)

    return render(request, 'quotes/album_detail.html', {
        'album': album,
        'quotes': quotes,
    })
@login_required
def quote_detail(request, quote_id):
    quote = get_object_or_404(Quote, id=quote_id, is_public=True, album__is_public=True)
    return render(request, 'quotes/quote_detail.html', {'quote': quote})
@login_required
def ajax_search_users(request):
    query = request.GET.get('q', '').strip()
    user = request.user
    following = set(user.profile.following.values_list('id', flat=True))

    users = User.objects.exclude(id=user.id)
    if query:
        users = users.filter(username__icontains=query)

    data = []
    for u in users[:10]:  # Limit to 10
        data.append({
            'username': u.username,
            'is_following': u.id in following
        })

    # Sort: following first, then alphabetically
    data.sort(key=lambda x: (not x['is_following'], x['username']))

    return JsonResponse({'users': data})
@login_required
def ajax_search(request):
    query = request.GET.get('q', '')
    results = []

    if query:
        try:
            user = User.objects.get(username__iexact=query)
            return JsonResponse({'redirect': f'/profile/{user.username}/'})
        except User.DoesNotExist:
            pass

        quotes = Quote.objects.filter(
            Q(content__icontains=query) |
            Q(author__icontains=query) |
            Q(category__icontains=query)
        ).filter(is_public=True, album__is_public=True)

        for q in quotes:
            results.append({
                'content': q.content,
                'author': q.author,
                'category': q.category,
                'username': q.user.username
            })
        if not results:
            if User.objects.filter(username__iexact=query).exists():
                return JsonResponse({'redirect': f'/profile/{query}/'})
            else:
                return JsonResponse({'results': ['No results found.']})

    return JsonResponse({'results': results})
@login_required
def live_search_page(request):
    return render(request, 'quotes/live_search.html')

@login_required
def delete_quote(request, quote_id):
    quote = get_object_or_404(Quote, id=quote_id, user=request.user)
    if quote.user != request.user:
        return HttpResponseForbidden("You are not allowed to delete this quote.")
    if request.method == 'POST':
        quote.delete()
    return redirect('profile', username=request.user.username)

@login_required
def delete_album(request, album_id):
    album = get_object_or_404(Album, id=album_id, user=request.user)
    if album.user != request.user:
        return HttpResponseForbidden("You are not allowed to delete this album.")
    if request.method == 'POST':
        album.delete()
    return redirect('profile', username=request.user.username)

@login_required
def toggle_quote_visibility(request, quote_id):
    quote = get_object_or_404(Quote, id=quote_id, user=request.user)
    if quote.user != request.user:
        return HttpResponseForbidden("You are not allowed to edit this quote.")
    if request.method == 'POST':
        quote.is_public = not quote.is_public
        quote.save()
    return redirect('profile', username=request.user.username)

@login_required
def toggle_album_visibility(request, album_id):
    album = get_object_or_404(Album, id=album_id, user=request.user)
    if album.user != request.user:
        return HttpResponseForbidden("You are not allowed to edit this album.")
    if request.method == 'POST':
        album.is_public = not album.is_public
        album.save()
    return redirect('profile', username=request.user.username)

@login_required
def add_comment_ajax(request, quote_id):
    if request.method == "POST":
        content = request.POST.get("content")
        quote = get_object_or_404(Quote, id=quote_id)

        comment = Comment.objects.create(
            quote=quote,
            user=request.user,
            content=content
        )

        return JsonResponse({
            'success': True,
            'comment_id': comment.id,
            'username': comment.user.username,
            'content': comment.content,
        })
    return JsonResponse({'success': False}, status=400)


@login_required
def delete_comment_ajax(request, comment_id):
    if request.method == "POST":
        comment = get_object_or_404(Comment, id=comment_id)

        if comment.user != request.user:
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)

        comment.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

@login_required
def toggle_like(request, quote_id):
    quote = Quote.objects.get(id=quote_id)
    if request.user in quote.liked_by.all():
        quote.liked_by.remove(request.user)
        liked = False
    else:
        quote.liked_by.add(request.user)
        liked = True

    return JsonResponse({
        'liked': liked,
        'like_count': quote.liked_by.count()
    })

@login_required
def get_likes_list(request, quote_id):
    quote = Quote.objects.get(id=quote_id)
    users = [user.username for user in quote.liked_by.all()]
    return JsonResponse({'users': users})

@login_required
def get_likes_list(request, quote_id):
    quote = get_object_or_404(Quote, id=quote_id)
    users = quote.liked_by.values_list('username', flat=True)
    return JsonResponse({'users': list(users)})

