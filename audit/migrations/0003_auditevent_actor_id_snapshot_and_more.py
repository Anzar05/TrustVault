
from django.db import migrations, models


def copy_original_ids(apps, schema_editor):
    """
    Copy existing actor and document IDs into snapshot fields.

    This preserves the original IDs used to calculate
    historical audit event hashes.
    """

    AuditEvent = apps.get_model("audit", "AuditEvent")

    for event in AuditEvent.objects.all().iterator():
        event.actor_id_snapshot = event.actor_id
        event.document_id_snapshot = event.document_id

        event.save(
            update_fields=[
                "actor_id_snapshot",
                "document_id_snapshot",
            ]
        )


class Migration(migrations.Migration):

    dependencies = [
        ("audit", "0002_initialize_chain_head"),
    ]

    operations = [
        migrations.AddField(
            model_name="auditevent",
            name="actor_id_snapshot",
            field=models.JSONField(
                blank=True,
                editable=False,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name="auditevent",
            name="document_id_snapshot",
            field=models.JSONField(
                blank=True,
                editable=False,
                null=True,
            ),
        ),

        migrations.RunPython(
            copy_original_ids,
            migrations.RunPython.noop,
        ),
    ]
