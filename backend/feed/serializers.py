from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Post, Comment, Like, UserProfile


class UserSerializer(serializers.ModelSerializer):
    karma_24h = serializers.SerializerMethodField()
    total_karma = serializers.SerializerMethodField()
    avatar_color = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'karma_24h', 'total_karma', 'avatar_color']
    
    def get_karma_24h(self, obj):
        """Get karma from context to avoid N+1 queries"""
        karma_dict = self.context.get('karma_24h_dict', {})
        return karma_dict.get(obj.id, 0)
    
    def get_total_karma(self, obj):
        """Get total karma from profile"""
        try:
            return obj.profile.total_karma
        except UserProfile.DoesNotExist:
            return 0
    
    def get_avatar_color(self, obj):
        """Get avatar color from profile"""
        try:
            return obj.profile.avatar_color
        except UserProfile.DoesNotExist:
            return '#667eea'


class RecursiveCommentSerializer(serializers.ModelSerializer):
    """
    Recursive serializer for nested comments.
    Uses prefetched data to avoid N+1 queries.
    """
    author = UserSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Comment
        fields = [
            'id', 'content', 'author', 'created_at', 
            'like_count', 'level', 'replies', 'is_liked'
        ]
    
    def get_replies(self, obj):
        """
        Get child comments from prefetched data.
        This avoids additional DB queries.
        """
        # Get all comments from context (already fetched with single query)
        all_comments = self.context.get('all_comments', [])
        
        # Filter children using parent_id (no DB query)
        children = [
            c for c in all_comments 
            if c.parent_id == obj.id
        ]
        
        # Recursively serialize children
        return RecursiveCommentSerializer(
            children, 
            many=True, 
            context=self.context
        ).data
    
    def get_is_liked(self, obj):
        """Check if current user liked this comment"""
        user = self.context.get('request').user if self.context.get('request') else None
        if not user or not user.is_authenticated:
            return False
        
        # Use prefetched data if available
        user_likes = self.context.get('user_likes', set())
        return obj.id in user_likes


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Comment
        fields = [
            'id', 'post', 'parent', 'content', 
            'author', 'created_at', 'like_count', 'is_liked'
        ]
        read_only_fields = ['author', 'like_count']
    
    def get_is_liked(self, obj):
        user = self.context.get('request').user if self.context.get('request') else None
        if not user or not user.is_authenticated:
            return False
        user_likes = self.context.get('user_likes', set())
        return obj.id in user_likes


class PostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    comment_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = [
            'id', 'content', 'author', 'created_at', 
            'like_count', 'comment_count', 'is_liked'
        ]
        read_only_fields = ['author', 'like_count']
    
    def get_comment_count(self, obj):
        """Get comment count from annotation to avoid N+1"""
        return getattr(obj, 'comment_count', 0)
    
    def get_is_liked(self, obj):
        user = self.context.get('request').user if self.context.get('request') else None
        if not user or not user.is_authenticated:
            return False
        user_likes = self.context.get('user_post_likes', set())
        return obj.id in user_likes


class PostDetailSerializer(PostSerializer):
    """
    Detailed post serializer with nested comment tree.
    Fetches entire comment tree with single query using MPTT.
    """
    comments = serializers.SerializerMethodField()
    
    class Meta(PostSerializer.Meta):
        fields = PostSerializer.Meta.fields + ['comments']
    
    def get_comments(self, obj):
        """
        Efficiently fetch and serialize entire comment tree.
        Uses MPTT to get all comments in a single query.
        """
        # SINGLE QUERY - fetches entire comment tree with authors
        all_comments = list(
            Comment.objects.filter(post=obj)
            .select_related('author', 'author__profile')
            .order_by('tree_id', 'lft')
        )
        
        # Get user's likes on comments (single query)
        user = self.context.get('request').user if self.context.get('request') else None
        user_comment_likes = set()
        if user and user.is_authenticated:
            user_comment_likes = set(
                Like.objects.filter(
                    user=user,
                    content_type='comment',
                    comment__post=obj
                ).values_list('comment_id', flat=True)
            )
        
        # Filter root comments (level 0)
        root_comments = [c for c in all_comments if c.level == 0]
        
        # Serialize with context containing all comments
        context = {
            **self.context,
            'all_comments': all_comments,
            'user_likes': user_comment_likes,
        }
        
        return RecursiveCommentSerializer(
            root_comments,
            many=True,
            context=context
        ).data
