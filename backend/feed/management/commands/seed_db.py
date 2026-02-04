from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from feed.models import Post, Comment, Like, UserProfile
from django.utils import timezone
from datetime import timedelta
import random


class Command(BaseCommand):
    help = 'Seed database with sample data for testing'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('🌱 Seeding database...'))
        
        # Clear existing data
        self.stdout.write('Clearing existing data...')
        Like.objects.all().delete()
        Comment.objects.all().delete()
        Post.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()

        # Create sample users
        self.stdout.write('Creating users...')
        users = []
        usernames = ['alice', 'bob', 'charlie', 'diana', 'eve', 'frank', 'grace', 'henry']
        
        for username in usernames:
            user = User.objects.create_user(
                username=username,
                email=f'{username}@example.com',
                password='password123'
            )
            users.append(user)
            self.stdout.write(f'  ✓ Created user: {username}')

        # Create sample posts
        self.stdout.write('\nCreating posts...')
        posts = []
        post_contents = [
            "Just shipped a major feature! 🚀 The team worked incredibly hard on this, and I'm so proud of what we've built together.",
            "What's your favorite programming language and why? I'm curious to hear different perspectives from the community!",
            "Hot take: Code reviews are more important than writing code. Change my mind! 💭",
            "Has anyone worked with Django REST Framework? Looking for best practices and tips for building scalable APIs.",
            "Celebrating our 100th user today! 🎉 Thank you all for the amazing support. This community is incredible!",
            "The importance of writing tests cannot be overstated. Here's why testing saved our production deployment today...",
            "Looking for recommendations on tech podcasts. What are you all listening to these days? Drop your favorites below! 🎧",
            "Just finished reading Clean Code by Robert Martin. Mind absolutely blown 🤯 Every developer should read this.",
            "Anyone else working on a side project? I'd love to hear what you're building! Let's support each other.",
            "Remember: It's okay to ask for help. We're all learning together. Nobody knows everything! 💪",
        ]
        
        for i, content in enumerate(post_contents):
            post = Post.objects.create(
                author=random.choice(users),
                content=content,
                created_at=timezone.now() - timedelta(hours=random.randint(1, 48))
            )
            posts.append(post)
            self.stdout.write(f'  ✓ Created post {i+1}')

        # Create sample comments
        self.stdout.write('\nCreating comments...')
        comment_contents = [
            "This is exactly what I needed to hear today! Thank you for sharing.",
            "Great work! Really impressed with the progress you're making.",
            "I completely agree with this perspective. Well said!",
            "Interesting point, but have you considered the alternative approach?",
            "Can you elaborate on this a bit more? I'd love to learn more.",
            "I had a similar experience last month. Here's what worked for me...",
            "Thanks for sharing this insight! Very helpful.",
            "Not sure I fully agree, but I respect your opinion and reasoning.",
            "This deserves more attention! Everyone should see this.",
            "Bookmarking this for later. Excellent resource!",
        ]
        
        all_comments = []
        
        # Create root comments (top-level)
        for post in posts:
            num_comments = random.randint(3, 7)
            for _ in range(num_comments):
                comment = Comment.objects.create(
                    post=post,
                    author=random.choice(users),
                    content=random.choice(comment_contents),
                    created_at=timezone.now() - timedelta(hours=random.randint(1, 24))
                )
                all_comments.append(comment)
        
        self.stdout.write(f'  ✓ Created {len(all_comments)} root comments')
        
        # Create nested replies (threaded comments)
        nested_count = 0
        for comment in all_comments[:30]:  # Add replies to first 30 comments
            if random.random() > 0.4:  # 60% chance of getting replies
                num_replies = random.randint(1, 4)
                for _ in range(num_replies):
                    reply = Comment.objects.create(
                        post=comment.post,
                        parent=comment,
                        author=random.choice(users),
                        content=random.choice(comment_contents),
                        created_at=timezone.now() - timedelta(hours=random.randint(1, 12))
                    )
                    nested_count += 1
                    
                    # Sometimes add nested replies (third level)
                    if random.random() > 0.7:  # 30% chance
                        nested_reply = Comment.objects.create(
                            post=comment.post,
                            parent=reply,
                            author=random.choice(users),
                            content=random.choice(comment_contents),
                            created_at=timezone.now() - timedelta(hours=random.randint(1, 6))
                        )
                        nested_count += 1
        
        self.stdout.write(f'  ✓ Created {nested_count} nested replies')

        # Create sample likes
        self.stdout.write('\nCreating likes...')
        
        # Like posts
        post_likes = 0
        for post in posts:
            num_likes = random.randint(0, 6)
            likers = random.sample(users, min(num_likes, len(users)))
            for liker in likers:
                hours_ago = random.randint(1, 48)
                try:
                    like = Like.objects.create(
                        user=liker,
                        content_type='post',
                        post=post,
                        created_at=timezone.now() - timedelta(hours=hours_ago)
                    )
                    # Update post like count
                    post.like_count += 1
                    post_likes += 1
                    
                    # Update author's karma
                    profile, _ = UserProfile.objects.get_or_create(user=post.author)
                    profile.total_karma += 5
                    profile.save()
                except:
                    pass  # Skip if duplicate
            
            post.save()
        
        self.stdout.write(f'  ✓ Created {post_likes} post likes')
        
        # Like comments
        comment_likes = 0
        all_comments_with_replies = Comment.objects.all()
        for comment in all_comments_with_replies:
            num_likes = random.randint(0, 4)
            likers = random.sample(users, min(num_likes, len(users)))
            for liker in likers:
                hours_ago = random.randint(1, 48)
                try:
                    like = Like.objects.create(
                        user=liker,
                        content_type='comment',
                        comment=comment,
                        created_at=timezone.now() - timedelta(hours=hours_ago)
                    )
                    # Update comment like count
                    comment.like_count += 1
                    comment_likes += 1
                    
                    # Update author's karma
                    profile, _ = UserProfile.objects.get_or_create(user=comment.author)
                    profile.total_karma += 1
                    profile.save()
                except:
                    pass  # Skip if duplicate
            
            comment.save()
        
        self.stdout.write(f'  ✓ Created {comment_likes} comment likes')
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n✅ Database seeded successfully!'))
        self.stdout.write(self.style.SUCCESS(f'\n📊 Summary:'))
        self.stdout.write(f'  Users: {User.objects.count()}')
        self.stdout.write(f'  Posts: {Post.objects.count()}')
        self.stdout.write(f'  Comments: {Comment.objects.count()}')
        self.stdout.write(f'  Likes: {Like.objects.count()}')
        
        self.stdout.write(self.style.SUCCESS('\n🎉 You can now:'))
        self.stdout.write('  1. Visit http://localhost:3000')
        self.stdout.write('  2. Login with any username from: alice, bob, charlie, diana, eve, frank, grace, henry')
        self.stdout.write('  3. Password for all users: password123')
        self.stdout.write('')
