from django.db import models
from django.utils.text import Truncator, slugify

from .rendering import markdown_to_text


# Create your models here.
class Post(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    published = models.BooleanField(default=False)
    excerpt = models.CharField(max_length=300, blank=True)
    estimated_read_time = models.PositiveIntegerField(default=0)
    tags = models.ManyToManyField('Tag', blank=True, related_name='posts')

    def save(self, *args, **kwargs):
        if not self.excerpt:
            self.excerpt = Truncator(markdown_to_text(self.content)).chars(200, truncate='...')
        super().save(*args, **kwargs)
        if not self.estimated_read_time:
            self.estimated_read_time = self.calculate_estimated_read_time()
            super().save(update_fields=['estimated_read_time'])
    
    def calculate_estimated_read_time(self):
        word_count = len(markdown_to_text(self.content).split())
        average_reading_speed = 200  # words per minute
        estimated_time = word_count / average_reading_speed
        return max(1, round(estimated_time))  # Ensure at least 1 minute

    def __str__(self):
        return f'{self.title}'

class ImagePost(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="post_images")
    caption = models.CharField(max_length=200, blank=True)

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def save(self, *args, **kwargs):
        self.name = self.name.lower()
        self.name = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# class Comments(models.Model):
#     post = models.ForeignKey(Post, models.CASCADE, related_name='comments')
#     # authorid = models.ForeignKey()
#     content = models.TextField()
#     date_created = models.DateTimeField()