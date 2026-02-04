from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.db import transaction, IntegrityError, models
from django.db.models import Count, Q, Sum, Case, When, IntegerField
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.middleware.csrf import get_token
from datetime import timedelta

from .models import Post, Comment, Like, UserProfile
from .serializers import (
    PostSerializer, PostDetailSerializer, 
    CommentSerializer, UserSerializer
)


@api_view(['GET'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def get_csrf_token(request):
    """Get CSRF token"""
    return Response({'csrfToken': get_token(request)})


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """Handle user registration"""
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')
    
    if not username or not password:
        return Response(
            {'detail': 'Username and password required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if user exists
    if User.objects.filter(username=username).exists():
        return Response(
            {'detail': 'Username already exists'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Create user
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email
        )
        
        # Auto-login after registration
        login(request, user)
        
        serializer = UserSerializer(user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response(
            {'detail': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Handle user login"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response(
            {'detail': 'Username and password required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = authenticate(request, username=username, password=password)
    
    if user is not None:
        login(request, user)
        serializer = UserSerializer(user)
        return Response(serializer.data)
    else:
        return Response(
            {'detail': 'Invalid credentials'},
            status=status.HTTP_401_UNAUTHORIZED
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Handle user logout"""
    logout(request)
    return Response({'detail': 'Logged out successfully'})


@api_view(['GET'])
def current_user_view(request):
    """Get current user info"""
    if request.user.is_authenticated:
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    return Response(
        {'detail': 'Not authenticated'},
        status=status.HTTP_401_UNAUTHORIZED
    )


class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        """Optimize queryset with annotations to avoid N+1 queries"""
        queryset = Post.objects.select_related('author', 'author__profile')
        
        # Annotate with comment count (avoids separate query per post)
        queryset = queryset.annotate(
            comment_count=Count('comments', distinct=True)
        )
        
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        """Add user likes to context to avoid N+1 queries"""
        context = super().get_serializer_context()
        
        if self.request.user.is_authenticated:
            # Get all post IDs user has liked (single query)
            user_post_likes = set(
                Like.objects.filter(
                    user=self.request.user,
                    content_type='post'
                ).values_list('post_id', flat=True)
            )
            context['user_post_likes'] = user_post_likes
        
        return context
    
    def get_serializer_class(self):
        """Use detailed serializer for retrieve action"""
        if self.action == 'retrieve':
            return PostDetailSerializer
        return PostSerializer
    
    def perform_create(self, serializer):
        """Set the author to the current user"""
        serializer.save(author=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def like(self, request, pk=None):
        """
        Like a post with race condition handling.
        Uses database-level unique constraint to prevent double-liking.
        """
        post = self.get_object()
        
        try:
            # Use transaction with atomic operations
            with transaction.atomic():
                # Check if already liked
                existing_like = Like.objects.filter(
                    user=request.user,
                    content_type='post',
                    post=post
                ).first()
                
                if existing_like:
                    return Response(
                        {'detail': 'Already liked'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Create like
                Like.objects.create(
                    user=request.user,
                    content_type='post',
                    post=post
                )
                
                # Update like count using F() expression (atomic)
                Post.objects.filter(pk=post.pk).update(
                    like_count=models.F('like_count') + 1
                )
                
                # Update author's karma (5 points for post like)
                UserProfile.objects.get_or_create(user=post.author)
                UserProfile.objects.filter(user=post.author).update(
                    total_karma=models.F('total_karma') + 5
                )
                
        except IntegrityError:
            # Unique constraint violation - already liked
            return Response(
                {'detail': 'Already liked'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Refresh post to get updated like_count
        post.refresh_from_db()
        serializer = self.get_serializer(post)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def unlike(self, request, pk=None):
        """Unlike a post"""
        post = self.get_object()
        
        with transaction.atomic():
            like = Like.objects.filter(
                user=request.user,
                content_type='post',
                post=post
            ).first()
            
            if not like:
                return Response(
                    {'detail': 'Not liked yet'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            like.delete()
            
            # Update like count
            Post.objects.filter(pk=post.pk).update(
                like_count=models.F('like_count') - 1
            )
            
            # Update author's karma (remove 5 points)
            UserProfile.objects.filter(user=post.author).update(
                total_karma=models.F('total_karma') - 5
            )
        
        post.refresh_from_db()
        serializer = self.get_serializer(post)
        return Response(serializer.data)


class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        """Optimize queryset"""
        queryset = Comment.objects.select_related(
            'author', 'author__profile', 'post', 'parent'
        )
        
        # Filter by post if provided
        post_id = self.request.query_params.get('post')
        if post_id:
            queryset = queryset.filter(post_id=post_id)
        
        return queryset.order_by('tree_id', 'lft')
    
    def get_serializer_context(self):
        """Add user likes to context"""
        context = super().get_serializer_context()
        
        if self.request.user.is_authenticated:
            user_likes = set(
                Like.objects.filter(
                    user=self.request.user,
                    content_type='comment'
                ).values_list('comment_id', flat=True)
            )
            context['user_likes'] = user_likes
        
        return context
    
    def perform_create(self, serializer):
        """Set the author to the current user"""
        serializer.save(author=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def like(self, request, pk=None):
        """Like a comment with race condition handling"""
        comment = self.get_object()
        
        try:
            with transaction.atomic():
                existing_like = Like.objects.filter(
                    user=request.user,
                    content_type='comment',
                    comment=comment
                ).first()
                
                if existing_like:
                    return Response(
                        {'detail': 'Already liked'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                Like.objects.create(
                    user=request.user,
                    content_type='comment',
                    comment=comment
                )
                
                Comment.objects.filter(pk=comment.pk).update(
                    like_count=models.F('like_count') + 1
                )
                
                # Update author's karma (1 point for comment like)
                UserProfile.objects.get_or_create(user=comment.author)
                UserProfile.objects.filter(user=comment.author).update(
                    total_karma=models.F('total_karma') + 1
                )
                
        except IntegrityError:
            return Response(
                {'detail': 'Already liked'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comment.refresh_from_db()
        serializer = self.get_serializer(comment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def unlike(self, request, pk=None):
        """Unlike a comment"""
        comment = self.get_object()
        
        with transaction.atomic():
            like = Like.objects.filter(
                user=request.user,
                content_type='comment',
                comment=comment
            ).first()
            
            if not like:
                return Response(
                    {'detail': 'Not liked yet'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            like.delete()
            
            Comment.objects.filter(pk=comment.pk).update(
                like_count=models.F('like_count') - 1
            )
            
            UserProfile.objects.filter(user=comment.author).update(
                total_karma=models.F('total_karma') - 1
            )
        
        comment.refresh_from_db()
        serializer = self.get_serializer(comment)
        return Response(serializer.data)


class LeaderboardViewSet(viewsets.ViewSet):
    """
    Leaderboard showing top 5 users by karma earned in last 24 hours.
    Karma is calculated dynamically from Like transactions.
    """
    
    def list(self, request):
        """
        Get top 5 users by karma in last 24 hours.
        
        Complex aggregation query to calculate karma from Like records:
        - Post likes: 5 karma each
        - Comment likes: 1 karma each
        """
        # Calculate 24 hours ago
        time_threshold = timezone.now() - timedelta(hours=24)
        
        # Complex aggregation query
        users_with_karma = User.objects.annotate(
            karma_24h=Sum(
                Case(
                    # Post likes: 5 karma each
                    When(
                        posts__post_likes__created_at__gte=time_threshold,
                        then=5
                    ),
                    # Comment likes: 1 karma each
                    When(
                        comments__comment_likes__created_at__gte=time_threshold,
                        then=1
                    ),
                    default=0,
                    output_field=IntegerField()
                ),
                distinct=False
            )
        ).filter(
            karma_24h__gt=0
        ).select_related('profile').order_by('-karma_24h')[:5]
        
        # Create karma dictionary for serializer context
        karma_dict = {user.id: user.karma_24h for user in users_with_karma}
        
        serializer = UserSerializer(
            users_with_karma,
            many=True,
            context={'karma_24h_dict': karma_dict}
        )
        
        return Response(serializer.data)
