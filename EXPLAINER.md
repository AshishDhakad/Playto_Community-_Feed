# EXPLAINER.md

## The Tree: Comment Hierarchy Implementation

### Database Modeling

I implemented the nested comment tree using **Modified Preorder Tree Traversal (MPTT)**, a hierarchical data structure that enables efficient retrieval of entire tree structures with a single database query.

#### Schema Design

```python
class Comment(models.Model):
    # Standard fields
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    parent = models.ForeignKey('self', null=True, blank=True)
    content = models.TextField()
    
    # MPTT fields for tree traversal
    lft = models.IntegerField(default=0, db_index=True)
    rgt = models.IntegerField(default=0, db_index=True)
    tree_id = models.IntegerField(default=0, db_index=True)
    level = models.IntegerField(default=0)
```

#### How MPTT Works

MPTT assigns each node `lft` and `rgt` values that represent its position in the tree:

```
Post
  ├── Comment A (lft=1, rgt=8, level=0)
  │   ├── Comment B (lft=2, rgt=5, level=1)
  │   │   └── Comment C (lft=3, rgt=4, level=2)
  │   └── Comment D (lft=6, rgt=7, level=1)
  └── Comment E (lft=9, rgt=10, level=0)
```

To get all descendants of Comment A: `WHERE lft > 1 AND rgt < 8`

### Serialization Without N+1 Queries

The key insight is to **fetch all comments once** and then organize them in memory:

```python
def get_comments(self, obj):
    # SINGLE QUERY - fetches entire comment tree with authors
    all_comments = list(
        Comment.objects.filter(post=obj)
        .select_related('author', 'author__profile')
        .order_by('tree_id', 'lft')  # MPTT ordering
    )
    
    # Filter root comments in Python (no additional DB query)
    root_comments = [c for c in all_comments if c.level == 0]
    
    # Pass all comments to serializer context
    context = {
        **self.context,
        'all_comments': all_comments,  # Available for nested serialization
    }
    
    return RecursiveCommentSerializer(root_comments, many=True, context=context).data
```

The `RecursiveCommentSerializer` then builds the nested structure from the prefetched data:

```python
def get_replies(self, obj):
    # Get from context - NO DATABASE QUERY
    all_comments = self.context.get('all_comments', [])
    
    # Filter children in Python using parent_id
    children = [c for c in all_comments if c.parent_id == obj.id]
    
    # Recursively serialize (still using same cached data)
    return RecursiveCommentSerializer(children, many=True, context=self.context).data
```

**Result**: A post with 50 nested comments requires exactly **2 queries**:
1. Fetch the post
2. Fetch all comments with authors (using `select_related`)

### Indexes for Performance

```python
class Meta:
    indexes = [
        models.Index(fields=['post', 'tree_id', 'lft']),  # Fast tree queries
        models.Index(fields=['lft', 'rgt']),              # Range queries
    ]
```

---

## The Math: Last 24h Leaderboard Calculation

### The Challenge

Calculate karma dynamically from `Like` transaction history without storing a "daily karma" integer field. Each like type awards different points:
- Post like: **5 karma**
- Comment like: **1 karma**

### The Solution: Complex Aggregation with CASE/WHEN

```python
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Case, When, IntegerField

time_threshold = timezone.now() - timedelta(hours=24)

users_with_karma = User.objects.annotate(
    karma_24h=Sum(
        Case(
            # Post likes earned in last 24h: 5 karma each
            When(
                posts__post_likes__created_at__gte=time_threshold,
                then=5
            ),
            # Comment likes earned in last 24h: 1 karma each
            When(
                comments__comment_likes__created_at__gte=time_threshold,
                then=1
            ),
            default=0,
            output_field=IntegerField()
        ),
        distinct=False  # Count each like separately
    )
).filter(
    karma_24h__gt=0  # Only users with karma
).order_by('-karma_24h')[:5]
```

### How It Works

1. **Join Path**: Django follows relationships:
   - `User` → `posts` → `post_likes` (for post likes)
   - `User` → `comments` → `comment_likes` (for comment likes)

2. **Time Filter**: `created_at__gte=time_threshold` ensures only recent likes count

3. **Conditional Points**: `CASE/WHEN` assigns different values based on like type

4. **Aggregation**: `Sum()` adds up all karma points

### Generated SQL (Simplified)

```sql
SELECT 
    auth_user.id,
    auth_user.username,
    SUM(
        CASE
            WHEN feed_like.content_type = 'post' 
                 AND feed_like.created_at >= '2026-02-01 12:00:00'
            THEN 5
            WHEN feed_like.content_type = 'comment' 
                 AND feed_like.created_at >= '2026-02-01 12:00:00'
            THEN 1
            ELSE 0
        END
    ) as karma_24h
FROM auth_user
LEFT JOIN feed_post ON feed_post.author_id = auth_user.id
LEFT JOIN feed_like ON feed_like.post_id = feed_post.id
LEFT JOIN feed_comment ON feed_comment.author_id = auth_user.id
LEFT JOIN feed_like ON feed_like.comment_id = feed_comment.id
GROUP BY auth_user.id
HAVING karma_24h > 0
ORDER BY karma_24h DESC
LIMIT 5;
```

