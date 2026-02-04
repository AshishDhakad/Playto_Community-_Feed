from django.db import models
from django.contrib.auth.models import User
from django.db.models import F
from django.utils import timezone


class Post(models.Model):
    """Post model with denormalized like count for performance"""
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    like_count = models.IntegerField(default=0, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['author', '-created_at']),
        ]

    def __str__(self):
        return f"Post by {self.author.username}: {self.content[:50]}"


class Comment(models.Model):
    """
    Nested comment model using Modified Preorder Tree Traversal (MPTT).
    
    MPTT allows efficient retrieval of entire comment trees with a single query.
    Each node has lft, rgt, tree_id, and level values that encode its position
    in the tree structure.
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    like_count = models.IntegerField(default=0)
    
    # MPTT fields for efficient tree traversal
    lft = models.IntegerField(default=0, db_index=True)
    rgt = models.IntegerField(default=0, db_index=True)
    tree_id = models.IntegerField(default=0, db_index=True)
    level = models.IntegerField(default=0)

    class Meta:
        ordering = ['tree_id', 'lft']
        indexes = [
            models.Index(fields=['post', 'tree_id', 'lft']),
            models.Index(fields=['lft', 'rgt']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f"Comment by {self.author.username} on {self.post.id}"

    def save(self, *args, **kwargs):
        """Override save to maintain MPTT structure"""
        if not self.pk:  # New comment
            self._insert_node()
        super().save(*args, **kwargs)

    def _insert_node(self):
        """Insert new node into MPTT structure"""
        if self.parent:
            # Insert as child of parent
            parent_rgt = self.parent.rgt
            self.tree_id = self.parent.tree_id
            self.level = self.parent.level + 1
            self.lft = parent_rgt
            self.rgt = parent_rgt + 1
            
            # Update existing nodes to make space
            Comment.objects.filter(
                tree_id=self.tree_id,
                rgt__gte=parent_rgt
            ).update(rgt=F('rgt') + 2)
            
            Comment.objects.filter(
                tree_id=self.tree_id,
                lft__gt=parent_rgt
            ).update(lft=F('lft') + 2)
        else:
            # New root node
            max_tree_id = Comment.objects.filter(post=self.post).aggregate(
                models.Max('tree_id')
            )['tree_id__max']
            self.tree_id = (max_tree_id or 0) + 1
            self.lft = 1
            self.rgt = 2
            self.level = 0


class Like(models.Model):
    """
    Like model with unique constraints to prevent double-liking.
    Tracks all like activities for karma calculation.
    """
    CONTENT_TYPES = [
        ('post', 'Post'),
        ('comment', 'Comment'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES)
    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name='post_likes')
    comment = models.ForeignKey(Comment, null=True, blank=True, on_delete=models.CASCADE, related_name='comment_likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Unique constraints prevent double-liking at database level
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'content_type', 'post'],
                condition=models.Q(content_type='post'),
                name='unique_post_like'
            ),
            models.UniqueConstraint(
                fields=['user', 'content_type', 'comment'],
                condition=models.Q(content_type='comment'),
                name='unique_comment_like'
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['created_at']),
            models.Index(fields=['content_type', 'post']),
            models.Index(fields=['content_type', 'comment']),
        ]

    def __str__(self):
        return f"{self.user.username} liked {self.content_type}"


class UserProfile(models.Model):
    """Extended user profile for karma and additional data"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    total_karma = models.IntegerField(default=0)
    avatar_color = models.CharField(max_length=7, default='#667eea')  # Hex color
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Profile: {self.user.username}"
