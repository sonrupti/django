from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.mail import send_mail
from .models import Post
from .forms import EmailPostForm, CommentForm
from taggit.models import Tag
from django.db.models import Count

# List View
def post_list(request,tag_slug=None):
    post_list = Post.objects.filter(status='PB')
    tag = None
    if tag_slug:
        tag = get_object_or_404(Tag, slug=tag_slug)
        post_list = post_list.filter(tags__in=[tag])
    paginator = Paginator(post_list, 3)
    page_number = request.GET.get('page')

    try:
        posts = paginator.page(page_number)
    except PageNotAnInteger:
        posts = paginator.page(1)
    except EmptyPage:
        posts = paginator.page(paginator.num_pages)

    return render(request, 'myapp/list.html', {
    'posts': posts,
    'tag': tag
})


def post_detail(request, year, month, day, post):
    post = get_object_or_404(
        Post,
        slug=post,
        status='PB',
        publish__year=year,
        publish__month=month,
        publish__day=day
    )
    comments = post.comments.filter(active=True)
    form = CommentForm()

    comments = post.comments.filter(active=True)
    new_comment = None

    post_tags_ids = post.tags.values_list('id', flat=True)
    similar_posts = Post.published.filter(
        tags__in=post_tags_ids
    ).exclude(id=post.id)
    similar_posts = similar_posts.annotate(
        same_tags=Count('tags')
    ).order_by('-same_tags', '-publish')[:4]

    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            new_comment = comment_form.save(commit=False)
            new_comment.post = post
            new_comment.save()
            comment_form = CommentForm()
    else:
        comment_form = CommentForm()


    return render(request, 'myapp/detail.html', {
        'post': post,
        'comments': comments,
        'new_comment': new_comment,
        'comment_form': comment_form,
        'similar_posts': similar_posts
    })


# Separate Comment View (Method 2)
@require_POST
def post_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id, status='PB')
    comment = None

    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.save()

    return render(request, 'myapp/comment.html', {
        'post': post,
        'form': form,
        'comment': comment
    })


# Share View
def post_share(request, post_id):
    post = get_object_or_404(Post, id=post_id, status='PB')
    sent = False

    if request.method == 'POST':
        form = EmailPostForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data

            subject = f"{cd['name']} recommends you read {post.title}"
            message = (
                f"Read {post.title} at http://127.0.0.1:8000/{post.id}/\n\n"
                f"{cd['name']}'s comments: {cd['comments']}"
            )

            send_mail(
                subject,
                message,
                'sudiptaswain07@gmail.com',
                [cd['to']]
            )

            sent = True
    else:
        form = EmailPostForm()

    return render(request, 'myapp/share.html', {
        'post': post,
        'form': form,
        'sent': sent
    })