from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("world", "0008_comicpage_image_url")]
    operations = [
        migrations.AddField(
            model_name="chapter", name="lyrics",
            field=models.TextField(blank=True, verbose_name="Read-along text",
                help_text="Optional. The words of this chapter for the 'Listen & read' mode. One sentence per line. Add times like [01:23] at the start of a line for exact timing; without times the words follow the audio evenly."),
        ),
    ]
