
from django.core.management.base import BaseCommand, CommandError

from audit.services import verify_audit_chain


class Command(BaseCommand):
    help = "Verify the integrity of the TrustVault audit hash chain."

    def handle(self, *args, **options):
        self.stdout.write("Checking audit chain integrity...")

        if verify_audit_chain():
            self.stdout.write(
                self.style.SUCCESS(
                    "SUCCESS: Audit chain is valid. No tampering detected."
                )
            )
        else:
            self.stderr.write(
                self.style.ERROR(
                    "FAILED: Audit chain verification failed!"
                )
            )
            raise CommandError(
                "The audit chain contains missing, modified, or inconsistent records."
            )
