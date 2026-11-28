from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("world", "0007_musictrack"),
    ]

    operations = [
        migrations.AlterField(
            model_name="comicpage",
            name="image",
            field=models.ImageField(blank=True, upload_to="comics/pages/"),
        ),
        migrations.AddField(
            model_name="comicpage",
            name="image_url",
            field=models.URLField(blank=True, max_length=500),
        ),
    ]
