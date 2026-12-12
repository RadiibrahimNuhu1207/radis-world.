from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("world", "0013_social_login")]
    operations = [
        migrations.AddField(
            model_name="ebook", name="pdf_url",
            field=models.URLField(blank=True, max_length=500, verbose_name="PDF link",
                                  help_text="Optional. A link to the PDF kept elsewhere (used instead of the uploaded file)."),
        ),
    ]
