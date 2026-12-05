
from django.db import migrations


def create_initial_chain_head(apps, schema_editor):
    AuditChainHead = apps.get_model("audit", "AuditChainHead")

    AuditChainHead.objects.get_or_create(
        pk=1,
        defaults={
            "last_hash": "0" * 64,
            "event_count": 0,
        }
    )


class Migration(migrations.Migration):

    dependencies = [
        ("audit", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            create_initial_chain_head,
            migrations.RunPython.noop
        ),
    ]