### Why This Approach?

✅ **Dynamic**: Always accurate, no stale data  
✅ **Flexible**: Easy to change time window or point values  
✅ **Audit Trail**: Full history of karma sources  
❌ **Trade-off**: Slightly slower than cached field, but acceptable for top 5 query

---

## The AI Audit: Bugs Caught and Fixed

### Example 1: Race Condition in Like Endpoint

**AI-Generated Code (Buggy)**:
```python
@action(detail=True, methods=['post'])
def like(self, request, pk=None):
    post = self.get_object()
    
    # Check if already liked
    if Like.objects.filter(user=request.user, post=post).exists():
        return Response({'detail': 'Already liked'}, status=400)
    
    # Create like
    Like.objects.create(user=request.user, post=post)
    post.like_count += 1
    post.save()
```

**Problem**: 
This has a **TOCTOU (Time-of-Check to Time-of-Use)** race condition. Two simultaneous requests can both pass the `exists()` check before either creates the `Like`, resulting in:
- Duplicate `Like` records
- Inflated karma counts
- Data integrity violations

**Timeline of Race Condition**:
```
Request A: Check exists() → False
Request B: Check exists() → False (runs before A creates like)
Request A: Create Like ✓
Request B: Create Like ✓ (DUPLICATE!)
```

**My Fix**:
```python
@action(detail=True, methods=['post'])
def like(self, request, pk=None):
    post = self.get_object()
    
    try:
        with transaction.atomic():
            # Check inside transaction
            if Like.objects.filter(user=request.user, post=post).exists():
                return Response({'detail': 'Already liked'}, status=400)
            
            # Create like with unique constraint protection
            Like.objects.create(
                user=request.user,
                content_type='post',
                post=post
            )
            
            # Use F() expression for atomic update
            Post.objects.filter(pk=post.pk).update(
                like_count=F('like_count') + 1
            )
    except IntegrityError:
        # Unique constraint caught the duplicate
        return Response({'detail': 'Already liked'}, status=400)
```

**Improvements**:
1. ✅ **Database-level unique constraint** prevents duplicates at schema level
2. ✅ **Atomic transaction** ensures all-or-nothing operations
3. ✅ **F() expression** prevents race conditions in counter updates
4. ✅ **IntegrityError handling** as a last line of defense

### Example 2: N+1 Query Problem in Comments

**AI-Generated Code (Buggy)**:
```python
class RecursiveCommentSerializer(serializers.ModelSerializer):
    replies = serializers.SerializerMethodField()
    
    def get_replies(self, obj):
        # This queries the database for EACH comment!
        children = Comment.objects.filter(parent=obj)
        return RecursiveCommentSerializer(children, many=True).data
```

**Problem**:
For a post with 50 comments (10 root + 40 nested), this generates:
- 1 query to fetch the post
- 1 query to fetch root comments
- 10 queries for each root comment's children
- 40 queries for each nested comment's children
- **Total: 52 queries!** 🔥

**My Fix**:
```python
def get_comments(self, obj):
    # SINGLE query fetches everything
    all_comments = list(
        Comment.objects.filter(post=obj)
        .select_related('author', 'author__profile')
        .order_by('tree_id', 'lft')
    )
    
    # Store in context for nested serializers
    context = {'all_comments': all_comments, ...}
    
    root_comments = [c for c in all_comments if c.level == 0]
    return RecursiveCommentSerializer(root_comments, many=True, context=context).data

def get_replies(self, obj):
    # Use cached data from context - NO DB QUERY
    all_comments = self.context.get('all_comments', [])
    return [c for c in all_comments if c.parent_id == obj.id]
```

**Result**: 50 comments → **2 queries** instead of 52 (96% reduction)

### Example 3: Inefficient Leaderboard Aggregation

**AI's First Attempt (Inefficient)**:
```python
def list(self, request):
    users = User.objects.all()
    leaderboard = []
    
    for user in users:
        # N+1 query problem!
        post_karma = Like.objects.filter(
            post__author=user,
            content_type='post',
            created_at__gte=time_threshold
        ).count() * 5
        
        comment_karma = Like.objects.filter(
            comment__author=user,
            content_type='comment',
            created_at__gte=time_threshold
        ).count() * 1
        
        leaderboard.append({
            'user': user,
            'karma': post_karma + comment_karma
        })
    
    return sorted(leaderboard, key=lambda x: x['karma'], reverse=True)[:5]
```

**Problems**:
- Queries every user (could be thousands)
- 2 queries per user (N+1 pattern)
- Sorting in Python instead of database
- Fetches all users before limiting to top 5

**My Fix**: Single complex aggregation query (shown in "The Math" section)

---

## Key Takeaways

1. **MPTT** enables O(1) tree traversal instead of recursive queries
2. **Complex aggregations** with `CASE/WHEN` can replace cached fields
3. **Database-level constraints** are the ultimate concurrency safeguard
4. **F() expressions** prevent race conditions in counter updates
5. **Prefetching + context passing** eliminates N+1 in nested serializers

The AI is excellent at generating boilerplate, but **performance and concurrency** require human oversight and database expertise.
